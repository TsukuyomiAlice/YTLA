# coding=utf-8
"""Constants and shared workflow vocabulary for the agile Kanban module."""

SCHEMA_VERSION = "1"
AGENT_PROTOCOL_VERSION = "1"

DEFAULT_BOARD_NAME = "看板"
DEFAULT_BOARD_DESCRIPTION = "可独立配置范围与 AI 的多看板"

LANES = [
    {
        "key": "inbox",
        "title": "收件箱",
        "order": 1,
        "description": "新条目，等待读取或处理",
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
        "description": "正在处理；人类移入此列是 harness 类 AI 的执行许可",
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

WAITING_VALUES = ["agent", "human", "none"]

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

EVENT_TYPES = [
    "item_created",
    "item_updated",
    "item_moved",
    "comment_added",
    "item_assigned",
    "item_transferred",
    "waiting_downgraded",
]

# Scope is fixed during the first-run initialization and can never be changed.
SCOPE_TYPES = [
    {
        "key": "generic",
        "title": "通用",
        "description": "不限定 feature、module 或 card 的通用看板",
    },
    {
        "key": "feature",
        "title": "围绕 feature",
        "description": "以全局 module_type（例如 investment）为上下文",
    },
    {
        "key": "module_subtype",
        "title": "围绕 module type-subtype",
        "description": "以 module_type/module_sub_type 为上下文",
    },
    {
        "key": "card_type",
        "title": "围绕 card_type",
        "description": "以全局 card_type（例如 timer）为上下文",
    },
    {
        "key": "card_subtype",
        "title": "围绕 card type-subtype",
        "description": "以 card_type/card_sub_type 为上下文",
    },
]
SCOPE_KEYS = [scope["key"] for scope in SCOPE_TYPES]

INSTANCE_TYPES = [
    {
        "key": "harness",
        "title": "Harness 实例",
        "description": "类似 DSH 的实例：可参与看板协作，并在 doing 授权后执行工作区操作",
    },
    {
        "key": "api",
        "title": "纯 API 实例",
        "description": "只参与看板协作（读看板、评论、回应、提出 idea、移动条目、等待队列）",
    },
]
INSTANCE_TYPE_KEYS = [item["key"] for item in INSTANCE_TYPES]

TRIGGER_MODES = [
    {
        "key": "all_events",
        "title": "监听全部事件",
        "description": "所有人类事件都可以触发该 AI",
    },
    {
        "key": "mention_or_assign",
        "title": "仅被 @ 或被指派",
        "description": "只有在评论/描述中 @ 该 AI，或条目被指派给该 AI 时触发",
    },
    {
        "key": "new_items",
        "title": "仅处理新条目",
        "description": "只处理新建条目的 item_created 事件",
    },
]
TRIGGER_MODE_KEYS = [mode["key"] for mode in TRIGGER_MODES]

COLLABORATION_PERMISSIONS = [
    "read_board",
    "comment",
    "respond",
    "create_idea",
    "move_item",
    "join_waiting_queue",
]
HARNESS_ONLY_PERMISSIONS = ["workspace_execute"]

BOARD_KINDS = ("kanban", "harness_board")
TRANSFER_MODES = ("copy", "move")
HARNESS_BOARD_KIND = "harness_board"
HARNESS_BOARD_NAME = "DeepSeek Harness Board"
# The existing Harness Board watcher acts as this built-in AI identity.
HARNESS_BOARD_AGENT_IDENTITIES = ["deepseek_harness"]

# Seeded per-board provider catalog. Providers and their versions are managed
# from the Kanban settings page and can be added/updated/deleted freely.
DEFAULT_PROVIDERS = [
    {
        "name": "deepseek",
        "display_name": "DeepSeek",
        "versions": ["deepseek-chat", "deepseek-reasoner", "harness-1"],
    },
    {
        "name": "custom",
        "display_name": "自定义供应商",
        "versions": [],
    },
]

AI_DEFAULT_PROMPT = "你是此看板的协作 AI，请遵循看板协议并在需要时回复、提出 idea 或移动条目。"
RESERVED_IDENTITIES = ("human", "system")
