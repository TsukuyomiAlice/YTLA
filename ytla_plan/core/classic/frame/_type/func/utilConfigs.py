# coding = utf-8
import logging
import os

"""
" ################
" YTLA CONFIG FILE
" ################
"""
"""
USEFUL LINKS FOR THIS PROJECT

"""

''' 
Proxy Configuration 
'''
# Proxy settings for external API access
proxies = {
    'http': 'http://192.168.71.118:20172',
    # https -> http
    'https': 'http://192.168.71.118:20172'
}


''' 
Logging Configuration 
'''


def get_log_folder_path():
    """
    Get log directory path with OS-correct separator

    Returns:
        str: Platform-formatted path ensuring:
        - POSIX compliance with forward slashes
        - Windows compliance with backslashes
    """
    s = '/YTLA_DATAS/ytla_plan/logs'
    if os.name == 'posix':
        s = '/YTLA_DATAS/ytla_plan/logs'
    if os.name == 'nt':
        s = 'D:\\YTLA_DATA\\ytla_plan\\logs'
    return s


log_folder_path = get_log_folder_path()

# Default log level
log_level_info = logging.INFO
log_level_warning = logging.WARNING
log_level_error = logging.ERROR
log_level_critical = logging.CRITICAL

'''
Read-only runtime configuration

YTLA_READONLY=1 (or true/yes/on) enables read-only mode:
- loggers skip file handlers and do not require a writable log directory;
- sqlite connections open existing databases with URI mode=ro without
  creating directories or files, and write statements fail explicitly.

YTLA_LOG_TO_FILE=0 (or false/no/off) disables file logging independently.
Default behavior (both variables unset) is unchanged.
'''
READONLY_ENV_VAR = 'YTLA_READONLY'
LOG_TO_FILE_ENV_VAR = 'YTLA_LOG_TO_FILE'

_TRUE_VALUES = {'1', 'true', 'yes', 'on'}
_FALSE_VALUES = {'0', 'false', 'no', 'off'}


def is_readonly_mode():
    """Return True when the process is running in read-only mode."""
    value = os.environ.get(READONLY_ENV_VAR)
    if value is None:
        return False
    return str(value).strip().lower() in _TRUE_VALUES


def is_log_to_file_enabled():
    """Return False when file logging is explicitly disabled or read-only."""
    if is_readonly_mode():
        return False
    value = os.environ.get(LOG_TO_FILE_ENV_VAR)
    if value is None:
        return True
    return str(value).strip().lower() not in _FALSE_VALUES
