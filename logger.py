import os
import sys
import logging
import traceback
from logging.handlers import SysLogHandler


class SingletonType(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(SingletonType, cls).__call__(*args, **kwargs)
        return cls._instances[cls]

class CustomLoggingHandler(SysLogHandler):
    def emit(self, record):
        if record.levelno == logging.ERROR:
            self.setFormatter(logging.Formatter('%(levelname)s %(asctime)s %(module)s %(pathname)s:%(lineno)d %(message)s'))
        else:
            self.setFormatter(logging.Formatter('%(levelname)s %(asctime)s %(module)s %(message)s'))
        return super().emit(record)

class Logger(object, metaclass=SingletonType):
    def __init__(self) -> logging.Logger:
        self.logger = logging.getLogger("syslog")
        self.logger.propagate = False  # Prevent duplication if root logger is configured

        self.setLevel(os.environ.get("LOGLEVEL", "DEBUG"))

        # Add Syslog handler
        syslog_handler = CustomLoggingHandler(
            facility=SysLogHandler.LOG_DAEMON,
            address=(os.environ.get('SYSLOG_HOST', "127.0.0.1"), int(os.environ.get('SYSLOG_PORT', 514)))
        )
        self.logger.addHandler(syslog_handler)

        # Add stdout handler
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setLevel(logging.DEBUG)
        stdout_handler.setFormatter(logging.Formatter('%(levelname)s %(asctime)s %(message)s'))
        self.logger.addHandler(stdout_handler)

        # Add stderr handler (only for errors and above)
        stderr_handler = logging.StreamHandler(sys.stderr)
        stderr_handler.setLevel(logging.ERROR)
        stderr_handler.setFormatter(logging.Formatter('%(levelname)s %(asctime)s [STDERR] %(message)s'))
        self.logger.addHandler(stderr_handler)

    def setLevel(self, level):
        numeric_level = getattr(logging, level.upper(), logging.NOTSET)
        self.logger.setLevel(numeric_level)

    def getLogger(self) -> logging.Logger:
        return self.logger
    
    def exception(self, msg, *args, exc_info=True, **kwargs):
        if exc_info:
            exc_type, exc_value, exc_tb = sys.exc_info()
            if exc_value:
                tb = traceback.format_exception(exc_type, exc_value, exc_tb)
                tb_one_line = " | ".join(line.strip() for line in tb if line.strip())
                msg = f"{msg} | {tb_one_line}"
        self.logger.error(msg, *args, **kwargs)
