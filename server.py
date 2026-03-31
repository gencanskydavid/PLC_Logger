"""
Main server module for the PLC Logger.
Implements a threaded TCP server to receive event data from PLC agents and a lightweight
HTTP server for dashboard status reporting.
"""
import socket
import threading
import logging
import os
import time
import json
import http.server
from pathlib import Path
from modules.core.utils import binary_string_to_tuple, binary_bytes_to_tuple, get_date, sanitize_sys_path

# Immediate path isolation for frozen environment
sanitize_sys_path()

from modules.core import settings
from modules import logger, notifier
from modules.analytics import AnalyticsEngine

HOST = '0.0.0.0'

class ThreadedServer:
    """
    A multi-threaded TCP server that listens for connections from PLC/Robot agents.
    It handles concurrent data processing and background reporting tasks.
    """
    def __init__(self, host, port):
        """
        Initializes the server with host and port, and starts background services.

        Args:
            host (str): The IP address to bind to.
            port (int): The port number to listen on.
        """
        self.host = host
        self.port = port
        self.ServerSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.running = True # Add option to stop server

        try:
            self.ServerSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.ServerSocket.bind((self.host, self.port))
            logging.info(f"Socket bound to port {self.port}")
            
            # Start background reporter
            threading.Thread(target=self.daily_reporter_loop, daemon=True).start()
            
            # Start HTTP status server (Phase 3)
            threading.Thread(target=self.status_http_server, daemon=True).start()
        except socket.error as e:
            logging.error(f"Bind failed: {e}", exc_info=True)
            raise # If bind failed, stop right here

    def status_http_server(self):
        """
        Ultra-lightweight HTTP server to serve machine-level status in JSON format.
        Useful for local dashboard polling and monitoring.
        """
        class StatusHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/status':
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    
                    engine = AnalyticsEngine()
                    # Get data with historical comparison
                    stats = engine.process_recent_data(window_hours=8, compare_historical=True)
                    
                    if stats:
                        serializable_stats = {
                            'machine_name': stats['machine_name'],
                            'timestamp': stats['timestamp'],
                            'e03_count': int(stats['e03_summary']['count'].sum()) if not stats['e03_summary'].empty else 0,
                            'prod_volume': stats['prod_stats'].to_dict() if not stats['prod_stats'].empty else {},
                            'e03_summary': stats['e03_summary'].to_dict(orient='records') if not stats['e03_summary'].empty else [],
                            'timeline': stats['timeline'],
                            'baseline': stats['baseline'].to_dict() if stats.get('baseline') is not None else {}
                        }
                    else:
                        serializable_stats = {'status': 'No data'}
                        
                    self.wfile.write(json.dumps(serializable_stats).encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            
            def log_message(self, format, *args):
                return # Mute logs for cleanliness

        server_address = ('', self.port + 100) # e.g., 4097 + 100 = 4197
        logging.info(f"Status HTTP server running on port {server_address[1]}")
        httpd = http.server.HTTPServer(server_address, StatusHandler)
        httpd.serve_forever()

    def daily_reporter_loop(self):
        """
        Background service that periodically generates and sends production reports.
        Typically runs once every 24 hours to summarize machine performance.
        """
        logging.info("Daily reporter service started.")
        while self.running:
            try:
                # For simplicity, we send a report at a fixed interval (e.g., every 24h)
                # In production, this would check for a specific time (e.g., 08:00 AM)
                engine = AnalyticsEngine()
                data = engine.process_recent_data(window_hours=24)
                if data:
                    html = notifier.generate_html_report(data)
                    notifier.send_report("Daily Production & Error Summary", html, ["admin@example.com"])
                
                # Sleep for 24 hours (or smaller chunks to check self.running)
                for _ in range(24 * 60):
                    if not self.running: break
                    time.sleep(60) 
            except Exception as e:
                logging.error(f"Error in daily reporter: {e}")
                time.sleep(60)

    def listen(self):
        """
        Main loop to accept incoming TCP connections from agents.
        Spawns a new thread for each client to handle concurrent requests.
        """
        self.ServerSocket.listen(10) # Increase backlog for number of clients
        logging.info(f'Server listening on {self.host}:{self.port}...')
        print ("Waiting for connection...")
        
        while self.running:
            try:
                # Set timeout for accept, so cycle can check self.running
                self.ServerSocket.settimeout(1.0) 
                try:
                    client, address = self.ServerSocket.accept()
                except socket.timeout:
                    continue # Just go back and check if self.running

                logging.info(f"New connection from {address}")
                # Daemon thread zajistí, že se vlákno ukončí při ukončení hlavního programu
                t = threading.Thread(target=self.listen_to_client, args=(client, address), daemon=True)
                t.start()
            except Exception as e:
                logging.error(f"Error in accept loop: {e}")
                time.sleep(1)

    def listen_to_client(self, connection, address):
        """
        Communicates with a single connected client in a dedicated thread.

        Args:
            connection (socket.socket): The client connection object.
            address (tuple): The client's IP and port.
        """
        # Set timeout for reading from client, for ex. 10s 
        # To zabrání "visícím" vláknům, když se klient odmlčí
        connection.settimeout(10.0)
        
        try:
            while self.running:
                try:
                    data = connection.recv(128) 
                    if not data:
                        break # Klient ukončil spojení korektně
                    
                    logging.debug(f"Received from {address}: {data}")

                    # Logika zpracování (zjednodušeno pro čitelnost)
                    reply = self.process_data(data)
                    
                    connection.sendall(reply) # sendall je jistější pro kompletní odeslání
                
                except socket.timeout:
                    logging.warning(f"Connection timeout for {address}")
                    break
                except ConnectionResetError:
                    logging.warning(f"Connection reset by {address}")
                    break
                except Exception as e:
                    logging.error(f"Error processing client {address}: {e}")
                    break
        finally:
            connection.close()
            logging.info(f"Connection closed for {address}")

    def process_data(self, data):
        """
        Interprets raw received data based on the configured device type.
        Parses the binary data and triggers the logging sequence.

        Args:
            data (bytes): Raw bytes received from the agent.

        Returns:
            bytes: Acknowledgement reply to be sent back to the agent.
        """
        # Default reply
        reply = int.to_bytes(123, length=6, byteorder='little')

        try:
            if settings.DEVICE == "robot":
                delimiter = "\r"
                # Předpokládáme, že binary_string_to_tuple vrací data pro logger
                parsed_data = binary_string_to_tuple(data, 4, delimiter)
                reply = ('OK' + delimiter).encode('ascii')
            elif settings.DEVICE == "plc_omron":
                parsed_data = data
            else:
                parsed_data = binary_bytes_to_tuple(data, 4, byteorder="little")

            # Logging dat
            info = logger.Info(parsed_data)
            logger.Logger(info)
            
            return reply
        except logger.LoggerError as e:
            logging.error(f"Logger error: {e}")
            return b"L_ERR"
        except Exception as e:
            logging.error(f"Data processing failed: {e}", exc_info=True)
            return b"ERROR"

if __name__ == "__main__":
    # Oprava cesty pro cx_Freeze (použití sys.executable pro absolutní jistotu v .exe)
    import sys
    base_path = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else __file__)
    logger_dir = os.path.join(base_path, 'sys_log')
    Path(logger_dir).mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=os.path.join(logger_dir, get_date("file") + '.log'),
        level=logging.DEBUG,
        format='%(asctime)s [%(levelname)s] (%(threadName)-10s) %(message)s'
    )

    try:
        server = ThreadedServer(HOST, settings.PORT)
        server.listen()
    except KeyboardInterrupt:
        logging.info("Server manually stopped")