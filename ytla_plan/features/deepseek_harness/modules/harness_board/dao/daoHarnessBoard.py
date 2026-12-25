# coding=utf-8
"""DAO for the single global Harness Board SQLite database."""

from core.classic.frame.database.func import sqliteConnector
from core.classic.frame._type.func import utilConfigs
from ..const import constHarnessBoard as const

DB_NAME = "deepseek_harness_board"
META_TABLE = "HARNESS_BOARD_META"
ITEM_TABLE = "HARNESS_BOARD_ITEMS"
COMMENT_TABLE = "HARNESS_BOARD_COMMENTS"
EVENT_TABLE = "HARNESS_BOARD_EVENTS"

_schema_ready = False


def ensure_schema() -> None:
    """Create the board tables lazily and make metadata initialization idempotent."""
    global _schema_ready
    if _schema_ready:
        return
    if utilConfigs.is_readonly_mode():
        # Read-only connections must not attempt schema creation, upgrades, or
        # metadata inserts. Queries still fail clearly if tables are missing.
        return

    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {META_TABLE} (
            META_KEY TEXT PRIMARY KEY,
            META_VALUE TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {ITEM_TABLE} (
            ITEM_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            TITLE TEXT NOT NULL,
            BODY TEXT NOT NULL DEFAULT '',
            KIND TEXT NOT NULL DEFAULT 'request',
            AUTHOR TEXT NOT NULL DEFAULT 'human',
            STATUS TEXT NOT NULL DEFAULT 'inbox',
            WAITING_ON TEXT NOT NULL DEFAULT 'agent',
            PRIORITY TEXT NOT NULL DEFAULT 'medium',
            TAGS TEXT NOT NULL DEFAULT '',
            SORT_ORDER INTEGER NOT NULL DEFAULT 0,
            ASSIGNED_AGENT TEXT NOT NULL DEFAULT '',
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL,
            COMPLETED_AT TEXT,
            SOURCE_BOARD_KIND TEXT NOT NULL DEFAULT '',
            SOURCE_BOARD_ID INTEGER,
            SOURCE_BOARD_NAME TEXT NOT NULL DEFAULT '',
            SOURCE_ITEM_ID INTEGER,
            IMPORTED_AT TEXT
        )
        """,
        [],
    )
    _ensure_item_columns()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {COMMENT_TABLE} (
            COMMENT_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            ITEM_ID INTEGER NOT NULL,
            AUTHOR TEXT NOT NULL,
            BODY TEXT NOT NULL,
            CREATED_AT TEXT NOT NULL
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_HARNESS_BOARD_ITEM_STATUS ON {ITEM_TABLE}(STATUS, SORT_ORDER)",
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_HARNESS_BOARD_ITEM_WAITING ON {ITEM_TABLE}(WAITING_ON)",
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_HARNESS_BOARD_COMMENT_ITEM ON {COMMENT_TABLE}(ITEM_ID, CREATED_AT)",
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {EVENT_TABLE} (
            EVENT_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            ITEM_ID INTEGER NOT NULL,
            EVENT_TYPE TEXT NOT NULL,
            ACTOR TEXT NOT NULL,
            DETAIL TEXT NOT NULL DEFAULT '{{}}',
            CREATED_AT TEXT NOT NULL
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"CREATE INDEX IF NOT EXISTS IDX_HARNESS_BOARD_EVENT_ITEM ON {EVENT_TABLE}(ITEM_ID, EVENT_ID)",
        [],
    )

    now = _now_hint()
    for key, value in const.META_DEFAULTS.items():
        sqliteConnector.execute_cursor(
            DB_NAME,
            f"INSERT OR IGNORE INTO {META_TABLE}(META_KEY, META_VALUE, UPDATED_AT) VALUES (?, ?, ?)",
            (key, value, now),
        )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"INSERT OR IGNORE INTO {META_TABLE}(META_KEY, META_VALUE, UPDATED_AT) VALUES (?, ?, ?)",
        ("created_at", now, now),
    )
    # Schema upgrades are additive and idempotent. Keep the stored metadata in
    # sync with the version supported by this code.
    for key, value in (
        ("schema_version", const.SCHEMA_VERSION),
        ("agent_protocol_version", const.AGENT_PROTOCOL_VERSION),
    ):
        sqliteConnector.execute_cursor(
            DB_NAME,
            f"UPDATE {META_TABLE} SET META_VALUE = ?, UPDATED_AT = ? WHERE META_KEY = ? AND META_VALUE <> ?",
            (value, now, key, value),
        )

    _schema_ready = True


def _ensure_item_columns() -> None:
    """Add transfer/source columns to existing board databases idempotently."""
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"PRAGMA table_info({ITEM_TABLE})",
        [],
    )
    existing = {row.get("name") for row in rows}
    additions = (
        ("ASSIGNED_AGENT", "TEXT NOT NULL DEFAULT ''"),
        ("SOURCE_BOARD_KIND", "TEXT NOT NULL DEFAULT ''"),
        ("SOURCE_BOARD_ID", "INTEGER"),
        ("SOURCE_BOARD_NAME", "TEXT NOT NULL DEFAULT ''"),
        ("SOURCE_ITEM_ID", "INTEGER"),
        ("IMPORTED_AT", "TEXT"),
    )
    for column, definition in additions:
        if column not in existing:
            sqliteConnector.execute_cursor(
                DB_NAME,
                f"ALTER TABLE {ITEM_TABLE} ADD COLUMN {column} {definition}",
                [],
            )


def _now_hint() -> str:
    # The process layer supplies the authoritative timestamp on every write.
    # This small helper exists only for first-run defaults.
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def get_meta() -> dict:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT META_KEY, META_VALUE FROM {META_TABLE}",
        [],
    )
    return {row["META_KEY"]: row["META_VALUE"] for row in rows}


def list_items() -> list[dict]:
    ensure_schema()
    sql = f"""
        SELECT i.*,
               (SELECT COUNT(*) FROM {COMMENT_TABLE} c WHERE c.ITEM_ID = i.ITEM_ID) AS COMMENT_COUNT
        FROM {ITEM_TABLE} i
        ORDER BY i.SORT_ORDER ASC, i.ITEM_ID ASC
    """
    return sqliteConnector.execute_cursor(DB_NAME, sql, [])


def get_item(item_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT i.*,
               (SELECT COUNT(*) FROM {COMMENT_TABLE} c WHERE c.ITEM_ID = i.ITEM_ID) AS COMMENT_COUNT
        FROM {ITEM_TABLE} i
        WHERE i.ITEM_ID = ?
        """,
        (item_id,),
    )
    return rows[0] if rows else None


