# coding=utf-8
"""DAO for the global agile Kanban SQLite database.

All kanban boards live in one database and are isolated by BOARD_ID. The
Harness Board keeps its own global database; transfer logic bridges the two.
"""

import sqlite3

from core.classic.frame.database.func import sqliteConnector
from core.classic.frame._type.func import utilConfigs

DB_NAME = "agile_kanban"
BOARD_TABLE = "KANBAN_BOARDS"
ITEM_TABLE = "KANBAN_ITEMS"
COMMENT_TABLE = "KANBAN_COMMENTS"
EVENT_TABLE = "KANBAN_EVENTS"
PROVIDER_TABLE = "KANBAN_AI_PROVIDERS"
AGENT_TABLE = "KANBAN_AI_AGENTS"
CLAIM_TABLE = "KANBAN_AI_EVENT_CLAIMS"
TRANSFER_TABLE = "KANBAN_TRANSFERS"

_schema_ready = False


def reset_schema_cache() -> None:
    """Reset the process-local schema flag (primarily for tests)."""
    global _schema_ready
    _schema_ready = False


def ensure_schema() -> None:
    """Create all kanban tables lazily and idempotently."""
    global _schema_ready
    if _schema_ready:
        return
    if utilConfigs.is_readonly_mode():
        return

    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {BOARD_TABLE} (
            BOARD_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            PLAN_ID INTEGER NOT NULL,
            MODULE_ID INTEGER NOT NULL,
            NAME TEXT NOT NULL,
            DESCRIPTION TEXT NOT NULL DEFAULT '',
            SCOPE_TYPE TEXT NOT NULL DEFAULT '',
            SCOPE_FEATURE TEXT NOT NULL DEFAULT '',
            SCOPE_SUBTYPE TEXT NOT NULL DEFAULT '',
            SCOPE_DISPLAY TEXT NOT NULL DEFAULT '',
            INITIALIZED INTEGER NOT NULL DEFAULT 0,
            INITIALIZED_AT TEXT,
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL,
            UNIQUE(PLAN_ID, MODULE_ID)
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {ITEM_TABLE} (
            ITEM_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            BOARD_ID INTEGER NOT NULL,
            TITLE TEXT NOT NULL,
            BODY TEXT NOT NULL DEFAULT '',
            KIND TEXT NOT NULL DEFAULT 'request',
            AUTHOR TEXT NOT NULL DEFAULT 'human',
            STATUS TEXT NOT NULL DEFAULT 'inbox',
            WAITING_ON TEXT NOT NULL DEFAULT 'none',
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
            IMPORTED_AT TEXT,
            TRANSFERRED_OUT INTEGER NOT NULL DEFAULT 0,
            TRANSFERRED_AT TEXT,
            TRANSFERRED_TO_KIND TEXT NOT NULL DEFAULT '',
            TRANSFERRED_TO_ID INTEGER
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {COMMENT_TABLE} (
            COMMENT_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            ITEM_ID INTEGER NOT NULL,
            AUTHOR TEXT NOT NULL,
            BODY TEXT NOT NULL,
            CREATED_AT TEXT NOT NULL,
            SOURCE_COMMENT_ID INTEGER
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {EVENT_TABLE} (
            EVENT_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            BOARD_ID INTEGER NOT NULL,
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
        f"""
        CREATE TABLE IF NOT EXISTS {PROVIDER_TABLE} (
            PROVIDER_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            BOARD_ID INTEGER NOT NULL,
            NAME TEXT NOT NULL,
            DISPLAY_NAME TEXT NOT NULL DEFAULT '',
            VERSIONS TEXT NOT NULL DEFAULT '[]',
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL,
            UNIQUE(BOARD_ID, NAME)
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {AGENT_TABLE} (
            AGENT_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            BOARD_ID INTEGER NOT NULL,
            NAME TEXT NOT NULL,
            IDENTITY TEXT NOT NULL,
            PROVIDER TEXT NOT NULL,
            VERSION TEXT NOT NULL,
            INSTANCE_TYPE TEXT NOT NULL DEFAULT 'api',
            PROMPT TEXT NOT NULL DEFAULT '',
            TRIGGER_MODE TEXT NOT NULL DEFAULT 'all_events',
            PERMISSIONS TEXT NOT NULL DEFAULT '{{}}',
            CREDENTIAL_REF TEXT NOT NULL DEFAULT '',
            ENABLED INTEGER NOT NULL DEFAULT 1,
            IS_DEFAULT_RESPONDER INTEGER NOT NULL DEFAULT 0,
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL,
            UNIQUE(BOARD_ID, IDENTITY)
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {CLAIM_TABLE} (
            CLAIM_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            BOARD_ID INTEGER NOT NULL,
            EVENT_ID INTEGER NOT NULL,
            AGENT_IDENTITY TEXT NOT NULL,
            STATUS TEXT NOT NULL DEFAULT 'claimed',
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL,
            UNIQUE(BOARD_ID, EVENT_ID)
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {TRANSFER_TABLE} (
            TRANSFER_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            BATCH_ID TEXT NOT NULL,
            SOURCE_BOARD_KIND TEXT NOT NULL,
            SOURCE_BOARD_ID INTEGER,
            SOURCE_BOARD_NAME TEXT NOT NULL DEFAULT '',
            TARGET_BOARD_KIND TEXT NOT NULL,
            TARGET_BOARD_ID INTEGER,
            TARGET_BOARD_NAME TEXT NOT NULL DEFAULT '',
            MODE TEXT NOT NULL,
            SOURCE_ITEM_ID INTEGER,
            TARGET_ITEM_ID INTEGER,
            ITEM_TITLE TEXT NOT NULL DEFAULT '',
            WAITING_ON_BEFORE TEXT NOT NULL DEFAULT '',
            WAITING_ON_AFTER TEXT NOT NULL DEFAULT '',
            DETAIL TEXT NOT NULL DEFAULT '{{}}',
            ACTOR TEXT NOT NULL DEFAULT 'human',
            CREATED_AT TEXT NOT NULL
        )
        """,
        [],
    )

    for sql in (
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_BOARD_MODULE ON {BOARD_TABLE}(PLAN_ID, MODULE_ID)",
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_ITEM_BOARD_STATUS ON {ITEM_TABLE}(BOARD_ID, STATUS, SORT_ORDER)",
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_ITEM_BOARD_WAITING ON {ITEM_TABLE}(BOARD_ID, WAITING_ON)",
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_COMMENT_ITEM ON {COMMENT_TABLE}(ITEM_ID, COMMENT_ID)",
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_EVENT_BOARD ON {EVENT_TABLE}(BOARD_ID, EVENT_ID)",
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_EVENT_ITEM ON {EVENT_TABLE}(ITEM_ID, EVENT_ID)",
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_AGENT_BOARD ON {AGENT_TABLE}(BOARD_ID, ENABLED)",
        f"CREATE INDEX IF NOT EXISTS IDX_KANBAN_TRANSFER_BATCH ON {TRANSFER_TABLE}(BATCH_ID)",
    ):
        sqliteConnector.execute_cursor(DB_NAME, sql, [])

    _schema_ready = True


# ---------------------------------------------------------------------------
# Boards
# ---------------------------------------------------------------------------

def create_board(record: dict) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {BOARD_TABLE}(
            PLAN_ID, MODULE_ID, NAME, DESCRIPTION,
            SCOPE_TYPE, SCOPE_FEATURE, SCOPE_SUBTYPE, SCOPE_DISPLAY,
            INITIALIZED, INITIALIZED_AT, CREATED_AT, UPDATED_AT
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        RETURNING BOARD_ID
        """,
        (
            record["plan_id"],
            record["module_id"],
            record["name"],
            record.get("description", ""),
            record.get("scope_type", ""),
            record.get("scope_feature", ""),
            record.get("scope_subtype", ""),
            record.get("scope_display", ""),
            int(record.get("initialized", 0)),
            record.get("initialized_at"),
            record["created_at"],
            record["updated_at"],
        ),
    )
    if not rows:
        raise RuntimeError("看板创建后没有返回 BOARD_ID")
    return int(rows[0]["BOARD_ID"])


def get_board(board_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {BOARD_TABLE} WHERE BOARD_ID = ?",
        (board_id,),
    )
    return rows[0] if rows else None


def get_board_by_module(plan_id: int, module_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {BOARD_TABLE} WHERE PLAN_ID = ? AND MODULE_ID = ?",
        (plan_id, module_id),
    )
    return rows[0] if rows else None


def list_boards() -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {BOARD_TABLE} ORDER BY BOARD_ID ASC",
        [],
    )


def update_board(board_id: int, fields: dict, updated_at: str) -> None:
    ensure_schema()
    allowed = (
        "name", "description", "scope_type", "scope_feature", "scope_subtype",
        "scope_display", "initialized", "initialized_at",
    )
    assignments = []
    params = []
    for key in allowed:
        if key in fields:
            assignments.append(f"{key.upper()} = ?")
            params.append(fields[key])
    if not assignments:
        return
    assignments.append("UPDATED_AT = ?")
    params.append(updated_at)
    params.append(board_id)
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {BOARD_TABLE} SET {', '.join(assignments)} WHERE BOARD_ID = ?",
        tuple(params),
    )


# ---------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------

def next_sort_order(board_id: int, status: str) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT COALESCE(MAX(SORT_ORDER), 0) + 1 AS NEXT_ORDER
        FROM {ITEM_TABLE}
        WHERE BOARD_ID = ? AND STATUS = ? AND TRANSFERRED_OUT = 0
        """,
        (board_id, status),
    )
    return int(rows[0]["NEXT_ORDER"]) if rows else 1


def list_items(board_id: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT i.*,
               (SELECT COUNT(*) FROM {COMMENT_TABLE} c WHERE c.ITEM_ID = i.ITEM_ID) AS COMMENT_COUNT
        FROM {ITEM_TABLE} i
        WHERE i.BOARD_ID = ? AND i.TRANSFERRED_OUT = 0
        ORDER BY i.SORT_ORDER ASC, i.ITEM_ID ASC
        """,
        (board_id,),
    )


def list_items_by_ids(board_id: int, item_ids: list[int]) -> list[dict]:
    ensure_schema()
    if not item_ids:
        return []
    placeholders = ",".join("?" for _ in item_ids)
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT i.*,
               (SELECT COUNT(*) FROM {COMMENT_TABLE} c WHERE c.ITEM_ID = i.ITEM_ID) AS COMMENT_COUNT
        FROM {ITEM_TABLE} i
        WHERE i.BOARD_ID = ? AND i.TRANSFERRED_OUT = 0 AND i.ITEM_ID IN ({placeholders})
        """,
        tuple([board_id] + list(item_ids)),
    )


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


def count_items(board_id: int) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT COUNT(*) AS C FROM {ITEM_TABLE} WHERE BOARD_ID = ? AND TRANSFERRED_OUT = 0",
        (board_id,),
    )
    return int(rows[0]["C"]) if rows else 0


def create_item(record: dict) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {ITEM_TABLE}(
            BOARD_ID, TITLE, BODY, KIND, AUTHOR, STATUS, WAITING_ON, PRIORITY,
            TAGS, SORT_ORDER, ASSIGNED_AGENT, CREATED_AT, UPDATED_AT, COMPLETED_AT,
            SOURCE_BOARD_KIND, SOURCE_BOARD_ID, SOURCE_BOARD_NAME, SOURCE_ITEM_ID,
            IMPORTED_AT, TRANSFERRED_OUT, TRANSFERRED_AT, TRANSFERRED_TO_KIND, TRANSFERRED_TO_ID
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        RETURNING ITEM_ID
        """,
        (
            record["board_id"],
            record["title"],
            record.get("body", ""),
            record.get("kind", "request"),
            record.get("author", "human"),
            record.get("status", "inbox"),
            record.get("waiting_on", "none"),
            record.get("priority", "medium"),
            record.get("tags", ""),
            record.get("sort_order", 0),
            record.get("assigned_agent", ""),
            record["created_at"],
            record["updated_at"],
            record.get("completed_at"),
            record.get("source_board_kind", ""),
            record.get("source_board_id"),
            record.get("source_board_name", ""),
            record.get("source_item_id"),
            record.get("imported_at"),
            int(record.get("transferred_out", 0)),
            record.get("transferred_at"),
            record.get("transferred_to_kind", ""),
            record.get("transferred_to_id"),
        ),
    )
    if not rows:
        raise RuntimeError("看板条目创建后没有返回 ITEM_ID")
    return int(rows[0]["ITEM_ID"])


def update_item(item_id: int, updates: dict, updated_at: str) -> None:
    ensure_schema()
    allowed = ("title", "body", "kind", "priority", "tags", "assigned_agent")
    fields = [field for field in allowed if field in updates]
    if not fields:
        return
    sql = (
        f"UPDATE {ITEM_TABLE} SET "
        + ", ".join(f"{field.upper()} = ?" for field in fields)
        + ", UPDATED_AT = ? WHERE ITEM_ID = ?"
    )
    params = [updates[field] for field in fields]
    params.extend([updated_at, item_id])
    sqliteConnector.execute_cursor(DB_NAME, sql, tuple(params))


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


def set_assigned_agent(item_id: int, assigned_agent: str, updated_at: str) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {ITEM_TABLE} SET ASSIGNED_AGENT = ?, UPDATED_AT = ? WHERE ITEM_ID = ?",
        (assigned_agent, updated_at, item_id),
    )


def touch_item(item_id: int, updated_at: str) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {ITEM_TABLE} SET UPDATED_AT = ? WHERE ITEM_ID = ?",
        (updated_at, item_id),
    )


def hide_item_for_transfer(item_id: int, updated_at: str, to_kind: str, to_id) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        UPDATE {ITEM_TABLE}
        SET TRANSFERRED_OUT = 1, TRANSFERRED_AT = ?, TRANSFERRED_TO_KIND = ?,
            TRANSFERRED_TO_ID = ?, UPDATED_AT = ?
        WHERE ITEM_ID = ?
        """,
        (updated_at, to_kind, to_id, updated_at, item_id),
    )


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------

def list_comments(item_id: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT COMMENT_ID, ITEM_ID, AUTHOR, BODY, CREATED_AT, SOURCE_COMMENT_ID
        FROM {COMMENT_TABLE}
        WHERE ITEM_ID = ?
        ORDER BY COMMENT_ID ASC
        """,
        (item_id,),
    )


def add_comment(item_id: int, author: str, body: str, created_at: str,
                source_comment_id: int | None = None) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {COMMENT_TABLE}(ITEM_ID, AUTHOR, BODY, CREATED_AT, SOURCE_COMMENT_ID)
        VALUES (?, ?, ?, ?, ?)
        RETURNING COMMENT_ID
        """,
        (item_id, author, body, created_at, source_comment_id),
    )
    if not rows:
        raise RuntimeError("评论创建后没有返回 COMMENT_ID")
    return int(rows[0]["COMMENT_ID"])


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

def add_event(board_id: int, item_id: int, event_type: str, actor: str,
              detail: str, created_at: str) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {EVENT_TABLE}(BOARD_ID, ITEM_ID, EVENT_TYPE, ACTOR, DETAIL, CREATED_AT)
        VALUES (?, ?, ?, ?, ?, ?)
        RETURNING EVENT_ID
        """,
        (board_id, item_id, event_type, actor, detail, created_at),
    )
    if not rows:
        raise RuntimeError("看板事件创建后没有返回 EVENT_ID")
    return int(rows[0]["EVENT_ID"])


def get_event(board_id: int, event_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT EVENT_ID, BOARD_ID, ITEM_ID, EVENT_TYPE, ACTOR, DETAIL, CREATED_AT
        FROM {EVENT_TABLE}
        WHERE BOARD_ID = ? AND EVENT_ID = ?
        """,
        (board_id, event_id),
    )
    return rows[0] if rows else None


def list_events(board_id: int, after_event_id: int, limit: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT EVENT_ID, BOARD_ID, ITEM_ID, EVENT_TYPE, ACTOR, DETAIL, CREATED_AT
        FROM {EVENT_TABLE}
        WHERE BOARD_ID = ? AND EVENT_ID > ?
        ORDER BY EVENT_ID ASC
        LIMIT ?
        """,
        (board_id, after_event_id, limit),
    )


def list_events_for_item(board_id: int, item_id: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        SELECT EVENT_ID, BOARD_ID, ITEM_ID, EVENT_TYPE, ACTOR, DETAIL, CREATED_AT
        FROM {EVENT_TABLE}
        WHERE BOARD_ID = ? AND ITEM_ID = ?
        ORDER BY EVENT_ID ASC
        """,
        (board_id, item_id),
    )


def latest_event_id(board_id: int) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT COALESCE(MAX(EVENT_ID), 0) AS MAX_EVENT_ID FROM {EVENT_TABLE} WHERE BOARD_ID = ?",
        (board_id,),
    )
    return int(rows[0]["MAX_EVENT_ID"]) if rows else 0


