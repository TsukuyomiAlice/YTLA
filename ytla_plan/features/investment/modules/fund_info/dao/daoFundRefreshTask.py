# coding=utf-8

import json
import os
import sqlite3

from core.classic.frame.database.func import sqliteConnector

"""
批量更新基金净值任务的状态表（存放在 fund.db 中，轻量单表）。
"""
db_name = 'fund'
table_name = "FUND_REFRESH_TASK"

_ALLOWED_UPDATE_FIELDS = {
    'status', 'total', 'processed', 'failed_count', 'current_code',
    'failures', 'message', 'finished_at', 'ack'
}


def _db_path():
    return sqliteConnector.database_root(db_name)


def _connect_if_exists():
    """仅在 fund.db 已存在时打开连接，不创建空库。"""
    path = _db_path()
    if not os.path.isfile(path):
        return None
    return sqlite3.connect(path, timeout=10)


def _connect_writable():
    path = _db_path()
    db_dir = os.path.dirname(path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
    return sqlite3.connect(path, timeout=10)


def ensure_schema():
    conn = _connect_writable()
    try:
        with conn:
            conn.execute(
                f"CREATE TABLE IF NOT EXISTS {table_name} ("
                f" TASK_ID INTEGER PRIMARY KEY AUTOINCREMENT,"
                f" PLAN_ID INTEGER NOT NULL DEFAULT 0,"
                f" STATUS TEXT NOT NULL DEFAULT '',"
                f" TOTAL INTEGER NOT NULL DEFAULT 0,"
                f" PROCESSED INTEGER NOT NULL DEFAULT 0,"
                f" FAILED_COUNT INTEGER NOT NULL DEFAULT 0,"
                f" CURRENT_CODE TEXT NOT NULL DEFAULT '',"
                f" FAILURES TEXT NOT NULL DEFAULT '[]',"
                f" MESSAGE TEXT NOT NULL DEFAULT '',"
                f" STARTED_AT TEXT NOT NULL DEFAULT '',"
                f" FINISHED_AT TEXT NOT NULL DEFAULT '',"
                f" ACK INTEGER NOT NULL DEFAULT 0"
                f");"
            )
    finally:
        conn.close()


def _fetch_one(conn, sql, params):
    cursor = conn.execute(sql, params)
    columns = [col[0] for col in cursor.description]
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(zip(columns, row))


def create_task(plan_id, total, started_at):
    ensure_schema()
    conn = _connect_writable()
    try:
        with conn:
            cursor = conn.execute(
                f"INSERT INTO {table_name} "
                f"(PLAN_ID, STATUS, TOTAL, PROCESSED, FAILED_COUNT, CURRENT_CODE, "
                f"FAILURES, MESSAGE, STARTED_AT, FINISHED_AT, ACK) "
                f"VALUES (?, 'running', ?, 0, 0, '', '[]', '', ?, '', 0)",
                (plan_id, total, started_at)
            )
            return cursor.lastrowid
    finally:
        conn.close()


def update_task(task_id, **fields):
    updates = []
    params = []
    for key, value in fields.items():
        if key not in _ALLOWED_UPDATE_FIELDS:
            raise ValueError(f'不支持的字段: {key}')
        if key == 'failures' and not isinstance(value, str):
            value = json.dumps(value, ensure_ascii=False)
        updates.append(f"{key} = ?")
        params.append(value)
    if not updates:
        return 0
    params.append(task_id)
    conn = _connect_writable()
    try:
        with conn:
            cursor = conn.execute(
                f"UPDATE {table_name} SET {', '.join(updates)} WHERE TASK_ID = ?",
                params
            )
            return cursor.rowcount
    finally:
        conn.close()


def get_task(task_id):
    conn = _connect_if_exists()
    if conn is None:
        return None
    try:
        try:
            return _fetch_one(
                conn,
                f"SELECT * FROM {table_name} WHERE TASK_ID = ?",
                (task_id,)
            )
        except sqlite3.Error:
            return None
    finally:
        conn.close()


def get_latest_task(plan_id):
    """获取某 Plan 最近一次任务（不区分是否已确认，由调用方判断恢复/隐藏）。"""
    conn = _connect_if_exists()
    if conn is None:
        return None
    try:
        try:
            return _fetch_one(
                conn,
                f"SELECT * FROM {table_name} "
                f"WHERE PLAN_ID = ? ORDER BY TASK_ID DESC LIMIT 1",
                (plan_id,)
            )
        except sqlite3.Error:
            return None
    finally:
        conn.close()


def acknowledge_task(task_id):
    conn = _connect_writable()
    try:
        with conn:
            cursor = conn.execute(
                f"UPDATE {table_name} SET ACK = 1 WHERE TASK_ID = ?",
                (task_id,)
            )
            return cursor.rowcount
    finally:
        conn.close()


def mark_running_interrupted(active_task_id, finished_at, message):
    """把不是当前进程正在执行的 running 任务标记为中断。"""
    conn = _connect_if_exists()
    if conn is None:
        return 0
    exclude_id = active_task_id if active_task_id is not None else -1
    try:
        try:
            with conn:
                cursor = conn.execute(
                    f"UPDATE {table_name} SET STATUS = 'interrupted', "
                    f"FINISHED_AT = ?, MESSAGE = ?, CURRENT_CODE = '' "
                    f"WHERE STATUS = 'running' AND TASK_ID != ?",
                    (finished_at, message, exclude_id)
                )
                return cursor.rowcount
        except sqlite3.Error:
            return 0
    finally:
        conn.close()