def list_comments(item_id: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT COMMENT_ID, ITEM_ID, AUTHOR, BODY, CREATED_AT FROM {COMMENT_TABLE} WHERE ITEM_ID = ? ORDER BY COMMENT_ID ASC",
        (item_id,),
    )


def next_sort_order(status: str) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT COALESCE(MAX(SORT_ORDER), 0) + 1 AS NEXT_ORDER FROM {ITEM_TABLE} WHERE STATUS = ?",
        (status,),
    )
    return int(rows[0]["NEXT_ORDER"]) if rows else 1


def create_item(record: dict) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {ITEM_TABLE}(
            TITLE, BODY, KIND, AUTHOR, STATUS, WAITING_ON, PRIORITY, TAGS,
            SORT_ORDER, ASSIGNED_AGENT, CREATED_AT, UPDATED_AT, COMPLETED_AT,
            SOURCE_BOARD_KIND, SOURCE_BOARD_ID, SOURCE_BOARD_NAME, SOURCE_ITEM_ID, IMPORTED_AT
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        RETURNING ITEM_ID
        """,
        (
            record["title"],
            record["body"],
            record["kind"],
            record["author"],
            record["status"],
            record["waiting_on"],
            record["priority"],
            record["tags"],
            record["sort_order"],
            record.get("assigned_agent", ""),
            record["created_at"],
            record["updated_at"],
            record.get("completed_at"),
            record.get("source_board_kind", ""),
            record.get("source_board_id"),
            record.get("source_board_name", ""),
            record.get("source_item_id"),
            record.get("imported_at"),
        ),
    )
    if not rows:
        raise RuntimeError("看板条目创建后没有返回 ITEM_ID")
    return int(rows[0]["ITEM_ID"])


def update_item(item_id: int, updates: dict) -> None:
    ensure_schema()
    allowed = ("title", "body", "kind", "priority", "tags")
    fields = [field for field in allowed if field in updates]
    if not fields:
        return

    sql = (
        f"UPDATE {ITEM_TABLE} SET "
        + ", ".join(f"{field} = ?" for field in fields)
        + ", UPDATED_AT = ? WHERE ITEM_ID = ?"
    )
    params = [updates[field] for field in fields]
    params.extend([updates["updated_at"], item_id])
    sqliteConnector.execute_cursor(DB_NAME, sql, params)


def move_item(item_id: int, status: str, waiting_on: str, sort_order: int,
              updated_at: str, completed_at: str | None) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        UPDATE {ITEM_TABLE}
        SET STATUS = ?, WAITING_ON = ?, SORT_ORDER = ?, UPDATED_AT = ?, COMPLETED_AT = ?
        WHERE ITEM_ID = ?
        """,
        (status, waiting_on, sort_order, updated_at, completed_at, item_id),
    )


