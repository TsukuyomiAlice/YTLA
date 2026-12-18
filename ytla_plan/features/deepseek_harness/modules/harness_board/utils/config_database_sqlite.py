# coding=utf-8
"""Global feature database for Harness Board.

This is intentionally NOT scoped by plan_id or module_id. Every Plan and every
Module instance in this YTLA project opens the same board database:

    {DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db

One logical database key, one SQLite file. See the module's agent_protocol.md.
"""

db_files = {
    "deepseek_harness_board": "harness_board.db"
}
