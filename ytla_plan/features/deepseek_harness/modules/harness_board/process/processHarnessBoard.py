# coding=utf-8
"""Business logic for the global Harness Board.

The module deliberately has no plan_id or module_id parameter. All callers
share one database and one board. See utils/config_database_sqlite.py.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from ..const import constHarnessBoard as const
from ..dao import daoHarnessBoard as dao


class BoardValidationError(ValueError):
    """A request field failed validation."""


class BoardNotFoundError(LookupError):
    """An item or supporting resource does not exist."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _text(value, label: str, max_length: int, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise BoardValidationError(f"{label} 必须是字符串")
    text = value.strip()
    if required and not text:
        raise BoardValidationError(f"{label} 不能为空")
    if len(text) > max_length:
        raise BoardValidationError(f"{label} 不能超过 {max_length} 个字符")
    return text


def _enum(value, label: str, allowed: list[str], default: str | None = None) -> str:
    if value is None or value == "":
        if default is None:
            raise BoardValidationError(f"{label} 不能为空")
        return default
    if not isinstance(value, str) or value not in allowed:
        raise BoardValidationError(f"{label} 必须是 {', '.join(allowed)} 之一")
    return value


def _boolean(value, label: str, default: bool = False) -> bool:
    if value is None:
        return default
    if not isinstance(value, bool):
        raise BoardValidationError(f"{label} 必须是布尔值")
    return value


def _tags(value) -> str:
    """Accept a comma-separated string or a list and store a normalized string."""
    if value is None:
        return ""
    raw = value
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, (list, tuple)):
        raise BoardValidationError("tags 必须是字符串数组或逗号分隔字符串")

    parts = []
    seen = set()
    for part in raw:
        if not isinstance(part, str):
            raise BoardValidationError("tags 中的每一项都必须是字符串")
        tag = part.strip()
        if not tag:
            continue
        if len(tag) > 32:
            raise BoardValidationError("单个 tag 不能超过 32 个字符")
        if tag not in seen:
            seen.add(tag)
            parts.append(tag)
    if len(parts) > 20:
        raise BoardValidationError("最多只能设置 20 个 tag")
    return ", ".join(parts)


def _item_id(value) -> int:
    try:
        item_id = int(value)
    except (TypeError, ValueError):
        raise BoardValidationError("item_id 必须是整数")
    if item_id <= 0:
        raise BoardValidationError("item_id 必须大于 0")
    return item_id


def _normalize_item(row: dict) -> dict:
    return {
        "item_id": row.get("ITEM_ID"),
        "title": row.get("TITLE", ""),
        "body": row.get("BODY", ""),
        "kind": row.get("KIND", const.DEFAULT_KIND),
        "author": row.get("AUTHOR", const.DEFAULT_AUTHOR),
        "status": row.get("STATUS", const.DEFAULT_STATUS),
        "waiting_on": row.get("WAITING_ON", "none"),
        "priority": row.get("PRIORITY", const.DEFAULT_PRIORITY),
        "tags": row.get("TAGS", ""),
        "sort_order": row.get("SORT_ORDER", 0),
        "assigned_agent": row.get("ASSIGNED_AGENT", ""),
        "created_at": row.get("CREATED_AT"),
        "updated_at": row.get("UPDATED_AT"),
        "completed_at": row.get("COMPLETED_AT"),
        "comment_count": row.get("COMMENT_COUNT", 0),
        "source_board_kind": row.get("SOURCE_BOARD_KIND", ""),
        "source_board_id": row.get("SOURCE_BOARD_ID"),
        "source_board_name": row.get("SOURCE_BOARD_NAME", ""),
        "source_item_id": row.get("SOURCE_ITEM_ID"),
        "imported_at": row.get("IMPORTED_AT"),
    }


def _normalize_comment(row: dict) -> dict:
    return {
        "comment_id": row.get("COMMENT_ID"),
        "item_id": row.get("ITEM_ID"),
        "author": row.get("AUTHOR", "human"),
        "body": row.get("BODY", ""),
        "created_at": row.get("CREATED_AT"),
    }


