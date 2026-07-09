import socket
import threading
import logging
import os
import time
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from modules import logger, settings
from modules.utils import *

HOST = '0.0.0.0'

class ThreadedServer:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.ServerSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.running = True # Add option to stop server

        try:
            self.ServerSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.ServerSocket.bind((self.host, self.port))
            logging.info(f"Socket bound to port {self.port}")
        except socket.error as e:
            logging.error(f"Bind failed: {e}", exc_info=True)
            raise # If bind failed, stop right here

    def stop(self):
        """Gracefully stop the server: unblock accept() and signal threads."""
        self.running = False
        try:
            # Close listening socket to unblock any accept() in progress
            self.ServerSocket.close()
        except Exception:
            pass
        logging.info("Server stop requested")

    def listen(self):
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
        """Oddělená logika zpracování dat pro čistší kód"""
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
        except Exception as e:
            logging.error(f"Data processing failed: {e}")
            return b"ERROR"

if __name__ == "__main__":
    # Oprava cesty pro cx_Freeze (použití sys.executable pro absolutní jistotu v .exe)
    import sys
    import ctypes
    base_path = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else __file__)
    logger_dir = os.path.join(base_path, 'sys_log')
    Path(logger_dir).mkdir(parents=True, exist_ok=True)

    handler = TimedRotatingFileHandler(
        os.path.join(logger_dir, 'app.log'),
        when='midnight',
        backupCount=90,
        encoding='utf-16'
    )
    handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] (%(threadName)-10s) %(message)s'))
    logging.basicConfig(level=logging.DEBUG, handlers=[handler])

    server = ThreadedServer(HOST, settings.PORT)

    # Windows console control handler: catches Ctrl+C / Ctrl+Break / service stop
    def _win_console_handler(ctrl_type):
        # CTRL_C_EVENT = 0, CTRL_BREAK_EVENT = 1, CTRL_CLOSE_EVENT = 2,
        # CTRL_LOGOFF_EVENT = 5, CTRL_SHUTDOWN_EVENT = 6
        if ctrl_type in (0, 1, 2, 5, 6):
            logging.info(f"Console control event {ctrl_type} received, stopping server...")
            server.stop()
            return True  # We handled it
        return False

    try:
        ctypes.windll.kernel32.SetConsoleCtrlHandler(
            ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)(_win_console_handler),
            True
        )
    except Exception as e:
        logging.warning(f"Could not install console control handler: {e}")

    try:
        server.listen()
    except KeyboardInterrupt:
        logging.info("Server manually stopped (KeyboardInterrupt)")
    finally:
        server.stop()
        logging.info("Server shutdown complete")