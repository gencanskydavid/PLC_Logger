import os
import sys
import logging

def setup_logging(app_name: str):
    """
    Sets up file-based logging for the application, redirecting all stdout/stderr,
    Flask/werkzeug logs, and uncaught exceptions to a persistent log file.
    Crucial for cx_Freeze Win32GUI apps where console output is discarded.
    """
    # Resolve the base directory of the project
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        # If in modules/ folder, go up to project root
        base_dir = os.path.dirname(os.path.abspath(__file__))
        if os.path.basename(base_dir) == 'modules':
            base_dir = os.path.dirname(base_dir)

    log_dir = os.path.join(base_dir, 'sys_log')
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, f"{app_name}.log")
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    
    # Remove existing handlers to avoid duplicates
    logger.handlers = []
    
    # Add file handler
    try:
        file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
        formatter = logging.Formatter('%(asctime)s [%(levelname)s] (%(threadName)-10s) %(message)s')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        # Fallback if writing fails
        print(f"Failed to initialize file logger: {e}", file=sys.stderr)
        return

    # 1. Uncaught Exception Hook
    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        logging.critical("Uncaught Exception occurred in application:", exc_info=(exc_type, exc_value, exc_traceback))
        
    sys.excepthook = handle_exception

    # 2. Redirect sys.stderr to logger so any unhandled library crashes are captured
    class StreamToLogger:
        def __init__(self, logger_obj, log_level):
            self.logger = logger_obj
            self.log_level = log_level

        def write(self, buf):
            for line in buf.rstrip().splitlines():
                clean_line = line.strip()
                if clean_line:
                    self.logger.log(self.log_level, clean_line)

        def flush(self):
            pass

    sys.stderr = StreamToLogger(logging.getLogger(), logging.ERROR)
    
    logging.info(f"=== Application '{app_name}' initialized ===")
    logging.info(f"Log path: {log_file}")