def set_waiting_on(item_id: int, waiting_on: str, updated_at: str) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {ITEM_TABLE} SET WAITING_ON = ?, UPDATED_AT = ? WHERE ITEM_ID = ?",
        (waiting_on, updated_at, item_id),
    )


def touch_item(item_id: int, updated_at: str) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {ITEM_TABLE} SET UPDATED_AT = ? WHERE ITEM_ID = ?",
        (updated_at, item_id),
    )


def add_comment(item_id: int, author: str, body: str, created_at: str) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {COMMENT_TABLE}(ITEM_ID, AUTHOR, BODY, CREATED_AT)
        VALUES (?, ?, ?, ?)
        RETURNING COMMENT_ID
        """,
        (item_id, author, body, created_at),
    )
    if not rows:
        raise RuntimeError("评论创建后没有返回 COMMENT_ID")
    return int(rows[0]["COMMENT_ID"])


def add_event(item_id: int, event_type: str, actor: str, detail: str, created_at: str) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {EVENT_TABLE}(ITEM_ID, EVENT_TYPE, ACTOR, DETAIL, CREATED_AT)
        VALUES (?, ?, ?, ?, ?)
        RETURNING EVENT_ID
        """,
        (item_id, event_type, actor, detail, created_at),
    )
    if not rows:
        raise RuntimeError("看板事件创建后没有返回 EVENT_ID")
    return int(rows[0]["EVENT_ID"])


def list_events(after_event_id: int, limit: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT EVENT_ID, ITEM_ID, EVENT_TYPE, ACTOR, DETAIL, CREATED_AT
        FROM {EVENT_TABLE}
        WHERE EVENT_ID > ?
        ORDER BY EVENT_ID ASC
        LIMIT ?
        """,
        (after_event_id, limit),
    )


def latest_event_id() -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT COALESCE(MAX(EVENT_ID), 0) AS MAX_EVENT_ID FROM {EVENT_TABLE}",
        [],
    )
    return int(rows[0]["MAX_EVENT_ID"]) if rows else 0


def list_events_for_item(item_id: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT EVENT_ID, ITEM_ID, EVENT_TYPE, ACTOR, DETAIL, CREATED_AT
        FROM {EVENT_TABLE}
        WHERE ITEM_ID = ?
        ORDER BY EVENT_ID ASC
        """,
        (item_id,),
    )


def delete_item(item_id: int) -> None:
    """Physically delete an item together with its comments and events."""
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"DELETE FROM {COMMENT_TABLE} WHERE ITEM_ID = ?",
        (item_id,),
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"DELETE FROM {EVENT_TABLE} WHERE ITEM_ID = ?",
        (item_id,),
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"DELETE FROM {ITEM_TABLE} WHERE ITEM_ID = ?",
        (item_id,),
    )
