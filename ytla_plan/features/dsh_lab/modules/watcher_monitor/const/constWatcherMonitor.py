# coding=utf-8
"""Constants for the DSH Lab read-only Watcher Monitor module."""

LAB_NAME = "DSH_lab"

WATCHER_RELATIVE_DIR = ("deepseek_harness", "harness_board")
STATE_FILENAME = "watcher_state.json"
LOG_FILENAME = "watcher.log"

MAX_DAILY_IDEAS = 3
ASIA_SHANGHAI_OFFSET_HOURS = 8
ASIA_SHANGHAI_LABEL = "Asia/Shanghai"

DEFAULT_LOG_TAIL_LINES = 50
MAX_LOG_TAIL_LINES = 200
MAX_LOG_LINE_CHARS = 500
MAX_LOG_READ_BYTES = 256 * 1024

KNOWN_IDEA_STATUSES = ("running", "done", "failed")
