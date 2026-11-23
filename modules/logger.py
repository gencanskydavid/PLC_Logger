# usr/bin/python3
import platform
import sys
import logging
import threading
import time
from pathlib import Path
from modules import settings
import pandas as pd
import os
from modules.utils import *

PATH = app_dir()
LIVE_DIR = os.path.join(PATH, 'sys_log')  # live_YYMMDD.log files read by monitor.py
_write_lock = threading.Lock()  # client threads must not write CSV files concurrently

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
    # No input() here: it would block forever when running as a service
    sys.exit(f"This system ({system}) is not supported")


def publish_live(message):
    """
    Appends an operator message to today's live file, shown by monitor.py
    (the service has no console window). Failure here must not stop data logging.
    """
    try:
        Path(LIVE_DIR).mkdir(parents=True, exist_ok=True)
        with open(os.path.join(LIVE_DIR, f"live_{get_date('file')}.log"), "a", encoding="utf-8") as file:
            file.write(message + "\n")
    except OSError as e:
        logging.warning(f"Could not write live message: {e}")


class LoggerError(Exception):
    def __init__(self, msg=''):
        self.msg = msg
        print(msg)
        logging.error(msg, exc_info=True)


class Info(object):
    def __init__(self, received):
        """
        Contains basic information which are extracted from given data.
        Public methods:
            text() - Returns String which depends on event_code
        Public members:
            time - String with actual time
            data - Received at index 0
            process - Received at index 1
            process_text - String from PROCESS_TEXT_DIC
            event - Received at index 2
            event_text - String from EVENT_TEXT_DIC
            event_code - String from EVENT_CODE_DIC
            model - Received at index 3
            model_text - TODO Not used yet

        :param received: Received bytes
        """

        self.time = datetime.datetime.now().strftime("%y/%m/%d %H:%M:%S")
        self._received = received

        self.data = self._received[0]
        try:
            self.process = int(self._received[1])
            self.event = int(self._received[2])
            self.model = int(self._received[3])
        except ValueError as e:
            raise LoggerError(f"Received data could not been converted to int: {e}")

        self.process_text = self._process_text()
        self.event_text = self._event_text()
        self.event_code = self._event_code()
        self.model_text = self._model_text()
        #self.model_text = DEFAULT_MODEL  # TODO

    def _process_text(self):
        """
        Looks for process text in dictionary
        If nothing was found then the default value is returned

        :return: String
        """
        try:
            return settings.PROCESS_TEXT_DIC[self.process]
        except KeyError:
            print(f"Machine with process number ({self.process}) is not defined")
            return f"Process {self.process}"

    def _event_text(self):
        """
        Looks for even text in dictionary
        If nothing was found the exception is raised and data are not logged

        :return: String
        """
        try:
            return settings.EVENT_TEXT_DIC[self.event]
        except KeyError:
            raise LoggerError(f"Event info with number ({self.event}) is not defined")

    def _event_code(self):
        """
        Looks for event code in dictionary
        If nothing was found the exception is raised and data are not logged

        :return: String
        """
        try:
            return settings.EVENT_CODE_DIC[self.event]
        except KeyError:
            raise LoggerError(f"Event code with number ({self.event}) is not defined")

    def _model_text(self):
        """
        Looks for model text in dictionary
        If nothing was found then the default value is returned

        :return: String
        """
        try:
            return settings.MODEL_TEXT_DIC[self.model]
        except KeyError:
            print(f"Model with number ({self.model}) is not defined")
            return f"Model {self.model}"
        
    def _error_description(self):
        """
        Looks for error description based on given error number (data)
        If nothing was found the exception is raised and data are not logged

        :return: String
        """
        path = f"{PATH}/Errors/error_p{self.process}.csv"

        header = ['Index', 'ErrorEng', 'ErrorCz', 'Data4', 'Data5', 'Data6', 'Data7', 'Data8', 'Data9', 'Data10',
                  'Data11']
        try:
            err_df = pd.read_csv(path, names=header)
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
        Specific function to create string from received data.

        :return: String which will be saved with Logger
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
            publish_live(description)
        return text

class Logger(object):
    def __init__(self, info):
        """
        Used to log received data.
        This class has no public methods and no public members.

        :param info: Info object
        """
        self._info = info
        self._folder_path = self._build_folder_path()
        self._file_path = f"{self._folder_path}/ProdLog_{get_date('file')}.csv"
        self._write()

    def _build_folder_path(self):
        """
        Builds path where logging file should be located.

        :return: String
        """
        specific = f"Process{self._info.process}/EasyProgram/Production inf/{self._info.model_text}/ProdLog"
        return f"{DEFAULT_PATH}/{specific}/{get_date('folder')}"

    def _check_folder_path(self):
        """
        Check if folder path exists. If not, then it is created here.

        :return: None
        """
        try:
            Path(self._folder_path).mkdir(parents=True, exist_ok=True)
        except Exception:
            raise LoggerError(f"Could not create logging folder: {self._file_path}")

    def _write(self):
        """
        Writes text extracted from Info object to file.
        Retries on file lock (e.g. Excel) with backoff. If the file stays locked,
        the line is saved to <file>.pending and moved into the CSV (in original
        order) by the next successful write to the same file.

        :return: None
        """
        self._check_folder_path()
        log_data = self._info.text()
        pending_path = self._file_path + ".pending"

        max_attempts = 3
        delays = [0.5, 1.0, 2.0]  # backoff seconds between attempts

        with _write_lock:
            for attempt in range(max_attempts):
                try:
                    with open(self._file_path, "a", encoding=ENCODING) as file:
                        pending = ""
                        if os.path.exists(pending_path):
                            with open(pending_path, "r", encoding=ENCODING) as pending_file:
                                pending = pending_file.read()
                        file.write(pending + log_data + "\n")
                    if pending:
                        os.remove(pending_path)
                        logging.info(f"Pending lines flushed to: {self._file_path}")
                    return  # Success
                except PermissionError:
                    # File is locked (e.g. opened in Excel). Wait and retry.
                    if attempt < max_attempts - 1:
                        wait = delays[attempt]
                        logging.warning(
                            f"File locked, retrying in {wait}s "
                            f"(attempt {attempt + 1}/{max_attempts}): {self._file_path}"
                        )
                        time.sleep(wait)
                except EnvironmentError as e:
                    raise LoggerError(f"Could not write to file ({e}): {self._file_path}")

            try:
                with open(pending_path, "a", encoding=ENCODING) as file:
                    file.write(log_data + "\n")
            except EnvironmentError as e:
                raise LoggerError(f"File locked and pending write failed ({e}): {self._file_path}")
            logging.warning(f"File locked after {max_attempts} attempts, line saved to: {pending_path}")


