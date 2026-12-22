# coding=utf-8
"""Constants for the deepseek_audit module."""

import os

DB_NAME = "deepseek_audit"
RUN_TABLE = "DEEPSEEK_AUDIT_RUNS"
STEP_TABLE = "DEEPSEEK_AUDIT_STEPS"
TRACE_TABLE = "DEEPSEEK_AUDIT_TRACE"

AUDIT_DIR_RELATIVE = ("deepseek_harness", "deepseek_audit")
PRICES_FILENAME = "prices.json"

DEFAULT_HUMAN_USER_NAME = "Tsukuyomi Alice"
DEFAULT_AGENT_USER_NAME = "deepseek_harness"
USER_NAME_ENV = "DEEPSEEK_AUDIT_USER_NAME"
REGION_ENV = "DEEPSEEK_AUDIT_REGION"
DSH_HOME_ENV = "DSH_HOME"
AUTO_SYNC_INTERVAL_ENV = "DEEPSEEK_AUDIT_SYNC_INTERVAL"

SOURCES = ("watcher", "dsh_gui", "direct_api")
SOURCE_LABELS = {
    "watcher": "Watcher 自动运行",
    "dsh_gui": "DSH GUI 会话",
    "direct_api": "项目内直接 API 调用",
}

TRIGGER_SOURCES = (
    "watcher_reply",
    "watcher_execute",
    "watcher_daily_idea",
    "dsh_gui_session",
    "direct_api_http",
    "direct_api_openai",
    "direct_api_ytla_ai",
)
TRIGGER_SOURCE_LABELS = {
    "watcher_reply": "看板事件自助回应 (Watcher reply)",
    "watcher_execute": "看板批准执行 (Watcher execute)",
    "watcher_daily_idea": "每日想法生成 (Watcher daily idea)",
    "dsh_gui_session": "DSH GUI 会话",
    "direct_api_http": "项目直接调用 DeepSeek API (HTTP)",
    "direct_api_openai": "项目直接调用 DeepSeek API (OpenAI SDK)",
    "direct_api_ytla_ai": "ytla_ai DeepSeek 调用",
}

STATUSES = ("completed", "failed", "running", "interrupted")
STATUS_LABELS = {
    "completed": "已完成",
    "failed": "失败",
    "running": "运行中",
    "interrupted": "中断",
}

LINK_METHODS = ("direct", "time_window", "unmatched", "direct_api")
LINK_METHOD_LABELS = {
    "direct": "精确关联会话",
    "time_window": "时间窗口关联",
    "unmatched": "未关联会话",
    "direct_api": "直接 API 调用（无会话）",
}

DEFAULT_REGION = "cn"
DEFAULT_DISPLAY_CURRENCY = "CNY"
DEFAULT_EXCHANGE_RATES_TO_CNY = {"CNY": 1.0, "USD": 7.2}

# Prices are per 1,000,000 tokens. They are editable estimates: defaults can
# be overridden by writing {DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/prices.json
# with the same shape as DEFAULT_PRICE_CONFIG.
DEFAULT_PRICE_CONFIG = {
    "default_region": DEFAULT_REGION,
    "display_currency": DEFAULT_DISPLAY_CURRENCY,
    "exchange_rates_to_cny": dict(DEFAULT_EXCHANGE_RATES_TO_CNY),
    "regions": {
        "cn": {
            "label": "DeepSeek 国内",
            "currency": "CNY",
            "models": {
                "deepseek-chat": {
                    "cache_hit": 0.5,
                    "cache_miss": 2.0,
                    "output": 8.0,
                    "cache_write": 0.0,
                },
                "deepseek-reasoner": {
                    "cache_hit": 1.0,
                    "cache_miss": 4.0,
                    "output": 16.0,
                    "cache_write": 0.0,
                },
                "deepseek-flash": {
                    "cache_hit": 0.5,
                    "cache_miss": 2.0,
                    "output": 8.0,
                    "cache_write": 0.0,
                },
            },
            "fallback_model": "deepseek-chat",
        },
        "global": {
            "label": "DeepSeek 海外",
            "currency": "USD",
            "models": {
                "deepseek-chat": {
                    "cache_hit": 0.07,
                    "cache_miss": 0.27,
                    "output": 1.10,
                    "cache_write": 0.0,
                },
                "deepseek-reasoner": {
                    "cache_hit": 0.14,
                    "cache_miss": 0.55,
                    "output": 2.19,
                    "cache_write": 0.0,
                },
                "deepseek-flash": {
                    "cache_hit": 0.07,
                    "cache_miss": 0.27,
                    "output": 1.10,
                    "cache_write": 0.0,
                },
            },
            "fallback_model": "deepseek-chat",
        },
    },
}

MAX_LIST_LIMIT = 200
DEFAULT_LIST_LIMIT = 50
MAX_TEXT_QUERY = 200
SESSION_FILE_NAMES = ("session.v4.jsonl.zstd", "session.v4.jsonl")
SESSION_SCAN_LIMIT_DIRS = 500
TIME_WINDOW_TOLERANCE_BEFORE_SECONDS = 2
TIME_WINDOW_TOLERANCE_AFTER_SECONDS = 15


def default_user_name() -> str:
    value = os.environ.get(USER_NAME_ENV)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return DEFAULT_HUMAN_USER_NAME


def default_region() -> str:
    value = os.environ.get(REGION_ENV)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return DEFAULT_REGION
