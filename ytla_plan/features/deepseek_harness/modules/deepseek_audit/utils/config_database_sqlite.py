# coding=utf-8
"""Global feature database for DeepSeek Audit.

This is intentionally NOT scoped by plan_id or module_id. Every watcher run,
DSH session import, and direct DeepSeek API call writes to the same database:

    {DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db
"""

db_files = {
    "deepseek_audit": "deepseek_audit.db"
}