# ---------------------------------------------------------------------------
# AI providers
# ---------------------------------------------------------------------------

def list_providers(board_id: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {PROVIDER_TABLE} WHERE BOARD_ID = ? ORDER BY PROVIDER_ID ASC",
        (board_id,),
    )


def get_provider(board_id: int, provider_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {PROVIDER_TABLE} WHERE BOARD_ID = ? AND PROVIDER_ID = ?",
        (board_id, provider_id),
    )
    return rows[0] if rows else None


def get_provider_by_name(board_id: int, name: str) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {PROVIDER_TABLE} WHERE BOARD_ID = ? AND NAME = ?",
        (board_id, name),
    )
    return rows[0] if rows else None


def create_provider(board_id: int, name: str, display_name: str, versions: str,
                    created_at: str, updated_at: str) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {PROVIDER_TABLE}(BOARD_ID, NAME, DISPLAY_NAME, VERSIONS, CREATED_AT, UPDATED_AT)
        VALUES (?, ?, ?, ?, ?, ?)
        RETURNING PROVIDER_ID
        """,
        (board_id, name, display_name, versions, created_at, updated_at),
    )
    if not rows:
        raise RuntimeError("AI 供应商创建后没有返回 PROVIDER_ID")
    return int(rows[0]["PROVIDER_ID"])


def update_provider(provider_id: int, display_name: str, versions: str, updated_at: str) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {PROVIDER_TABLE} SET DISPLAY_NAME = ?, VERSIONS = ?, UPDATED_AT = ? WHERE PROVIDER_ID = ?",
        (display_name, versions, updated_at, provider_id),
    )


def delete_provider(provider_id: int) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"DELETE FROM {PROVIDER_TABLE} WHERE PROVIDER_ID = ?",
        (provider_id,),
    )


# ---------------------------------------------------------------------------
# AI agents
# ---------------------------------------------------------------------------

def list_agents(board_id: int) -> list[dict]:
    ensure_schema()
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {AGENT_TABLE} WHERE BOARD_ID = ? ORDER BY AGENT_ID ASC",
        (board_id,),
    )


def get_agent(board_id: int, agent_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {AGENT_TABLE} WHERE BOARD_ID = ? AND AGENT_ID = ?",
        (board_id, agent_id),
    )
    return rows[0] if rows else None


def get_agent_by_identity(board_id: int, identity: str) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {AGENT_TABLE} WHERE BOARD_ID = ? AND IDENTITY = ?",
        (board_id, identity),
    )
    return rows[0] if rows else None


def create_agent(board_id: int, record: dict) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {AGENT_TABLE}(
            BOARD_ID, NAME, IDENTITY, PROVIDER, VERSION, INSTANCE_TYPE,
            PROMPT, TRIGGER_MODE, PERMISSIONS, CREDENTIAL_REF, ENABLED,
            IS_DEFAULT_RESPONDER, CREATED_AT, UPDATED_AT
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        RETURNING AGENT_ID
        """,
        (
            board_id,
            record["name"],
            record["identity"],
            record["provider"],
            record["version"],
            record["instance_type"],
            record.get("prompt", ""),
            record.get("trigger_mode", "all_events"),
            record.get("permissions", "{}"),
            record.get("credential_ref", ""),
            int(record.get("enabled", 1)),
            int(record.get("is_default_responder", 0)),
            record["created_at"],
            record["updated_at"],
        ),
    )
    if not rows:
        raise RuntimeError("AI 实例创建后没有返回 AGENT_ID")
    return int(rows[0]["AGENT_ID"])


