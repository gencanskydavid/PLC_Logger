import socket
import time
from modules import logger, settings
import threading
import logging
import os
from pathlib import Path
from modules.utils import *
import ctypes

HOST = '0.0.0.0'
#PORT = 55000

class LoggingServer(object):
    def __init__(self, host, port):
        """
        Init server

        :param host: IP address of server
        :param port: Port number of server
        """

        self.host = host
        self.port = port
        self.ServerSocket = socket.socket()

        # Bind the socket
        try:
            self.ServerSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.ServerSocket.bind((host, port))
            logging.info(f"Socket was bound {port}")
        except socket.error as e:
            logging.error(e, exc_info=True)
            print(str(e))

    def listen(self):
        """
        This function listens for new clients.
        If a new client is found then a new thread is started.
        The new thread calls listenClient function.

        :return: None
        """

        print('Waiting for a Connection..')
        logging.info("Waiting for connection")
        self.ServerSocket.listen(5)
        while True:
            try:
                client, address = self.ServerSocket.accept()
                # print(f"Connected to: {address[0]}:{address[1]}")
                self.listen_to_client(client,)
                #threading.Thread(target=self.listen_to_client, args=(client,)).start()
                logging.info(f"New connection added {client}")
                """
                print(f"Number active of threads: {threading.active_count()}")
                print(f"List of threads: {threading.enumerate()}")
                """
            except socket.error as e:
                print(str(e))
                time.sleep(2)
                logging.error(e, exc_info=True)

    def listen_to_client(self, connection):
        """
        This function runs for each connected client
        It serves to receive data, process data and send a response back to client

        :param connection: Client's socket
        :return: None
        """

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


if __name__ == "__main__":
    #New part#
    
    # Hide console window if not needed
    if not settings.SHOW_TERMINAL:
        ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
    
    #End of new part#

    # Create sys_log folder in script directory if it does not exists
    logger_dir = os.path.dirname(os.path.realpath(__file__)) + '/sys_log/'
    Path(logger_dir).mkdir(parents=True, exist_ok=True)
    # Initialization of logging
    logging.basicConfig(filename=logger_dir + get_date("file") + '.log', level=logging.DEBUG,
                        format='%(asctime)s %(message)s')

    server = LoggingServer(HOST, settings.PORT)
    server.listen()
    
    systray.shutdown()
