# coding=utf-8
"""Constants and the shared workflow vocabulary of the Harness Board."""

BOARD_NAME = "DeepSeek Harness Board"
BOARD_DESCRIPTION = "人与 DeepSeek 的共同看板：需求、回应和主动想法。"
SCHEMA_VERSION = "2"
AGENT_PROTOCOL_VERSION = "2"

# Order matters for both the API and the UI. The database stores the key.
LANES = [
    {
        "key": "inbox",
        "title": "收件箱",
        "order": 1,
        "description": "新需求和想法，等待 DeepSeek 读取",
    },
    {
        "key": "planned",
        "title": "已规划",
        "order": 2,
        "description": "已确认，等待开始",
    },
    {
        "key": "doing",
        "title": "进行中",
        "order": 3,
        "description": "正在处理；人类移入此列即允许自动执行",
    },
    {
        "key": "review",
        "title": "待确认",
        "order": 4,
        "description": "完成或已回应，等待对方确认",
    },
    {
        "key": "done",
        "title": "已完成",
        "order": 5,
        "description": "已经结束",
    },
]

DEFAULT_STATUS = "inbox"
DEFAULT_KIND = "request"
DEFAULT_PRIORITY = "medium"
DEFAULT_AUTHOR = "human"
DEFAULT_WAITING_ON = "agent"

KINDS = [
    {"key": "request", "title": "需求"},
    {"key": "idea", "title": "想法"},
    {"key": "task", "title": "任务"},
    {"key": "question", "title": "问题"},
    {"key": "note", "title": "备注"},
]

PRIORITIES = [
    {"key": "low", "title": "低", "weight": 1},
    {"key": "medium", "title": "中", "weight": 2},
    {"key": "high", "title": "高", "weight": 3},
    {"key": "urgent", "title": "紧急", "weight": 4},
]

AUTHORS = ["human", "deepseek_harness"]
WAITING_VALUES = ["agent", "human", "none"]

# A lane has an inherent "who should act next" default. A caller may still
# override waiting_on for an individual item through the API.
DEFAULT_WAITING_BY_STATUS = {
    "inbox": "agent",
    "planned": "none",
    "doing": "none",
    "review": "human",
    "done": "none",
}

STATUS_KEYS = [lane["key"] for lane in LANES]
KIND_KEYS = [kind["key"] for kind in KINDS]
PRIORITY_KEYS = [priority["key"] for priority in PRIORITIES]
PRIORITY_WEIGHT = {priority["key"]: priority["weight"] for priority in PRIORITIES}

META_DEFAULTS = {
    "board_name": BOARD_NAME,
    "board_description": BOARD_DESCRIPTION,
    "schema_version": SCHEMA_VERSION,
    "agent_protocol_version": AGENT_PROTOCOL_VERSION,
}

PROTOCOL_FILENAME = "agent_protocol.md"

# A human moving a card into this lane is the explicit permission signal for
# the automatic watcher to start changing files / doing the task.
WATCHER_APPROVAL_STATUS = "doing"

EVENT_TYPES = [
    "item_created",
    "item_updated",
    "item_moved",
    "comment_added",
    "item_assigned",
    "item_transferred",
    "waiting_downgraded",
]

# Authors are no longer limited to the two built-in identities: kanban transfer
# can carry AI-authored items/comments from other configured AI identities.
AUTHOR_PATTERN = r"^[A-Za-z][A-Za-z0-9_.-]{0,63}$"
