"""
PLC Logger module for event logging and file management.
Provides classes for parsing received event data and managing log file rotation and writing.
"""
import platform
import sys
import logging
import datetime
from pathlib import Path
from modules.core import settings
import sys as _sys, os as _os
print(f"[logger] sys.path before pandas import:")
for _p in _sys.path: print(f"  -> {_p}")
import pandas as pd
import os
from modules.core.utils import *

# Path to the main executable or script
PATH = os.path.abspath(os.path.dirname(sys.argv[0]))

#DEFAULT_MODEL = "1AA-SA00533A"
ENCODING = 'utf-16'

# Check the platform
# Only windows and macOS are supported
system = platform.system()
if system == "Windows":
    DEFAULT_PATH = "C:/ShareData"
elif system == "Darwin":  # Mac
    DEFAULT_PATH = "/Users/げんちゃん/Server"
else:
    print(f"This system ({system}) is not supported")
    input("Press Enter to exit")
    sys.exit(-1)


class LoggerError(Exception):
    """Custom exception for logging-related errors, with automated error reporting."""
    def __init__(self, msg=''):
        super().__init__(msg)
        self.msg = msg
        print(msg)
        logging.error(msg, exc_info=True)


class Info(object):
    """
    Extracts and stores metadata from received PLC event data.
    Provides methods to translate raw event codes into human-readable descriptions.
    """
    def __init__(self, received):
        """
        Extracts and stores metadata from received PLC event data.

        Args:
            received (list/tuple): Raw data received from the PLC.
        """

        self.time = datetime.datetime.now().strftime("%y/%m/%d %H:%M:%S")
        self._received = received

        if not received or len(received) < 4:
            raise LoggerError(f"Malformed data received. Expected at least 4 elements, got {len(received) if received else 0}")

        self.data = self._received[0]
        try:
            self.process = int(self._received[1])
            self.event = int(self._received[2])
            self.model = int(self._received[3])
        except (ValueError, IndexError, TypeError) as e:
            raise LoggerError(f"Received data could not be converted to int or is missing elements: {e}")

        self.process_text = self._process_text()
        self.event_text = self._event_text()
        self.event_code = self._event_code()
        self.model_text = self._model_text()
        #self.model_text = DEFAULT_MODEL  # TODO

    def _process_text(self):
        """
        Retrieves the process name from the configuration based on the process ID.

        Returns:
            str: The friendly name of the process.
        """
        try:
            return settings.PROCESS_TEXT_DIC[self.process]
        except KeyError:
            print(f"Machine with process number ({self.process}) is not defined")
            return f"Process {self.process}"

    def _event_text(self):
        """
        Retrieves the event description from the configuration based on the event ID.

        Returns:
            str: Human-readable description of the event.
        """
        try:
            return settings.EVENT_TEXT_DIC[self.event]
        except KeyError:
            raise LoggerError(f"Event info with number ({self.event}) is not defined")

    def _event_code(self):
        """
        Retrieves the event code (e.g., E0, E03) based on the event ID.

        Returns:
            str: Technical event code.
        """
        try:
            return settings.EVENT_CODE_DIC[self.event]
        except KeyError:
            raise LoggerError(f"Event code with number ({self.event}) is not defined")

    def _model_text(self):
        """
        Retrieves the model name based on its numeric ID.

        Returns:
            str: Name of the model.
        """
        try:
            return settings.MODEL_TEXT_DIC[self.model]
        except KeyError:
            print(f"Model with number ({self.model}) is not defined")
            return f"Model {self.model}"
        
    def _error_description(self):
        """
        Looks up the specific error description from a CSV database based on the error code.

        Returns:
            str: Detailed English error description.
        """
        path = f"{PATH}/Errors/error_p{self.process}.csv"

        header = ['Index', 'ErrorEng', 'ErrorCz', 'Data4', 'Data5', 'Data6', 'Data7', 'Data8', 'Data9', 'Data10',
                  'Data11']
        try:
            err_df = pd.read_csv(path, names=header, dtype={'Index': 'Int64'})
        except Exception:
            raise LoggerError(f"Could not extract specified csv file: {path}")

        try:
            error_no = int(self.data)
        except ValueError as e:
            raise LoggerError(f"Error number could not been converted to int: {e}")
        
        rows = err_df.loc[err_df['Index'] == error_no]['ErrorEng']
        if len(rows) == 1:
            return rows.fillna(f"Error {self.data}").iat[0]

        if len(rows) == 0:
            raise LoggerError(f"There is no error with code ({self.data}) in csv file: {path}")
        else:
            raise LoggerError(f"There are more errors with code ({self.data}) in csv file: {path}")

    def text(self):
        """
        Combines metadata and descriptions into a standardized log string.

        Returns:
            str: Formatted string ready to be saved in the CSV log.
        """
        text = f"{self.time},{self.event_code},{self.event_text}"
        description = text


        if self.event_code == "E03":
            error = self._error_description()
            text += "," + error + "," + "1"
            description = f"{self.time} : {self.process_text} had error: {error}, {self.model_text}"
        elif self.event_code == "D16":
            text = f"{text},{self.data}"
            description = f"{self.process_text} log message: {self.data}"
        elif self.event_code == "B1":
            text = f"{text},{'Auto' if self.data == 1 else 'Manual'}"
            description = text
        elif self.event_code == "D06" or self.event_code == "B0":
            text = f"{text},{self.data}"
            description = text

        logging.info(f"{self.process_text} had event: {self.event_text}")
        if self.event_code in settings.EVENT_PRINT_LIST:
            print(description)
        return text

class Logger(object):
    """
    Handles file I/O operations for event logging.
    Responsible for directory management, file creation, and data persistence.
    """
    def __init__(self, info):
        """
        Initializes the Logger and writes the provided Info object to a file.

        Args:
            info (Info): The Infostance containing data to be logged.
        """
        self._info = info
        self._folder_path = self._build_folder_path()
        self._file_path = f"{self._folder_path}/ProdLog_{get_date('file')}.csv"
        self._write()

    def _build_folder_path(self):
        """
        Constructs the hierarchical folder path for storing the current logs.

        Returns:
            str: Absolute path to the destination log folder.
        """
        specific = f"Process{self._info.process}/EasyProgram/Production inf/{self._info.model_text}/ProdLog"
        return f"{DEFAULT_PATH}/{specific}/{get_date('folder')}"

    def _check_folder_path(self):
        """
        Verifies existence of the log folder, creating it and parent directories if missing.
        """
        try:
            Path(self._folder_path).mkdir(parents=True, exist_ok=True)
        except Exception:
            raise LoggerError(f"Could not create logging folder: {self._folder_path}")

    def _write(self):
        """
        Appends the log string generated from the Info object to the correct CSV file.
        """
        self._check_folder_path()
        log_data = self._info.text()
        try:
            with open(self._file_path, "a", encoding=ENCODING) as file:
                file.write(log_data + "\n")
        except EnvironmentError:
            raise LoggerError(f"Could not open the file: {self._file_path}")