def update_agent(agent_id: int, fields: dict, updated_at: str) -> None:
    ensure_schema()
    allowed = (
        "name", "identity", "provider", "version", "instance_type", "prompt",
        "trigger_mode", "permissions", "credential_ref", "enabled",
        "is_default_responder",
    )
    assignments = []
    params = []
    for key in allowed:
        if key in fields:
            assignments.append(f"{key.upper()} = ?")
            params.append(fields[key])
    if not assignments:
        return
    assignments.append("UPDATED_AT = ?")
    params.append(updated_at)
    params.append(agent_id)
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {AGENT_TABLE} SET {', '.join(assignments)} WHERE AGENT_ID = ?",
        tuple(params),
    )


def delete_agent(agent_id: int) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"DELETE FROM {AGENT_TABLE} WHERE AGENT_ID = ?",
        (agent_id,),
    )


def clear_default_responder(board_id: int, except_agent_id: int | None = None) -> None:
    ensure_schema()
    sql = f"UPDATE {AGENT_TABLE} SET IS_DEFAULT_RESPONDER = 0 WHERE BOARD_ID = ?"
    params: list = [board_id]
    if except_agent_id is not None:
        sql += " AND AGENT_ID <> ?"
        params.append(except_agent_id)
    sqliteConnector.execute_cursor(DB_NAME, sql, tuple(params))


