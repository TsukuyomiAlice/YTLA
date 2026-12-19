# coding=utf-8
"""Constants and vocabulary for the DSH Lab Idea Incubator module."""

LAB_NAME = "DSH_lab"
IDEA_CATEGORIES = [
    {"key": "framework", "title": "框架改进", "order": 1},
    {"key": "collaboration", "title": "协作优化", "order": 2},
    {"key": "feature", "title": "新功能", "order": 3},
]
IDEA_STATUSES = [
    {"key": "proposed", "title": "已提出", "order": 1},
    {"key": "incubating", "title": "孵化中", "order": 2},
    {"key": "promoted", "title": "已落地", "order": 3},
    {"key": "archived", "title": "已归档", "order": 4},
]
CATEGORY_KEYS = [category["key"] for category in IDEA_CATEGORIES]
STATUS_KEYS = [status["key"] for status in IDEA_STATUSES]
DEFAULT_CATEGORY = "feature"
DEFAULT_STATUS = "proposed"
MAX_TITLE_CHARS = 120
MAX_TARGET_FEATURE_CHARS = 120
MAX_NOTES_CHARS = 20000
