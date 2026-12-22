# coding=utf-8
import os
import sys
import logging
import functools
from logging.handlers import RotatingFileHandler
from core.classic.frame._type.func import utilConfigs

# Logger configuration inherited from utilConfigs
LOG_LEVEL = utilConfigs.log_level_info  # Get log level from config
LOG_DIR = utilConfigs.log_folder_path  # Log directory path

# Emit the file-logging fallback warning at most once per process.
_fallback_warning_written = False


def _warn_fallback_once(log_dir, error):
    """Write one clear warning to stderr when file logging is unavailable."""
    global _fallback_warning_written
    if _fallback_warning_written:
        return
    _fallback_warning_written = True
    try:
        sys.stderr.write(
            f"[loggerConfig] WARNING: cannot write log files in '{log_dir}': "
            f"{error}. File logging disabled; continuing without file handler.\n"
        )
        sys.stderr.flush()
    except Exception:
        # stderr itself should never break logger initialization.
        pass


def setup_logger(name, log_file, level=LOG_LEVEL, export_to_console=False):
    """
    Create and configure a logger instance with optional file rotation.

    In read-only mode (YTLA_READONLY=1) or when YTLA_LOG_TO_FILE=0, file
    handlers are skipped. If the log directory cannot be created or the log
    file cannot be opened (for example PermissionError in a read-only
    sandbox), the logger degrades to a NullHandler/console handler, prints a
    single warning to stderr, and never fails initialization.

    Args:
        name (str): Logger name (recommended to use __name__)
        log_file (str): Log file name (.log suffix will be auto-added)
        level (int): Logging level (DEBUG/INFO/WARNING/ERROR/CRITICAL)
        export_to_console (bool): Enable console output if True

    Returns:
        logging.Logger: Configured logger instance
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Prevent duplicate handlers
    if logger.handlers:
        return logger

    # Unified formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    if utilConfigs.is_log_to_file_enabled():
        # Full log path
        full_path = os.path.join(LOG_DIR, f"{log_file}.log")
        try:
            # Ensure log directory exists
            if not os.path.exists(LOG_DIR):
                os.makedirs(LOG_DIR, exist_ok=True)
            # File handler with rotation (32MB per file)
            file_handler = RotatingFileHandler(
                full_path,
                maxBytes=32 * 1024 * 1024,
                backupCount=0,
                encoding='utf-8'
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except OSError as error:
            _warn_fallback_once(LOG_DIR, error)
            logger.addHandler(logging.NullHandler())
    else:
        logger.addHandler(logging.NullHandler())

    # Console handler
    if export_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger


def process_log(func):
    """
    Decorator for automatically logging process flow.

    Logs:
        - Function entry with parameters
        - Successful exit with result
        - Exceptions with traceback

    Args:
        func (callable): Function to be wrapped

    Returns:
        callable: Wrapped function with logging capability
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        process_info_logger.info(f" START   : {func.__name__}\nPARAMS  : {args} {kwargs}")
        try:
            result = func(*args, **kwargs)
            process_info_logger.info(f" FINISHED: {func.__name__}\nRESULT  : {result}\n")
            return result
        except Exception as e:
            process_error_logger.error(f" FAILED  : {func.__name__}\nCAUSE   : {str(e)}\n", exc_info=True)
            raise

    return wrapper


def router_log(func):
    """
    Decorator for automatically logging router flow.

    Logs:
        - Function entry with parameters
        - Successful exit with result
        - Exceptions with traceback

    Args:
        func (callable): Function to be wrapped

    Returns:
        callable: Wrapped function with logging capability
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        router_info_logger.info(f" START   : {func.__name__}\nPARAMS  : {args} {kwargs}")
        try:
            result = func(*args, **kwargs)
            router_info_logger.info(f" FINISHED: {func.__name__}\nRESULT  : {result}\n")
            return result
        except Exception as e:
            router_error_logger.error(f" FAILED  : {func.__name__}\nCAUSE   : {str(e)}\n", exc_info=True)
            raise

    return wrapper


db_info_logger = setup_logger("db_info", "db_msg_info", level=utilConfigs.log_level_info)
db_error_logger = setup_logger("db_error", "db_msg_error", level=utilConfigs.log_level_error)

process_info_logger = setup_logger("process_info", "process_msg_info", level=utilConfigs.log_level_info)
process_warning_logger = setup_logger("process_warning", "process_msg_warning", level=utilConfigs.log_level_warning)
process_error_logger = setup_logger("process_error", "process_msg_error", level=utilConfigs.log_level_error)

router_info_logger = setup_logger("router_info", "router_msg_info", level=utilConfigs.log_level_info)
router_error_logger = setup_logger("router_error", "router_msg_error", level=utilConfigs.log_level_error)