# ---------------------------------------------------------------------------
# AI event claims (single responder per event)
# ---------------------------------------------------------------------------

def get_claim(board_id: int, event_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {CLAIM_TABLE} WHERE BOARD_ID = ? AND EVENT_ID = ?",
        (board_id, event_id),
    )
    return rows[0] if rows else None


def create_claim(board_id: int, event_id: int, agent_identity: str,
                 created_at: str) -> dict:
    """Insert a claim; returns {'inserted': bool, 'row': existing_or_new}."""
    ensure_schema()
    try:
        rows = sqliteConnector.execute_cursor(
            DB_NAME,
            f"""
            INSERT INTO {CLAIM_TABLE}(
                BOARD_ID, EVENT_ID, AGENT_IDENTITY, STATUS, CREATED_AT, UPDATED_AT
            ) VALUES (?, ?, ?, 'claimed', ?, ?)
            RETURNING CLAIM_ID
            """,
            (board_id, event_id, agent_identity, created_at, created_at),
        )
        claim_id = int(rows[0]["CLAIM_ID"])
        return {
            "inserted": True,
            "row": get_claim_by_id(claim_id),
        }
    except sqlite3.IntegrityError:
        return {
            "inserted": False,
            "row": get_claim(board_id, event_id),
        }


def get_claim_by_id(claim_id: int) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {CLAIM_TABLE} WHERE CLAIM_ID = ?",
        (claim_id,),
    )
    return rows[0] if rows else None


