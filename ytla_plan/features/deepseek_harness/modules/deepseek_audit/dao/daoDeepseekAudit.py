# coding=utf-8
"""DAO for the single global DeepSeek Audit SQLite database."""

import json
import os
import sqlite3

from core.classic.frame.database.func import sqliteConnector
from core.classic.frame._type.func import utilConfigs

from ..const import constDeepseekAudit as const

RUN_COLUMNS = (
    "RUN_ID",
    "UNIQUE_KEY",
    "SOURCE",
    "TRIGGER_SOURCE",
    "TRIGGER_REASON",
    "TRIGGER_EVENTS_JSON",
    "ITEM_ID",
    "ITEM_TITLE",
    "BOARD_ACTION",
    "USER_NAME",
    "USER_KIND",
    "ACCOUNT_ID",
    "SESSION_ID",
    "SESSION_LINK_METHOD",
    "PERMISSION_MODE",
    "PROVIDER",
    "MODEL",
    "REGION",
    "CURRENCY",
    "EXCHANGE_RATE",
    "STATUS",
    "ERROR_MESSAGE",
    "PROMPT_TEXT",
    "FINAL_ANSWER",
    "REASONING_TEXT",
    "DURATION_MS",
    "STARTED_AT",
    "ENDED_AT",
    "CREATED_AT",
    "UPDATED_AT",
    "API_CALL_COUNT",
    "INPUT_TOKENS",
    "CACHE_READ_TOKENS",
    "OUTPUT_TOKENS",
    "CACHE_WRITE_TOKENS",
    "TOTAL_TOKENS",
    "COST_ORIGINAL",
    "COST_CNY",
    "COST_ESTIMATED",
    "PRICE_SNAPSHOT_JSON",
    "COST_DETAIL_JSON",
    "METADATA_JSON",
    "SOURCE_REF",
    "WATCHER_RUN_ID",
    "WATCHER_FINGERPRINT",
    "SOURCE_FILE",
    "SOURCE_MTIME_NS",
    "SOURCE_SIZE",
)

STEP_COLUMNS = (
    "RUN_ID",
    "STEP_INDEX",
    "TURN",
    "STEP_NUMBER",
    "EVENT_SEQ",
    "STEP_TYPE",
    "TIMESTAMP",
    "PROVIDER",
    "MODEL",
    "REGION",
    "INPUT_TOKENS",
    "CACHE_READ_TOKENS",
    "OUTPUT_TOKENS",
    "CACHE_WRITE_TOKENS",
    "TOTAL_TOKENS",
    "COST_ORIGINAL",
    "COST_CNY",
    "REASONING_TEXT",
    "TEXT_CONTENT",
    "TOOL_CALLS_JSON",
    "FULL_MESSAGE_JSON",
    "USAGE_JSON",
)

TRACE_COLUMNS = (
    "RUN_ID",
    "SEQ",
    "EVENT_TIME",
    "EVENT_TYPE",
    "PHASE",
    "PAYLOAD_JSON",
    "TEXT_TEXT",
    "TOOL_NAME",
    "TOOL_CALL_ID",
)

LIST_COLUMNS = (
    "RUN_ID", "UNIQUE_KEY", "SOURCE", "TRIGGER_SOURCE", "TRIGGER_REASON",
    "ITEM_ID", "ITEM_TITLE", "BOARD_ACTION", "USER_NAME", "USER_KIND",
    "SESSION_ID", "SESSION_LINK_METHOD", "PERMISSION_MODE", "PROVIDER",
    "MODEL", "REGION", "CURRENCY", "EXCHANGE_RATE", "STATUS", "ERROR_MESSAGE",
    "DURATION_MS", "STARTED_AT", "ENDED_AT", "CREATED_AT", "UPDATED_AT",
    "API_CALL_COUNT", "INPUT_TOKENS", "CACHE_READ_TOKENS", "OUTPUT_TOKENS",
    "CACHE_WRITE_TOKENS", "TOTAL_TOKENS", "COST_ORIGINAL", "COST_CNY",
    "COST_ESTIMATED", "SOURCE_REF", "WATCHER_RUN_ID", "WATCHER_FINGERPRINT",
)

_schema_ready_paths: set[str] = set()


def reset_schema_cache() -> None:
    _schema_ready_paths.clear()


def database_path() -> str:
    return sqliteConnector.database_root(const.DB_NAME)


