import socket
import time
from modules import logger, settings
import threading
import logging
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from modules.utils import *
<<<<<<< Updated upstream
import ctypes
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
=======
>>>>>>> Stashed changes
import sys

HOST = '0.0.0.0'

<<<<<<< Updated upstream
class LoggingServer(object):
    def __init__(self, host, port):
=======

class ThreadedServer(object):
    def __init__(self, host, port, max_workers=50, client_timeout=10):
        """
        Init server

        :param host: IP address of server
        :param port: Port number of server
        :param max_workers: Maximum number of threads to handle clients
        :param client_timeout: Timeout (s) for inactive clients
        """

>>>>>>> Stashed changes
        self.host = host
        self.port = port
        self.client_timeout = client_timeout
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        
        self.ServerSocket = socket.socket()

        try:
            self.ServerSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.ServerSocket.bind((host, port))
            logging.info(f"Socket was bound {port}")
        except socket.error as e:
            logging.error(e, exc_info=True)
            print(str(e))

    def listen(self):
        print('Waiting for a Connection..')
        logging.info("Waiting for connection")
        self.ServerSocket.listen(5)
        while True:
            try:
                client, address = self.ServerSocket.accept()
<<<<<<< Updated upstream
                self.listen_to_client(client,)
                logging.info(f"New connection added {client}")
=======
                client.settimeout(self.client_timeout)
                # print(f"Connected to: {address[0]}:{address[1]}")
                #threading.Thread(target=self.listen_to_client, args=(client,)).start()
                logging.info(f"New connection added {client}")
                self.executor.submit(self.listen_to_client, client)
>>>>>>> Stashed changes
            except socket.error as e:
                print(str(e))
                time.sleep(2)
                logging.error(e, exc_info=True)

    def listen_to_client(self, connection):
<<<<<<< Updated upstream
        while True:
            data = None
            try:
                data = connection.recv(128)
                logging.info(f"Received data: {data}, Length of data: {len(data)}")
            except socket.error as e:
                logging.error(f"Could not receive data, given data {data}")
                logging.error(e, exc_info=True)
                print("Could not receive data")
                break

            if not data:
                logging.error("Data were not received, check data!")
                break

            reply = int.to_bytes(123, length=6, byteorder='little', signed=False)
            try:
                if settings.DEVICE == "robot":
                    delimiter = "\r"
                    reply = 'OK' + delimiter
                    reply = reply.encode(encoding='ascii')
                    data = binary_string_to_tuple(data, 4, delimiter)
                elif settings.DEVICE == "plc_omron":
                    reply = int.to_bytes(123, length=6, byteorder="little", signed=False)
                else:
                    reply = int.to_bytes(123, length=6, byteorder="little", signed=False)
                    data = binary_bytes_to_tuple(data, 4, byteorder="little", signed=False)
=======
        """
        This function runs for each connected client
        It serves to receive data, process data and send a response back to client

        :param connection: Client's socket
        :return: None
        """
        try:  
            while True:
                data = None
                try:  # Receive data
                    data = connection.recv(128)
                    logging.info(f"Received data: {data}, Length of data: {len(data)}")
                except socket.error as e:
                    logging.error(f"Could not receive data, given data {data}")
                    logging.error(e, exc_info=True)
                    print("Could not receive data")
                    break
                except socket.timeout:
                    logging.warning("Client connection timed out")
                    break

                logging.debug(f"Received data: {data}")

                if not data:  # No data received
                    logging.error("Data were not received, check data!")
                    logging.debug(f"Given data: {data}")
                    break

                reply = int.to_bytes(123, length=6, byteorder='little', signed=False)
                try:  # Select which machine sent data and decode them
                    # Robot
                    if settings.DEVICE == "robot":
                        # The robot sends a delimiter and it must receive the same delimiter back at the end of the message
                        delimiter = "\r"
                        reply = 'OK' + delimiter
                        reply = reply.encode(encoding='ascii')
                        data = binary_string_to_tuple(data, 4, delimiter)

                    # OMRON PLC
                    elif settings.DEVICE == "plc_omron":
                        reply = int.to_bytes(123, length=6, byteorder="little", signed=False)
                        # Data are in correct format

                    # MITSUBISHI/PANASONIC PLC
                    else:
                        reply = int.to_bytes(123,
                                            length=6,
                                            byteorder="little",
                                            signed=False)

                        data = binary_bytes_to_tuple(data,
                                                    4,
                                                    byteorder="little",
                                                    signed=False)

                except Exception as e:
                    logging.error("An unexpected error has happened in utils.py")
                    logging.error(e, exc_info=True)
>>>>>>> Stashed changes

                try:  # Log received data
                    info = logger.Info(data)
                    logger.Logger(info)
                except logger.LoggerError:
                    pass
                except Exception as e:
                    logging.error('Unexpected error has happened in logger.py')
                    logging.error(e, exc_info=True)
                    print(e)
                    time.sleep(0.1)

            connection.sendall(reply)
            logging.info(f"Reply from server to was {reply}")

        finally:
                connection.close()
                logging.info("Connection was closed")


<<<<<<< Updated upstream
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Server Log Viewer")
=======
if __name__ == "__main__":
    # Create sys_log folder in script directory if it does not exists
    logger_dir = os.path.abspath(os.path.dirname(sys.argv[0])) + '/sys_log/'
    Path(logger_dir).mkdir(parents=True, exist_ok=True)
    # Initialization of logging
    logging.basicConfig(filename=logger_dir + get_date("file") + '.log', level=logging.DEBUG,
                        format='%(asctime)s %(message)s')
>>>>>>> Stashed changes

        self.textbox = ScrolledText(root, state='disabled')
        self.textbox.pack(expand=True, fill='both')

        # Redirect stdout to the textbox
        self.redirect_stdout()

        # Create sys_log folder in script directory if it does not exist
        logger_dir = os.path.dirname(os.path.realpath(__file__)) + '/sys_log/'
        Path(logger_dir).mkdir(parents=True, exist_ok=True)

        # Initialization of logging
        logging.basicConfig(filename=logger_dir + get_date("file") + '.log', level=logging.DEBUG,
                            format='%(asctime)s %(message)s')

        def show_textbox(systray):
            self.root.deiconify()

        def hide_textbox(systray):
            self.root.withdraw()  # Hides the window

        # Function that is called when the application is terminated
        def on_quit_callback(systray):
            os._exit(0)

        # Menu options for the tray icon
        menu_options = (
            ("Show", None, show_textbox),
            ("Hide", None, hide_textbox),
        )

        systray = SysTrayIcon("icon.ico", "Example tray icon", menu_options, on_quit=on_quit_callback)
        systray.start()

        # Automatically start the server when the application starts
        self.start_server()

    def redirect_stdout(self):
        def redirector(inputStr):
            self.textbox.config(state='normal')
            self.textbox.insert(tk.END, inputStr)
            self.textbox.config(state='disabled')
            self.textbox.see(tk.END)
        sys.stdout.write = redirector

    def start_server(self):
        self.server = LoggingServer(HOST, settings.PORT)
        self.server_thread = threading.Thread(target=self.server.listen, daemon=True)
        self.server_thread.start()


def stop_server(self):
    os._exit(0)


if __name__ == "__main__":
    # Hide console window if not needed
    if not settings.SHOW_TERMINAL:
        ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)

    # Start Tkinter application
    root = tk.Tk()
    app = App(root)
    root.mainloop()
