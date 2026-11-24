# usr/bin/python3
"""
Turns received PLC data into CSV lines and writes them.

CSV location: <DEFAULT_PATH>/Process<n>/EasyProgram/Production inf/<model>/ProdLog/<YYMM>/ProdLog_<YYMMDD>.csv
(UTF-16). If a CSV is locked (e.g. open in Excel), lines wait in sys_log/pending.txt and
are written by a later write. Events in EVENT_PRINT_LIST are also appended to
sys_log/live_<YYMMDD>.log for the operator monitor (monitor.py).
"""
import platform
import sys
import logging
import threading
import time
from pathlib import Path
from modules import settings
import csv
import os
from modules.utils import *

PATH = app_dir()
SYS_LOG_DIR = os.path.join(PATH, 'sys_log')  # also holds live_YYMMDD.log files read by monitor.py
PENDING_PATH = os.path.join(SYS_LOG_DIR, 'pending.txt')  # lines not yet written because the CSV was locked
_write_lock = threading.Lock()  # guards CSV files and the pending spool (client threads write concurrently)
_live_lock = threading.Lock()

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
        with _live_lock:
            Path(SYS_LOG_DIR).mkdir(parents=True, exist_ok=True)
            with open(os.path.join(SYS_LOG_DIR, f"live_{get_date('file')}.log"), "a", encoding="utf-8") as file:
                file.write(message + "\n")
    except OSError as e:
        logging.warning(f"Could not write live message: {e}")


def _read_pending():
    """
    Returns the pending spool as a list of (csv_path, line).
    Spool format: one "<csv_path><TAB><line>" per row, written by _flush().
    """
    try:
        with open(PENDING_PATH, "r", encoding=ENCODING) as file:
            rows = file.read().splitlines()
    except FileNotFoundError:
        return []
    except OSError as e:
        raise LoggerError(f"Could not read pending spool ({e}): {PENDING_PATH}")
    return [tuple(row.split("\t", 1)) for row in rows if "\t" in row]


def _flush(target, line, keep_if_locked):
    """
    Writes `line` to the `target` CSV together with all pending lines (for any CSV),
    preserving their order per CSV. Must be called with _write_lock held.

    :param keep_if_locked: if the target CSV is locked, True stores the line in the
        pending spool; False returns False without changing anything (caller retries)
    :return: True when the line is written or stored in the spool
    """
    entries = _read_pending()
    had_pending = bool(entries)
    groups = {target: []}  # target first: if it is locked we can return before writing anything
    for path, text in entries + [(target, line)]:
        groups.setdefault(path, []).append(text)

    remaining = []
    for path, lines in groups.items():
        try:
            with open(path, "a", encoding=ENCODING) as file:
                file.write("".join(text + "\n" for text in lines))
        except PermissionError:
            if path == target and not keep_if_locked:
                return False
            remaining += [(path, text) for text in lines]
        except OSError as e:
            if path == target:
                raise LoggerError(f"Could not write to file ({e}): {path}")
            logging.warning(f"Pending lines still not written ({e}): {path}")
            remaining += [(path, text) for text in lines]

    if had_pending or remaining:
        try:
            Path(SYS_LOG_DIR).mkdir(parents=True, exist_ok=True)
            # Truncate/rewrite instead of delete: a scanner holding the file open blocks delete
            with open(PENDING_PATH, "w", encoding=ENCODING) as file:
                file.write("".join(f"{path}\t{text}\n" for path, text in remaining))
        except OSError as e:
            if any(path == target for path, _ in remaining):
                raise LoggerError(f"File locked and pending spool not writable ({e}): {target}")
            logging.error(f"Pending spool not updated, lines already written may be repeated ({e})")
    if remaining:
        logging.warning(f"{len(remaining)} line(s) waiting in {PENDING_PATH} (CSV locked)")
    elif had_pending:
        logging.info("Pending lines flushed")
    return True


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

        # Columns: Index, ErrorEng, ErrorCz, Data4..Data11 (no header row needed)
        try:
            with open(path, newline="", encoding="utf-8-sig") as file:  # -sig: Excel "CSV UTF-8" BOM
                csv_rows = list(csv.reader(file))
        except Exception:
            raise LoggerError(f"Could not extract specified csv file: {path}")

        try:
            error_no = int(self.data)
        except ValueError as e:
            raise LoggerError(f"Error number could not been converted to int: {e}")

        def index_of(row):
            try:
                return int(row[0])
            except (IndexError, ValueError):
                return None  # empty or non-numeric row, e.g. a header

        rows = [row[1] if len(row) > 1 else "" for row in csv_rows if index_of(row) == error_no]
        if len(rows) == 1:
            return rows[0] or f"Error {self.data}"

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
        If the CSV is locked (e.g. opened in Excel) it retries with backoff; if it stays
        locked, the line goes to the pending spool (sys_log/pending.txt) and is written
        to its CSV, in original order, by any later write once that CSV is free.

        :return: None
        """
        self._check_folder_path()
        log_data = self._info.text()

        delays = [0.5, 1.0]  # backoff before 2nd and 3rd attempt
        for attempt in range(len(delays) + 1):
            last_attempt = attempt == len(delays)
            with _write_lock:
                if _flush(self._file_path, log_data, keep_if_locked=last_attempt):
                    return
            # Sleep without holding the lock, so writes for other processes are not blocked
            logging.warning(f"File locked, retrying in {delays[attempt]}s: {self._file_path}")
            time.sleep(delays[attempt])


