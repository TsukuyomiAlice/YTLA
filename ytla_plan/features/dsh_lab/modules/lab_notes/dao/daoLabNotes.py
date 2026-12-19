# coding=utf-8
"""DAO for the single global DSH Lab Notes SQLite database."""

from core.classic.frame.database.func import sqliteConnector

DB_NAME = "dsh_lab_notes"
NOTE_TABLE = "DSH_LAB_NOTES"

_schema_ready = False

_UPDATABLE_COLUMNS = {
    "title": "TITLE",
    "body": "BODY",
    "status": "STATUS",
    "tags": "TAGS",
}


def ensure_schema() -> None:
    """Create the notebook table lazily and idempotently."""
    global _schema_ready
    if _schema_ready:
        return

    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {NOTE_TABLE} (
            NOTE_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            TITLE TEXT NOT NULL,
            BODY TEXT NOT NULL DEFAULT '',
            STATUS TEXT NOT NULL DEFAULT 'spark',
            TAGS TEXT NOT NULL DEFAULT '',
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_DSH_LAB_NOTES_STATUS ON {NOTE_TABLE}(STATUS, UPDATED_AT)",
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_DSH_LAB_NOTES_UPDATED ON {NOTE_TABLE}(UPDATED_AT)",
        [],
    )
    _schema_ready = True


def list_notes() -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT NOTE_ID, TITLE, BODY, STATUS, TAGS, CREATED_AT, UPDATED_AT
        FROM {NOTE_TABLE}
        ORDER BY UPDATED_AT DESC, NOTE_ID DESC
        """,
        [],
    )


def get_note(note_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT NOTE_ID, TITLE, BODY, STATUS, TAGS, CREATED_AT, UPDATED_AT
        FROM {NOTE_TABLE}
        WHERE NOTE_ID = ?
        """,
        (note_id,),
    )
    return rows[0] if rows else None


def create_note(title: str, body: str, status: str, tags: str, created_at: str) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {NOTE_TABLE}(TITLE, BODY, STATUS, TAGS, CREATED_AT, UPDATED_AT)
        VALUES (?, ?, ?, ?, ?, ?)
        RETURNING NOTE_ID
        """,
        (title, body, status, tags, created_at, created_at),
    )
    if not rows:
        raise RuntimeError("笔记创建后没有返回 NOTE_ID")
    return int(rows[0]["NOTE_ID"])


def update_note(note_id: int, fields: dict, updated_at: str) -> None:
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
    params.append(note_id)
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {NOTE_TABLE} SET {', '.join(assignments)} WHERE NOTE_ID = ?",
        tuple(params),
    )


def delete_note(note_id: int) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"DELETE FROM {NOTE_TABLE} WHERE NOTE_ID = ?",
        (note_id,),
    )
