# coding=utf-8
"""Kanban database configuration.

One logical database holds every agile/kanban board instance. Boards are
isolated logically by BOARD_ID (plan_id + module_id identifies the module
instance that owns a board), which makes cross-board transfer and discovery
straightforward.

    {DATA_SOURCE_PATH}/agile/kanban/kanban.db
"""

db_files = {
    "agile_kanban": "kanban.db"
}
