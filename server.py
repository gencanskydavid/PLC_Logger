"""
PLC Logger TCP server.

Accepts PLC/robot connections on settings.PORT, parses each received message
(format by settings.DEVICE), writes it via modules.logger to the daily CSV and
sends a reply. System log: sys_log/app.log (rotated at midnight, 90 days).

Run directly (python server.py / server.exe) for a console session, e.g. debugging;
in production it runs inside the Windows service, see service.py and README.md.
"""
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
            # On Windows SO_REUSEADDR would let a second instance bind the same port
            # and silently take over PLC connections; exclusive use makes it fail instead.
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):  # Windows only
                self.ServerSocket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                self.ServerSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.ServerSocket.bind((self.host, self.port))
            logging.info(f"Socket bound to port {self.port}")
        except socket.error as e:
            self.ServerSocket.close()
            logging.error(f"Bind failed: {e}")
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
                if not self.running:
                    break  # socket closed by stop()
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

def setup_logging():
    logger_dir = os.path.join(app_dir(), 'sys_log')
    Path(logger_dir).mkdir(parents=True, exist_ok=True)

    handler = TimedRotatingFileHandler(
        os.path.join(logger_dir, 'app.log'),
        when='midnight',
        backupCount=90,
        encoding='utf-16'
    )
    handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] (%(threadName)-10s) %(message)s'))
    logging.basicConfig(level=logging.DEBUG, handlers=[handler])


def run(stop_event):
    """
    Binds the port (retrying, e.g. port still busy at boot) and serves until stop_event is set.
    Used by both the console entry point below and service.py.
    """
    delay = 1
    while not stop_event.is_set():
        try:
            server = ThreadedServer(HOST, settings.PORT)
            break
        except OSError as e:
            if delay == 1:
                # The service still shows "Running", so tell the operator via the monitor window
                logger.publish_live(f"[WARNING] PLC Logger cannot open port {settings.PORT} ({e}) "
                                    f"- PLC data is NOT logged. Retrying...")
            logging.warning(f"Retrying bind in {delay}s")
            stop_event.wait(delay)
            delay = min(delay * 2, 60)
    else:
        return
    if delay > 1:
        logger.publish_live(f"[OK] PLC Logger port {settings.PORT} is open, logging resumed.")

    # stop_event may be set at any time (even before listen() starts) -> stop the server
    threading.Thread(target=lambda: (stop_event.wait(), server.stop()), daemon=True).start()
    try:
        server.listen()
    finally:
        server.stop()
        logging.info("Server shutdown complete")


if __name__ == "__main__":
    import ctypes
    setup_logging()
    stop_event = threading.Event()

    # Windows console control handler: Ctrl+C / Ctrl+Break / window close / system shutdown.
    # CTRL_LOGOFF_EVENT (5) is deliberately not handled: logoff must not stop the logger.
    def _win_console_handler(ctrl_type):
        # CTRL_C_EVENT = 0, CTRL_BREAK_EVENT = 1, CTRL_CLOSE_EVENT = 2, CTRL_SHUTDOWN_EVENT = 6
        if ctrl_type in (0, 1, 2, 6):
            logging.info(f"Console control event {ctrl_type} received, stopping server...")
            stop_event.set()
            return True  # We handled it
        return False

    # Keep a reference: if the ctypes callback is garbage collected,
    # Windows calls freed memory on Ctrl+C and the process crashes (0xC0000005).
    _console_handler_ref = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)(_win_console_handler)
    try:
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_console_handler_ref, True)
    except Exception as e:
        logging.warning(f"Could not install console control handler: {e}")

    try:
        run(stop_event)
    except KeyboardInterrupt:
        logging.info("Server manually stopped (KeyboardInterrupt)")