_AUTHOR_PATTERN = re.compile(const.AUTHOR_PATTERN)


def _is_valid_author(value) -> bool:
    if not isinstance(value, str):
        return False
    if value in const.AUTHORS:
        return True
    return bool(_AUTHOR_PATTERN.match(value))


def _actor(value, default: str = "human") -> str:
    if value is None or value == "":
        return default
    if not _is_valid_author(value):
        raise BoardValidationError(
            "actor 必须是 human、deepseek_harness 或合法的 AI 身份标识"
        )
    return value


def _record_event(
    item_id: int,
    event_type: str,
    actor: str,
    detail: dict | None = None,
    created_at: str | None = None,
) -> dict:
    if event_type not in const.EVENT_TYPES:
        raise BoardValidationError(f"未知事件类型：{event_type}")
    event = {
        "event_id": dao.add_event(
            item_id,
            event_type,
            _actor(actor),
            json.dumps(detail or {}, ensure_ascii=False),
            created_at or _now(),
        ),
        "item_id": item_id,
        "event_type": event_type,
        "actor": actor,
        "detail": detail or {},
        "created_at": created_at or _now(),
    }
    return event


def _normalize_event(row: dict) -> dict:
    detail = row.get("DETAIL") or "{}"
    try:
        detail_value = json.loads(detail)
    except (TypeError, ValueError):
        detail_value = {"raw": detail}
    return {
        "event_id": row.get("EVENT_ID"),
        "item_id": row.get("ITEM_ID"),
        "event_type": row.get("EVENT_TYPE"),
        "actor": row.get("ACTOR"),
        "detail": detail_value,
        "created_at": row.get("CREATED_AT"),
    }


def _item_with_comments(item_id: int) -> dict:
    row = dao.get_item(item_id)
    if not row:
        raise BoardNotFoundError(f"看板条目不存在：{item_id}")
    item = _normalize_item(row)
    item["comments"] = [
        _normalize_comment(comment) for comment in dao.list_comments(item_id)
    ]
    item["comment_count"] = len(item["comments"])
    item["events"] = [
        _normalize_event(event) for event in dao.list_events_for_item(item_id)
    ]
    return item


def _summary(items: list[dict]) -> dict:
    by_status = {status: 0 for status in const.STATUS_KEYS}
    by_waiting = {waiting: 0 for waiting in const.WAITING_VALUES}
    deepseek_ideas = 0
    open_count = 0

    for item in items:
        status = item.get("status", const.DEFAULT_STATUS)
        waiting = item.get("waiting_on", "none")
        if status in by_status:
            by_status[status] += 1
        if waiting in by_waiting:
            by_waiting[waiting] += 1
        if status != "done":
            open_count += 1
        if item.get("kind") == "idea" and item.get("author") == "deepseek_harness":
            deepseek_ideas += 1

    return {
        "total": len(items),
        "open": open_count,
        "by_status": by_status,
        "by_waiting": by_waiting,
        "deepseek_ideas": deepseek_ideas,
    }


def _meta() -> dict:
    raw = dao.get_meta()
    return {
        "board_name": raw.get("board_name", const.BOARD_NAME),
        "board_description": raw.get("board_description", const.BOARD_DESCRIPTION),
        "schema_version": raw.get("schema_version", const.SCHEMA_VERSION),
        "agent_protocol_version": raw.get("agent_protocol_version", const.AGENT_PROTOCOL_VERSION),
        "created_at": raw.get("created_at"),
    }


def get_board() -> dict:
    raw_items = dao.list_items()
    items = [_normalize_item(row) for row in raw_items]
    return {
        "meta": _meta(),
        "lanes": const.LANES,
        "kinds": const.KINDS,
        "priorities": [
            {"key": p["key"], "title": p["title"]} for p in const.PRIORITIES
        ],
        "items": items,
        "summary": _summary(items),
        "generated_at": _now(),
    }


def get_item(item_id: int) -> dict:
    return _item_with_comments(_item_id(item_id))


