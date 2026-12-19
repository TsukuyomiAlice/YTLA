# coding=utf-8
"""Constants and vocabulary for the DSH Lab Notes module."""

LAB_NAME = "DSH_lab"
NOTE_STATUSES = [
    {"key": "spark", "title": "火花", "order": 1},
    {"key": "running", "title": "进行中", "order": 2},
    {"key": "parked", "title": "暂存", "order": 3},
    {"key": "done", "title": "已归档", "order": 4},
]
STATUS_KEYS = [status["key"] for status in NOTE_STATUSES]
DEFAULT_STATUS = "spark"
MAX_TITLE_CHARS = 120
MAX_BODY_CHARS = 20000
MAX_TAGS = 12
MAX_TAG_CHARS = 24