def ensure_schema() -> None:
    path = database_path()
    if path in _schema_ready_paths:
        return
    if utilConfigs.is_readonly_mode():
        return

    sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {const.RUN_TABLE} (
            RUN_ID TEXT PRIMARY KEY,
            UNIQUE_KEY TEXT NOT NULL UNIQUE,
            SOURCE TEXT NOT NULL,
            TRIGGER_SOURCE TEXT NOT NULL,
            TRIGGER_REASON TEXT NOT NULL DEFAULT '',
            TRIGGER_EVENTS_JSON TEXT NOT NULL DEFAULT '[]',
            ITEM_ID INTEGER,
            ITEM_TITLE TEXT NOT NULL DEFAULT '',
            BOARD_ACTION TEXT NOT NULL DEFAULT '',
            USER_NAME TEXT NOT NULL DEFAULT '',
            USER_KIND TEXT NOT NULL DEFAULT '',
            ACCOUNT_ID TEXT,
            SESSION_ID TEXT,
            SESSION_LINK_METHOD TEXT NOT NULL DEFAULT '',
            PERMISSION_MODE TEXT NOT NULL DEFAULT '',
            PROVIDER TEXT NOT NULL DEFAULT '',
            MODEL TEXT NOT NULL DEFAULT '',
            REGION TEXT NOT NULL DEFAULT '',
            CURRENCY TEXT NOT NULL DEFAULT '',
            EXCHANGE_RATE REAL NOT NULL DEFAULT 1,
            STATUS TEXT NOT NULL DEFAULT 'completed',
            ERROR_MESSAGE TEXT NOT NULL DEFAULT '',
            PROMPT_TEXT TEXT NOT NULL DEFAULT '',
            FINAL_ANSWER TEXT NOT NULL DEFAULT '',
            REASONING_TEXT TEXT NOT NULL DEFAULT '',
            DURATION_MS INTEGER NOT NULL DEFAULT 0,
            STARTED_AT TEXT NOT NULL,
            ENDED_AT TEXT,
            CREATED_AT TEXT NOT NULL,
            UPDATED_AT TEXT NOT NULL,
            API_CALL_COUNT INTEGER NOT NULL DEFAULT 0,
            INPUT_TOKENS INTEGER NOT NULL DEFAULT 0,
            CACHE_READ_TOKENS INTEGER NOT NULL DEFAULT 0,
            OUTPUT_TOKENS INTEGER NOT NULL DEFAULT 0,
            CACHE_WRITE_TOKENS INTEGER NOT NULL DEFAULT 0,
            TOTAL_TOKENS INTEGER NOT NULL DEFAULT 0,
            COST_ORIGINAL REAL NOT NULL DEFAULT 0,
            COST_CNY REAL NOT NULL DEFAULT 0,
            COST_ESTIMATED INTEGER NOT NULL DEFAULT 1,
            PRICE_SNAPSHOT_JSON TEXT NOT NULL DEFAULT '{{}}',
            COST_DETAIL_JSON TEXT NOT NULL DEFAULT '{{}}',
            METADATA_JSON TEXT NOT NULL DEFAULT '{{}}',
            SOURCE_REF TEXT NOT NULL DEFAULT '',
            WATCHER_RUN_ID TEXT NOT NULL DEFAULT '',
            WATCHER_FINGERPRINT TEXT NOT NULL DEFAULT '',
            SOURCE_FILE TEXT NOT NULL DEFAULT '',
            SOURCE_MTIME_NS INTEGER NOT NULL DEFAULT 0,
            SOURCE_SIZE INTEGER NOT NULL DEFAULT 0
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {const.STEP_TABLE} (
            STEP_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            RUN_ID TEXT NOT NULL,
            STEP_INDEX INTEGER NOT NULL,
            TURN INTEGER,
            STEP_NUMBER INTEGER,
            EVENT_SEQ INTEGER,
            STEP_TYPE TEXT NOT NULL DEFAULT 'assistant_message',
            TIMESTAMP TEXT,
            PROVIDER TEXT NOT NULL DEFAULT '',
            MODEL TEXT NOT NULL DEFAULT '',
            REGION TEXT NOT NULL DEFAULT '',
            INPUT_TOKENS INTEGER NOT NULL DEFAULT 0,
            CACHE_READ_TOKENS INTEGER NOT NULL DEFAULT 0,
            OUTPUT_TOKENS INTEGER NOT NULL DEFAULT 0,
            CACHE_WRITE_TOKENS INTEGER NOT NULL DEFAULT 0,
            TOTAL_TOKENS INTEGER NOT NULL DEFAULT 0,
            COST_ORIGINAL REAL NOT NULL DEFAULT 0,
            COST_CNY REAL NOT NULL DEFAULT 0,
            REASONING_TEXT TEXT NOT NULL DEFAULT '',
            TEXT_CONTENT TEXT NOT NULL DEFAULT '',
            TOOL_CALLS_JSON TEXT NOT NULL DEFAULT '[]',
            FULL_MESSAGE_JSON TEXT NOT NULL DEFAULT '{{}}',
            USAGE_JSON TEXT NOT NULL DEFAULT '{{}}'
        )
        """,
        [],
    )
    sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"""
        CREATE TABLE IF NOT EXISTS {const.TRACE_TABLE} (
            TRACE_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            RUN_ID TEXT NOT NULL,
            SEQ INTEGER,
            EVENT_TIME TEXT,
            EVENT_TYPE TEXT NOT NULL,
            PHASE TEXT NOT NULL DEFAULT '',
            PAYLOAD_JSON TEXT NOT NULL DEFAULT '{{}}',
            TEXT_TEXT TEXT NOT NULL DEFAULT '',
            TOOL_NAME TEXT NOT NULL DEFAULT '',
            TOOL_CALL_ID TEXT NOT NULL DEFAULT ''
        )
        """,
        [],
    )
    for name, table, columns in (
        ("IDX_AUDIT_RUN_STARTED", const.RUN_TABLE, "STARTED_AT"),
        ("IDX_AUDIT_RUN_SOURCE", const.RUN_TABLE, "SOURCE, TRIGGER_SOURCE"),
        ("IDX_AUDIT_RUN_ITEM", const.RUN_TABLE, "ITEM_ID"),
        ("IDX_AUDIT_RUN_USER", const.RUN_TABLE, "USER_NAME"),
        ("IDX_AUDIT_RUN_MODEL", const.RUN_TABLE, "MODEL"),
        ("IDX_AUDIT_RUN_SESSION", const.RUN_TABLE, "SESSION_ID"),
        ("IDX_AUDIT_STEP_RUN", const.STEP_TABLE, "RUN_ID, STEP_INDEX"),
        ("IDX_AUDIT_TRACE_RUN", const.TRACE_TABLE, "RUN_ID, SEQ, TRACE_ID"),
    ):
        sqliteConnector.execute_cursor(
            const.DB_NAME,
            f"CREATE INDEX IF NOT EXISTS {name} ON {table}({columns})",
            [],
        )
    _schema_ready_paths.add(path)


def _row_values(record: dict, columns: tuple[str, ...]) -> tuple:
    return tuple(record.get(column.lower()) for column in columns)


def upsert_run_bundle(
    run: dict,
    steps: list[dict] | None = None,
    trace: list[dict] | None = None,
) -> str:
    ensure_schema()
    path = database_path()
    directory = os.path.dirname(path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)
    run_id = str(run["run_id"])
    placeholders = ", ".join("?" for _ in RUN_COLUMNS)
    column_sql = ", ".join(RUN_COLUMNS)
    with sqlite3.connect(path) as conn:
        conn.execute(f"DELETE FROM {const.STEP_TABLE} WHERE RUN_ID = ?", (run_id,))
        conn.execute(f"DELETE FROM {const.TRACE_TABLE} WHERE RUN_ID = ?", (run_id,))
        conn.execute(f"DELETE FROM {const.RUN_TABLE} WHERE RUN_ID = ?", (run_id,))
        conn.execute(
            f"INSERT INTO {const.RUN_TABLE}({column_sql}) VALUES ({placeholders})",
            _row_values(run, RUN_COLUMNS),
        )
        if steps:
            step_placeholders = ", ".join("?" for _ in STEP_COLUMNS)
            step_sql = ", ".join(STEP_COLUMNS)
            conn.executemany(
                f"INSERT INTO {const.STEP_TABLE}({step_sql}) VALUES ({step_placeholders})",
                [_row_values(step, STEP_COLUMNS) for step in steps],
            )
        if trace:
            trace_placeholders = ", ".join("?" for _ in TRACE_COLUMNS)
            trace_sql = ", ".join(TRACE_COLUMNS)
            conn.executemany(
                f"INSERT INTO {const.TRACE_TABLE}({trace_sql}) VALUES ({trace_placeholders})",
                [_row_values(item, TRACE_COLUMNS) for item in trace],
            )
    return run_id


def delete_run(run_id: str) -> None:
    ensure_schema()
    for table in (const.STEP_TABLE, const.TRACE_TABLE, const.RUN_TABLE):
        sqliteConnector.execute_cursor(
            const.DB_NAME,
            f"DELETE FROM {table} WHERE RUN_ID = ?",
            (run_id,),
        )


def get_run_by_session_id(session_id: str) -> dict | None:
    ensure_schema()
    if not session_id:
        return None
    rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"SELECT * FROM {const.RUN_TABLE} WHERE SESSION_ID = ? LIMIT 1",
        (session_id,),
    )
    return rows[0] if rows else None


def get_run_by_unique_key(unique_key: str) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"SELECT * FROM {const.RUN_TABLE} WHERE UNIQUE_KEY = ? LIMIT 1",
        (unique_key,),
    )
    return rows[0] if rows else None


def get_session_source_state(session_id: str) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"""
        SELECT RUN_ID, SOURCE, SESSION_LINK_METHOD, SOURCE_FILE,
               SOURCE_MTIME_NS, SOURCE_SIZE
        FROM {const.RUN_TABLE}
        WHERE SESSION_ID = ? LIMIT 1
        """,
        (session_id,),
    )
    return rows[0] if rows else None


def _normalize_run_row(row: dict, *, truncate: bool = False) -> dict:
    item = {}
    for key, value in row.items():
        item[key.lower()] = value
    for json_key in ("trigger_events_json", "price_snapshot_json", "cost_detail_json", "metadata_json"):
        raw = item.get(json_key)
        try:
            item[json_key] = json.loads(raw) if isinstance(raw, str) and raw else {}
        except ValueError:
            item[json_key] = {}
    if 'trigger_events_json' in item and not isinstance(item['trigger_events_json'], list):
        if isinstance(item.get('trigger_events'), list):
            item['trigger_events_json'] = item['trigger_events']
        else:
            item['trigger_events_json'] = []
    item['trigger_events'] = item.pop('trigger_events_json', [])
    item['price_snapshot'] = item.pop('price_snapshot_json', {})
    item['cost_detail'] = item.pop('cost_detail_json', {})
    item['metadata'] = item.pop('metadata_json', {})
    item['cost_estimated'] = bool(item.get('cost_estimated', 1))
    item['is_estimated'] = item['cost_estimated']
    if truncate:
        item.pop('prompt_text', None)
        item.pop('final_answer', None)
        item.pop('reasoning_text', None)
    return item


def list_runs(filters: dict | None = None) -> dict:
    ensure_schema()
    filters = filters or {}
    where = []
    params: list = []
    if filters.get('source'):
        where.append("SOURCE = ?")
        params.append(filters['source'])
    if filters.get('trigger_source'):
        where.append("TRIGGER_SOURCE = ?")
        params.append(filters['trigger_source'])
    if filters.get('status'):
        where.append("STATUS = ?")
        params.append(filters['status'])
    if filters.get('model'):
        where.append("MODEL = ?")
        params.append(filters['model'])
    if filters.get('user'):
        where.append("USER_NAME = ?")
        params.append(filters['user'])
    if filters.get('item_id') is not None:
        where.append("ITEM_ID = ?")
        params.append(filters['item_id'])
    if filters.get('session_id'):
        where.append("SESSION_ID = ?")
        params.append(filters['session_id'])
    if filters.get('started_after'):
        where.append("STARTED_AT >= ?")
        params.append(filters['started_after'])
    if filters.get('started_before'):
        where.append("STARTED_AT <= ?")
        params.append(filters['started_before'])
    if filters.get('q'):
        like = f"%{filters['q']}%"
        where.append(
            "(ITEM_TITLE LIKE ? OR TRIGGER_REASON LIKE ? OR FINAL_ANSWER LIKE ? "
            "OR PROMPT_TEXT LIKE ? OR SESSION_ID LIKE ? OR ERROR_MESSAGE LIKE ?)"
        )
        params.extend([like] * 6)
    clause = f" WHERE {' AND '.join(where)}" if where else ''
    total_rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"SELECT COUNT(*) AS TOTAL FROM {const.RUN_TABLE}{clause}",
        params,
    )
    total = int(total_rows[0]['TOTAL']) if total_rows else 0
    limit = int(filters.get('limit') or const.DEFAULT_LIST_LIMIT)
    limit = max(1, min(limit, const.MAX_LIST_LIMIT))
    offset = max(0, int(filters.get('offset') or 0))
    columns = ", ".join(LIST_COLUMNS)
    rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"""
        SELECT {columns},
               substr(PROMPT_TEXT, 1, 500) AS PROMPT_PREVIEW,
               substr(FINAL_ANSWER, 1, 500) AS FINAL_ANSWER_PREVIEW,
               length(PROMPT_TEXT) AS PROMPT_CHARS,
               length(FINAL_ANSWER) AS FINAL_ANSWER_CHARS
        FROM {const.RUN_TABLE}{clause}
        ORDER BY STARTED_AT DESC, CREATED_AT DESC
        LIMIT ? OFFSET ?
        """,
        params + [limit, offset],
    )
    return {
        'items': [_normalize_run_row(row) for row in rows],
        'total': total,
        'limit': limit,
        'offset': offset,
    }


def get_run_bundle(run_id: str) -> dict | None:
    ensure_schema()
    rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"SELECT * FROM {const.RUN_TABLE} WHERE RUN_ID = ?",
        (run_id,),
    )
    if not rows:
        return None
    run = _normalize_run_row(rows[0])
    steps = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"SELECT * FROM {const.STEP_TABLE} WHERE RUN_ID = ? ORDER BY STEP_INDEX ASC, STEP_ID ASC",
        (run_id,),
    )
    trace = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"SELECT * FROM {const.TRACE_TABLE} WHERE RUN_ID = ? ORDER BY COALESCE(SEQ, 0) ASC, TRACE_ID ASC",
        (run_id,),
    )
    normalized_steps = []
    for row in steps:
        item = {key.lower(): value for key, value in row.items()}
        for json_key, default in (
            ('tool_calls_json', []),
            ('full_message_json', {}),
            ('usage_json', {}),
        ):
            raw = item.get(json_key)
            try:
                item[json_key] = json.loads(raw) if isinstance(raw, str) and raw else default
            except ValueError:
                item[json_key] = default
        item['tool_calls'] = item.pop('tool_calls_json', [])
        item['full_message'] = item.pop('full_message_json', {})
        item['usage'] = item.pop('usage_json', {})
        normalized_steps.append(item)
    normalized_trace = []
    for row in trace:
        item = {key.lower(): value for key, value in row.items()}
        raw = item.get('payload_json')
        try:
            item['payload'] = json.loads(raw) if isinstance(raw, str) and raw else {}
        except ValueError:
            item['payload'] = {'raw': raw}
        item.pop('payload_json', None)
        normalized_trace.append(item)
    return {
        'run': run,
        'steps': normalized_steps,
        'trace': normalized_trace,
    }


def _aggregate_group(table: str, group_column: str) -> list[dict]:
    rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"""
        SELECT {group_column} AS GROUP_KEY,
               COUNT(*) AS RUN_COUNT,
               COALESCE(SUM(API_CALL_COUNT), 0) AS API_CALL_COUNT,
               COALESCE(SUM(INPUT_TOKENS), 0) AS INPUT_TOKENS,
               COALESCE(SUM(CACHE_READ_TOKENS), 0) AS CACHE_READ_TOKENS,
               COALESCE(SUM(OUTPUT_TOKENS), 0) AS OUTPUT_TOKENS,
               COALESCE(SUM(CACHE_WRITE_TOKENS), 0) AS CACHE_WRITE_TOKENS,
               COALESCE(SUM(TOTAL_TOKENS), 0) AS TOTAL_TOKENS,
               COALESCE(SUM(COST_CNY), 0) AS COST_CNY
        FROM {table}
        GROUP BY {group_column}
        ORDER BY RUN_COUNT DESC, GROUP_KEY ASC
        """,
        [],
    )
    return [
        {
            'key': row.get('GROUP_KEY'),
            'run_count': int(row.get('RUN_COUNT') or 0),
            'api_call_count': int(row.get('API_CALL_COUNT') or 0),
            'input_tokens': int(row.get('INPUT_TOKENS') or 0),
            'cache_read_tokens': int(row.get('CACHE_READ_TOKENS') or 0),
            'output_tokens': int(row.get('OUTPUT_TOKENS') or 0),
            'cache_write_tokens': int(row.get('CACHE_WRITE_TOKENS') or 0),
            'total_tokens': int(row.get('TOTAL_TOKENS') or 0),
            'cost_cny': round(float(row.get('COST_CNY') or 0), 8),
        }
        for row in rows
    ]


def get_overview() -> dict:
    ensure_schema()
    totals_rows = sqliteConnector.execute_cursor(
        const.DB_NAME,
        f"""
        SELECT COUNT(*) AS RUN_COUNT,
               COALESCE(SUM(API_CALL_COUNT), 0) AS API_CALL_COUNT,
               COALESCE(SUM(INPUT_TOKENS), 0) AS INPUT_TOKENS,
               COALESCE(SUM(CACHE_READ_TOKENS), 0) AS CACHE_READ_TOKENS,
               COALESCE(SUM(OUTPUT_TOKENS), 0) AS OUTPUT_TOKENS,
               COALESCE(SUM(CACHE_WRITE_TOKENS), 0) AS CACHE_WRITE_TOKENS,
               COALESCE(SUM(TOTAL_TOKENS), 0) AS TOTAL_TOKENS,
               COALESCE(SUM(COST_CNY), 0) AS COST_CNY,
               MAX(STARTED_AT) AS LAST_RUN_AT
        FROM {const.RUN_TABLE}
        """,
        [],
    )
    totals = totals_rows[0] if totals_rows else {}
    overview = {
        'run_count': int(totals.get('RUN_COUNT') or 0),
        'api_call_count': int(totals.get('API_CALL_COUNT') or 0),
        'input_tokens': int(totals.get('INPUT_TOKENS') or 0),
        'cache_read_tokens': int(totals.get('CACHE_READ_TOKENS') or 0),
        'output_tokens': int(totals.get('OUTPUT_TOKENS') or 0),
        'cache_write_tokens': int(totals.get('CACHE_WRITE_TOKENS') or 0),
        'total_tokens': int(totals.get('TOTAL_TOKENS') or 0),
        'cost_cny': round(float(totals.get('COST_CNY') or 0), 8),
        'last_run_at': totals.get('LAST_RUN_AT'),
        'by_source': _aggregate_group(const.RUN_TABLE, 'SOURCE'),
        'by_trigger_source': _aggregate_group(const.RUN_TABLE, 'TRIGGER_SOURCE'),
        'by_model': _aggregate_group(const.RUN_TABLE, 'MODEL'),
        'by_user': _aggregate_group(const.RUN_TABLE, 'USER_NAME'),
        'by_status': _aggregate_group(const.RUN_TABLE, 'STATUS'),
        'filters': {
            'sources': [r['SOURCE'] for r in sqliteConnector.execute_cursor(
                const.DB_NAME,
                f"SELECT DISTINCT SOURCE FROM {const.RUN_TABLE} ORDER BY SOURCE",
                [],
            )],
            'models': [r['MODEL'] for r in sqliteConnector.execute_cursor(
                const.DB_NAME,
                f"SELECT DISTINCT MODEL FROM {const.RUN_TABLE} WHERE MODEL <> '' ORDER BY MODEL",
                [],
            )],
            'users': [r['USER_NAME'] for r in sqliteConnector.execute_cursor(
                const.DB_NAME,
                f"SELECT DISTINCT USER_NAME FROM {const.RUN_TABLE} WHERE USER_NAME <> '' ORDER BY USER_NAME",
                [],
            )],
            'statuses': [r['STATUS'] for r in sqliteConnector.execute_cursor(
                const.DB_NAME,
                f"SELECT DISTINCT STATUS FROM {const.RUN_TABLE} ORDER BY STATUS",
                [],
            )],
            'trigger_sources': [r['TRIGGER_SOURCE'] for r in sqliteConnector.execute_cursor(
                const.DB_NAME,
                f"SELECT DISTINCT TRIGGER_SOURCE FROM {const.RUN_TABLE} ORDER BY TRIGGER_SOURCE",
                [],
            )],
        },
    }
    return overview