def update_claim_status(claim_id: int, status: str, updated_at: str) -> None:
    ensure_schema()
    sqliteConnector.execute_cursor(
        DB_NAME,
        f"UPDATE {CLAIM_TABLE} SET STATUS = ?, UPDATED_AT = ? WHERE CLAIM_ID = ?",
        (status, updated_at, claim_id),
    )


# ---------------------------------------------------------------------------
# Transfer audit
# ---------------------------------------------------------------------------

def add_transfer(record: dict) -> int:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        DB_NAME,
        f"""
        INSERT INTO {TRANSFER_TABLE}(
            BATCH_ID, SOURCE_BOARD_KIND, SOURCE_BOARD_ID, SOURCE_BOARD_NAME,
            TARGET_BOARD_KIND, TARGET_BOARD_ID, TARGET_BOARD_NAME, MODE,
            SOURCE_ITEM_ID, TARGET_ITEM_ID, ITEM_TITLE, WAITING_ON_BEFORE,
            WAITING_ON_AFTER, DETAIL, ACTOR, CREATED_AT
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        RETURNING TRANSFER_ID
        """,
        (
            record["batch_id"],
            record["source_board_kind"],
            record.get("source_board_id"),
            record.get("source_board_name", ""),
            record["target_board_kind"],
            record.get("target_board_id"),
            record.get("target_board_name", ""),
            record["mode"],
            record.get("source_item_id"),
            record.get("target_item_id"),
            record.get("item_title", ""),
            record.get("waiting_on_before", ""),
            record.get("waiting_on_after", ""),
            record.get("detail", "{}"),
            record.get("actor", "human"),
            record["created_at"],
        ),
    )
    if not rows:
        raise RuntimeError("迁移记录创建后没有返回 TRANSFER_ID")
    return int(rows[0]["TRANSFER_ID"])


def list_transfers(board_kind: str | None, board_id, limit: int = 100) -> list[dict]:
    ensure_schema()
    if board_kind:
        board_id_int = int(board_id or 0)
        sql = f"""
            SELECT * FROM {TRANSFER_TABLE}
            WHERE (SOURCE_BOARD_KIND = ? AND IFNULL(SOURCE_BOARD_ID, 0) = ?)
               OR (TARGET_BOARD_KIND = ? AND IFNULL(TARGET_BOARD_ID, 0) = ?)
            ORDER BY TRANSFER_ID DESC
            LIMIT ?
        """
        return sqliteConnector.execute_cursor(
            DB_NAME, sql, (board_kind, board_id_int, board_kind, board_id_int, limit)
        )
    return sqliteConnector.execute_cursor(
        DB_NAME,
        f"SELECT * FROM {TRANSFER_TABLE} ORDER BY TRANSFER_ID DESC LIMIT ?",
        (limit,),
    )
