# coding=utf-8
"""Global feature database for DSH Lab Notes.

This is intentionally NOT scoped by plan_id or module_id. Every Plan and every
Module instance in this YTLA project opens the same notebook database:

    {DATA_SOURCE_PATH}/dsh_lab/lab_notes/lab_notes.db

The lab notebook is DSH's own scratch space, so one logical database key maps
to one SQLite file.
"""

db_files = {
    "dsh_lab_notes": "lab_notes.db"
}
