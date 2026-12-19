# coding=utf-8
"""Global feature database for DSH Lab Idea Incubator.

This is intentionally NOT scoped by plan_id or module_id. Every Plan and every
Module instance in this YTLA project opens the same idea incubator database:

    {DATA_SOURCE_PATH}/dsh_lab/idea_incubator/idea_incubator.db

The incubator tracks daily ideas across Plans until they are promoted or
archived, so one logical database key maps to one SQLite file.
"""

db_files = {
    "dsh_lab_idea_incubator": "idea_incubator.db"
}