def _nonnegative_int(value, label: str, default: int, maximum: int | None = None) -> int:
    if value is None or value == "":
        return default
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise BoardValidationError(f"{label} 必须是整数")
    if number < 0:
        raise BoardValidationError(f"{label} 不能小于 0")
    if maximum is not None and number > maximum:
        raise BoardValidationError(f"{label} 不能大于 {maximum}")
    return number


def get_events(after_event_id=0, limit=100) -> dict:
    after = _nonnegative_int(after_event_id, "after", 0)
    limit = _nonnegative_int(limit, "limit", 100, 500)
    if limit == 0:
        events = []
    else:
        events = [
            _normalize_event(row)
            for row in dao.list_events(after, limit)
        ]
    latest = dao.latest_event_id()
    last_id = events[-1]["event_id"] if events else after
    return {
        "events": events,
        "cursor": last_id,
        "latest_event_id": latest,
        "has_more": latest > last_id,
    }


def create_item(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BoardValidationError("请求体必须是 JSON 对象")

    title = _text(payload.get("title"), "title", 160, required=True)
    body = _text(payload.get("body"), "body", 40000)
    kind = _enum(payload.get("kind"), "kind", const.KIND_KEYS, const.DEFAULT_KIND)
    priority = _enum(
        payload.get("priority"), "priority", const.PRIORITY_KEYS, const.DEFAULT_PRIORITY
    )
    tags = _tags(payload.get("tags"))
    needs_response = _boolean(payload.get("needs_response"), "needs_response", True)
    waiting_on = "agent" if needs_response else "none"

    now = _now()
    record = {
        "title": title,
        "body": body,
        "kind": kind,
        "author": const.DEFAULT_AUTHOR,
        "status": const.DEFAULT_STATUS,
        "waiting_on": waiting_on,
        "priority": priority,
        "tags": tags,
        "sort_order": dao.next_sort_order(const.DEFAULT_STATUS),
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
    }
    item_id = dao.create_item(record)
    _record_event(
        item_id,
        "item_created",
        record["author"],
        {
            "title": title,
            "kind": kind,
            "status": record["status"],
            "waiting_on": waiting_on,
        },
        now,
    )
    return _item_with_comments(item_id)


def update_item(item_id: int, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BoardValidationError("请求体必须是 JSON 对象")
    item_id = _item_id(item_id)
    if not dao.get_item(item_id):
        raise BoardNotFoundError(f"看板条目不存在：{item_id}")

    updates = {}
    if "title" in payload:
        updates["title"] = _text(payload.get("title"), "title", 160, required=True)
    if "body" in payload:
        updates["body"] = _text(payload.get("body"), "body", 40000)
    if "kind" in payload:
        updates["kind"] = _enum(payload.get("kind"), "kind", const.KIND_KEYS)
    if "priority" in payload:
        updates["priority"] = _enum(
            payload.get("priority"), "priority", const.PRIORITY_KEYS
        )
    if "tags" in payload:
        updates["tags"] = _tags(payload.get("tags"))
    if not updates:
        raise BoardValidationError("没有可更新的字段")

    updates["updated_at"] = _now()
    dao.update_item(item_id, updates)
    _record_event(
        item_id,
        "item_updated",
        "human",
        {"fields": sorted(field for field in updates if field != "updated_at")},
        updates["updated_at"],
    )
    return _item_with_comments(item_id)


def move_item(item_id: int, payload: dict, actor: str = "human") -> dict:
    if not isinstance(payload, dict):
        raise BoardValidationError("请求体必须是 JSON 对象")
    item_id = _item_id(item_id)
    current = dao.get_item(item_id)
    if not current:
        raise BoardNotFoundError(f"看板条目不存在：{item_id}")

    actor = _actor(actor)
    status = _enum(payload.get("status"), "status", const.STATUS_KEYS)
    now = _now()
    waiting_on = const.DEFAULT_WAITING_BY_STATUS[status]
    completed_at = now if status == "done" else None
    sort_order = dao.next_sort_order(status)
    dao.move_item(item_id, status, waiting_on, sort_order, now, completed_at)
    _record_event(
        item_id,
        "item_moved",
        actor,
        {
            "from_status": current.get("STATUS"),
            "to_status": status,
            "waiting_on": waiting_on,
        },
        now,
    )
    return _item_with_comments(item_id)


def add_comment(item_id: int, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BoardValidationError("请求体必须是 JSON 对象")
    item_id = _item_id(item_id)
    current = dao.get_item(item_id)
    if not current:
        raise BoardNotFoundError(f"看板条目不存在：{item_id}")

    body = _text(payload.get("body"), "body", 20000, required=True)
    notify_agent = _boolean(payload.get("notify_agent"), "notify_agent", True)
    now = _now()
    comment_id = dao.add_comment(item_id, "human", body, now)

    if notify_agent and current.get("STATUS") != "done":
        if current.get("WAITING_ON") != "agent":
            dao.set_waiting_on(item_id, "agent", now)
        else:
            dao.touch_item(item_id, now)
    else:
        dao.touch_item(item_id, now)

    _record_event(
        item_id,
        "comment_added",
        "human",
        {
            "comment_id": comment_id,
            "notify_agent": notify_agent,
            "status": current.get("STATUS"),
        },
        now,
    )

    comment = {
        "comment_id": comment_id,
        "item_id": item_id,
        "author": "human",
        "body": body,
        "created_at": now,
    }
    return {"item": _item_with_comments(item_id), "comment": comment}


def agent_respond(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BoardValidationError("请求体必须是 JSON 对象")
    item_id = _item_id(payload.get("item_id"))
    current = dao.get_item(item_id)
    if not current:
        raise BoardNotFoundError(f"看板条目不存在：{item_id}")

    message = _text(payload.get("message"), "message", 20000, required=True)
    status = _enum(
        payload.get("status"), "status", const.STATUS_KEYS, "review"
    )
    now = _now()
    comment_id = dao.add_comment(item_id, "deepseek_harness", message, now)

    waiting_on = const.DEFAULT_WAITING_BY_STATUS[status]
    completion = now if status == "done" else None
    dao.move_item(
        item_id,
        status,
        waiting_on,
        dao.next_sort_order(status),
        now,
        completion,
    )
    _record_event(
        item_id,
        "comment_added",
        "deepseek_harness",
        {"comment_id": comment_id, "status": status},
        now,
    )
    _record_event(
        item_id,
        "item_moved",
        "deepseek_harness",
        {
            "from_status": current.get("STATUS"),
            "to_status": status,
            "waiting_on": waiting_on,
        },
        now,
    )

    comment = {
        "comment_id": comment_id,
        "item_id": item_id,
        "author": "deepseek_harness",
        "body": message,
        "created_at": now,
    }
    return {"item": _item_with_comments(item_id), "comment": comment}


def agent_idea(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BoardValidationError("请求体必须是 JSON 对象")
    title = _text(payload.get("title"), "title", 160, required=True)
    body = _text(payload.get("body"), "body", 40000)
    priority = _enum(
        payload.get("priority"), "priority", const.PRIORITY_KEYS, const.DEFAULT_PRIORITY
    )
    tags = _tags(payload.get("tags"))

    now = _now()
    record = {
        "title": title,
        "body": body,
        "kind": "idea",
        "author": "deepseek_harness",
        "status": "review",
        "waiting_on": "human",
        "priority": priority,
        "tags": tags,
        "sort_order": dao.next_sort_order("review"),
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
    }
    item_id = dao.create_item(record)
    _record_event(
        item_id,
        "item_created",
        "deepseek_harness",
        {
            "title": title,
            "kind": "idea",
            "status": "review",
            "waiting_on": "human",
        },
        now,
    )
    return _item_with_comments(item_id)


def _with_comments(item: dict) -> dict:
    detail = _item_with_comments(item["item_id"])
    return detail


def get_agent_brief() -> dict:
    raw_items = dao.list_items()
    items = [_normalize_item(row) for row in raw_items]
    summary = _summary(items)

    needs_response_rows = [
        item for item in items
        if item["waiting_on"] == "agent" and item["status"] != "done"
    ]
    awaiting_human_rows = [
        item for item in items
        if item["waiting_on"] == "human" and item["status"] != "done"
    ]
    own_idea_rows = [
        item for item in items
        if item["author"] == "deepseek_harness" and item["kind"] == "idea"
    ]

    needs_response = [_with_comments(item) for item in needs_response_rows]
    awaiting_human = [_with_comments(item) for item in awaiting_human_rows]
    my_ideas = [_with_comments(item) for item in own_idea_rows]

    priority_order = const.PRIORITY_WEIGHT
    needs_response.sort(
        key=lambda item: (
            -priority_order.get(item.get("priority", "medium"), 0),
            item.get("item_id", 0),
        )
    )
    awaiting_human.sort(
        key=lambda item: (
            -priority_order.get(item.get("priority", "medium"), 0),
            item.get("item_id", 0),
        )
    )
    my_ideas.sort(key=lambda item: item.get("item_id", 0))

    return {
        "meta": _meta(),
        "summary": summary,
        "lanes": const.LANES,
        "needs_response": needs_response,
        "awaiting_human": awaiting_human,
        "my_ideas": my_ideas,
        "agent_identity": "deepseek_harness",
        "human_identity": "human",
        "protocol_version": const.AGENT_PROTOCOL_VERSION,
        "generated_at": _now(),
    }


def get_protocol() -> dict:
    path = Path(__file__).resolve().parents[1] / "dataset" / const.PROTOCOL_FILENAME
    if not path.is_file():
        raise BoardNotFoundError("Agent 协议文件不存在")
    return {
        "title": "Harness Board Agent Protocol",
        "version": const.AGENT_PROTOCOL_VERSION,
        "format": "markdown",
        "content": path.read_text(encoding="utf-8"),
    }


# ---------------------------------------------------------------------------
# Cross-board transfer support
# ---------------------------------------------------------------------------

def _event_detail(value) -> dict:
    if isinstance(value, dict):
        return dict(value)
    try:
        parsed = json.loads(value or "{}")
    except (TypeError, ValueError):
        return {"raw": value}
    return parsed if isinstance(parsed, dict) else {"raw": parsed}


def export_items(item_ids) -> list[dict]:
    """Return full item snapshots (comments + event history) for transfer."""
    if not isinstance(item_ids, (list, tuple)) or not item_ids:
        raise BoardValidationError("item_ids 必须是非空数组")
    ids = []
    for raw in item_ids:
        item_id = _item_id(raw)
        if item_id not in ids:
            ids.append(item_id)
    exported = []
    for item_id in ids:
        row = dao.get_item(item_id)
        if not row:
            raise BoardNotFoundError(f"看板条目不存在：{item_id}")
        item = _normalize_item(row)
        comments = [
            {
                "author": comment.get("AUTHOR", "human"),
                "body": comment.get("BODY", ""),
                "created_at": comment.get("CREATED_AT"),
                "source_comment_id": comment.get("COMMENT_ID"),
            }
            for comment in dao.list_comments(item_id)
        ]
        events = []
        for event_row in dao.list_events_for_item(item_id):
            events.append({
                "event_type": event_row.get("EVENT_TYPE"),
                "actor": event_row.get("ACTOR"),
                "detail": _event_detail(event_row.get("DETAIL")),
                "created_at": event_row.get("CREATED_AT"),
            })
        exported.append({**item, "item_id": item_id, "comments": comments, "events": events})
    return exported


def import_items_from_transfer(items, source_meta: dict, target_descriptor: dict | None = None,
                               mode: str = "copy", actor: str = "human",
                               now: str | None = None, batch_id: str = "",
                               downgrade_waiting: bool = False) -> list[dict]:
    """Import exported items into the Harness Board preserving full content."""
    if not isinstance(items, (list, tuple)):
        raise BoardValidationError("items 必须是数组")
    now = now or _now()
    actor = _actor(actor)
    source_meta = source_meta or {}
    target_descriptor = target_descriptor or {
        "kind": "harness_board", "board_id": None, "name": const.BOARD_NAME,
    }
    results = []
    for item in items:
        waiting_before = item.get("waiting_on", "none")
        waiting_after = "none" if downgrade_waiting else waiting_before
        title = _text(item.get("title"), "title", 160, required=True)
        body = _text(item.get("body"), "body", 40000)
        kind = _enum(item.get("kind"), "kind", const.KIND_KEYS, const.DEFAULT_KIND)
        priority = _enum(
            item.get("priority"), "priority", const.PRIORITY_KEYS, const.DEFAULT_PRIORITY
        )
        status = _enum(item.get("status"), "status", const.STATUS_KEYS, const.DEFAULT_STATUS)
        tags = _tags(item.get("tags"))
        author = _actor(item.get("author"), "human")
        assigned_agent = _text(item.get("assigned_agent"), "assigned_agent", 64)
        created_at = item.get("created_at") or now
        updated_at = item.get("updated_at") or now
        completed_at = item.get("completed_at")
        sort_order = item.get("sort_order", 0)
        try:
            sort_order = int(sort_order)
        except (TypeError, ValueError):
            sort_order = 0
        record = {
            "title": title,
            "body": body,
            "kind": kind,
            "author": author,
            "status": status,
            "waiting_on": waiting_after,
            "priority": priority,
            "tags": tags,
            "sort_order": sort_order,
            "assigned_agent": assigned_agent,
            "created_at": created_at,
            "updated_at": updated_at,
            "completed_at": completed_at,
            "source_board_kind": source_meta.get("kind", ""),
            "source_board_id": source_meta.get("board_id"),
            "source_board_name": source_meta.get("name", ""),
            "source_item_id": item.get("item_id"),
            "imported_at": now,
        }
        target_item_id = dao.create_item(record)
        for comment in item.get("comments") or []:
            dao.add_comment(
                target_item_id,
                _actor(comment.get("author"), "human"),
                comment.get("body", ""),
                comment.get("created_at") or now,
            )
        for event in item.get("events") or []:
            detail = _event_detail(event.get("detail"))
            detail["imported_from_transfer"] = True
            detail["source_board_kind"] = source_meta.get("kind", "")
            detail["source_board_name"] = source_meta.get("name", "")
            detail["source_item_id"] = item.get("item_id")
            event_type = event.get("event_type")
            if event_type not in const.EVENT_TYPES:
                event_type = "item_updated"
            dao.add_event(
                target_item_id,
                event_type,
                _actor(event.get("actor"), "human"),
                json.dumps(detail, ensure_ascii=False),
                event.get("created_at") or now,
            )
        _record_event(
            target_item_id,
            "item_transferred",
            actor,
            {
                "mode": mode,
                "batch_id": batch_id,
                "source": source_meta,
                "source_item_id": item.get("item_id"),
                "target": target_descriptor,
                "waiting_on_before": waiting_before,
                "waiting_on_after": waiting_after,
                "downgraded": bool(downgrade_waiting),
            },
            now,
        )
        if downgrade_waiting:
            _record_event(
                target_item_id,
                "waiting_downgraded",
                actor,
                {
                    "from": "agent",
                    "to": "none",
                    "reason": "no_matching_ai",
                    "assigned_agent": assigned_agent,
                    "source_item_id": item.get("item_id"),
                    "batch_id": batch_id,
                },
                now,
            )
        results.append({
            "item_id": target_item_id,
            "target_item_id": target_item_id,
            "title": title,
            "waiting_on_before": waiting_before,
            "waiting_on_after": waiting_after,
            "downgraded": bool(downgrade_waiting),
        })
    return results


def remove_items_for_transfer(item_ids) -> int:
    """Delete moved-out source items (comments and events included)."""
    if not isinstance(item_ids, (list, tuple)) or not item_ids:
        raise BoardValidationError("item_ids 必须是非空数组")
    removed = 0
    for raw in item_ids:
        item_id = _item_id(raw)
        if not dao.get_item(item_id):
            raise BoardNotFoundError(f"看板条目不存在：{item_id}")
        dao.delete_item(item_id)
        removed += 1
    return removed
