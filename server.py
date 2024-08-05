import socket
import time
from modules import logger, settings
import threading
import logging
import os
from pathlib import Path
from modules.utils import *
import ctypes
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
import sys

HOST = '0.0.0.0'

class LoggingServer(object):
    def __init__(self, host, port):
        self.host = host
        self.port = port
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
                self.listen_to_client(client,)
                logging.info(f"New connection added {client}")
            except socket.error as e:
                print(str(e))
                time.sleep(2)
                logging.error(e, exc_info=True)

    def listen_to_client(self, connection):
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

            except Exception as e:
                logging.error("An unexpected error has happened in utils.py")
                logging.error(e, exc_info=True)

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

            connection.send(reply)
            logging.info(f"Reply from server to was {reply}")

        connection.close()
        logging.info("Connection was closed")


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Server Log Viewer")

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
