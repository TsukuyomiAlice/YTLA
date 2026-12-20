# coding=utf-8
"""DAO for the single global DSH Lab Idea Incubator SQLite database."""

from core.classic.frame.database.func import sqliteConnector

DB_NAME = "dsh_lab_idea_incubator"
IDEA_TABLE = "DSH_LAB_IDEA_INCUBATOR"

_schema_ready = False

_COLUMNS = (
    "IDEA_ID, TITLE, CATEGORY, STATUS, BOARD_CARD_ID, "
    "TARGET_FEATURE, NOTES, CREATED_AT, UPDATED_AT"
)

_UPDATABLE_COLUMNS = {
    "title": "TITLE",
    "category": "CATEGORY",
    "status": "STATUS",
    "board_card_id": "BOARD_CARD_ID",
    "target_feature": "TARGET_FEATURE",
    "notes": "NOTES",
}


def ensure_schema() -> None:
    """Create the idea incubator table lazily and idempotently."""
    global _schema_ready
    if _schema_ready:
        return

    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {IDEA_TABLE} (
            IDEA_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            TITLE TEXT NOT NULL,
            CATEGORY TEXT NOT NULL DEFAULT 'feature',
            STATUS TEXT NOT NULL DEFAULT 'proposed',
            BOARD_CARD_ID INTEGER,
            TARGET_FEATURE TEXT NOT NULL DEFAULT '',
            NOTES TEXT NOT NULL DEFAULT '',
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_DSH_LAB_IDEAS_STATUS ON {IDEA_TABLE}(STATUS, UPDATED_AT)",
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_DSH_LAB_IDEAS_CATEGORY ON {IDEA_TABLE}(CATEGORY, UPDATED_AT)",
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_DSH_LAB_IDEAS_UPDATED ON {IDEA_TABLE}(UPDATED_AT)",
        [],
    )
    _schema_ready = True


def list_ideas() -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT {_COLUMNS}
        FROM {IDEA_TABLE}
        ORDER BY UPDATED_AT DESC, IDEA_ID DESC
        """,
        [],
    )


def get_idea(idea_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT {_COLUMNS}
        FROM {IDEA_TABLE}
        WHERE IDEA_ID = ?
        """,
        (idea_id,),
    )
    return rows[0] if rows else None


def list_board_card_ids() -> set[int]:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT BOARD_CARD_ID
        FROM {IDEA_TABLE}
        WHERE BOARD_CARD_ID IS NOT NULL
        """,
        [],
    )
    return {
        int(row["BOARD_CARD_ID"])
        for row in rows
        if row.get("BOARD_CARD_ID") is not None
    }


def create_idea(
    title: str,
    category: str,
    status: str,
    board_card_id: int | None,
    target_feature: str,
    notes: str,
    created_at: str,
) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {IDEA_TABLE}(
            TITLE, CATEGORY, STATUS, BOARD_CARD_ID,
            TARGET_FEATURE, NOTES, CREATED_AT, UPDATED_AT
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        RETURNING IDEA_ID
        """,
        (
            title,
            category,
            status,
            board_card_id,
            target_feature,
            notes,
            created_at,
            created_at,
        ),
    )
    if not rows:
        raise RuntimeError("点子创建后没有返回 IDEA_ID")
    return int(rows[0]["IDEA_ID"])


def update_idea(idea_id: int, fields: dict, updated_at: str) -> None:
    ensure_schema()
    assignments = []
    params = []
    for key, value in fields.items():
        column = _UPDATABLE_COLUMNS.get(key)
        if column is None:
            continue
        assignments.append(f"{column} = ?")
        params.append(value)
    if not assignments:
        return
    assignments.append("UPDATED_AT = ?")
    params.append(updated_at)
    params.append(idea_id)
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {IDEA_TABLE} SET {', '.join(assignments)} WHERE IDEA_ID = ?",
        tuple(params),
    )


def delete_idea(idea_id: int) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"DELETE FROM {IDEA_TABLE} WHERE IDEA_ID = ?",
        (idea_id,),
    )
