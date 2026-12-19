# coding=utf-8
"""Business logic for the DSH Lab Notes module.

The notebook is global on purpose: all Plans and Module instances share the
same lab scratch space. See utils/config_database_sqlite.py.
"""

from datetime import datetime, timezone

from ..const import constLabNotes as const
from ..dao import daoLabNotes as dao


class LabNotesValidationError(ValueError):
    """A request field failed validation."""


class LabNotesNotFoundError(LookupError):
    """The requested note does not exist."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _note_id(value) -> int:
    try:
        note_id = int(value)
    except (TypeError, ValueError):
        raise LabNotesValidationError("note_id 必须是整数")
    if note_id <= 0:
        raise LabNotesValidationError("note_id 必须大于 0")
    return note_id


def _text(value, label: str, max_length: int, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise LabNotesValidationError(f"{label} 必须是字符串")
    text = value.strip()
    if required and not text:
        raise LabNotesValidationError(f"{label} 不能为空")
    if len(text) > max_length:
        raise LabNotesValidationError(f"{label} 不能超过 {max_length} 个字符")
    return text


def _body(value) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise LabNotesValidationError("正文必须是字符串")
    if len(value) > const.MAX_BODY_CHARS:
        raise LabNotesValidationError(f"正文不能超过 {const.MAX_BODY_CHARS} 个字符")
    return value


def _status(value, default: str | None = None) -> str:
    if value is None or value == "":
        if default is None:
            raise LabNotesValidationError("状态不能为空")
        return default
    if not isinstance(value, str) or value not in const.STATUS_KEYS:
        raise LabNotesValidationError(
            "状态必须是 " + ", ".join(const.STATUS_KEYS) + " 之一"
        )
    return value


def _tags(value) -> str:
    if value is None:
        return ""
    raw = value
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, (list, tuple)):
        raise LabNotesValidationError("标签必须是字符串数组或逗号分隔字符串")
    parts = []
    seen = set()
    for part in raw:
        if not isinstance(part, str):
            raise LabNotesValidationError("标签中的每一项都必须是字符串")
        tag = part.strip()
        if not tag:
            continue
        if len(tag) > const.MAX_TAG_CHARS:
            raise LabNotesValidationError(f"单个标签不能超过 {const.MAX_TAG_CHARS} 个字符")
        if tag not in seen:
            seen.add(tag)
            parts.append(tag)
    if len(parts) > const.MAX_TAGS:
        raise LabNotesValidationError(f"最多只能设置 {const.MAX_TAGS} 个标签")
    return ", ".join(parts)


def _normalize(row: dict) -> dict:
    return {
        "note_id": row.get("NOTE_ID"),
        "title": row.get("TITLE", ""),
        "body": row.get("BODY", ""),
        "status": row.get("STATUS", const.DEFAULT_STATUS),
        "tags": row.get("TAGS", ""),
        "created_at": row.get("CREATED_AT"),
        "updated_at": row.get("UPDATED_AT"),
    }


def _stats(items: list[dict]) -> dict:
    by_status = {key: 0 for key in const.STATUS_KEYS}
    for item in items:
        status = item.get("status")
        if status in by_status:
            by_status[status] += 1
    return {
        "total": len(items),
        "by_status": by_status,
    }


def list_notes() -> dict:
    items = [_normalize(row) for row in dao.list_notes()]
    return {
        "items": items,
        "count": len(items),
        "statuses": const.NOTE_STATUSES,
        "stats": _stats(items),
    }


def get_note(note_id) -> dict:
    resolved_id = _note_id(note_id)
    row = dao.get_note(resolved_id)
    if row is None:
        raise LabNotesNotFoundError("实验笔记不存在")
    return _normalize(row)


def create_note(payload) -> dict:
    if not isinstance(payload, dict):
        raise LabNotesValidationError("请求体必须是 JSON 对象")

    title = _text(payload.get("title"), "标题", const.MAX_TITLE_CHARS, required=True)
    body = _body(payload.get("body"))
    status = _status(payload.get("status"), const.DEFAULT_STATUS)
    tags = _tags(payload.get("tags"))

    note_id = dao.create_note(title, body, status, tags, _now())
    return {"note": get_note(note_id)}


def update_note(note_id, payload) -> dict:
    resolved_id = _note_id(note_id)
    if not isinstance(payload, dict):
        raise LabNotesValidationError("请求体必须是 JSON 对象")

    existing = get_note(resolved_id)

    fields = {}
    if "title" in payload:
        fields["title"] = _text(
            payload.get("title"), "标题", const.MAX_TITLE_CHARS, required=True
        )
    if "body" in payload:
        fields["body"] = _body(payload.get("body"))
    if "status" in payload:
        fields["status"] = _status(payload.get("status"))
    if "tags" in payload:
        fields["tags"] = _tags(payload.get("tags"))

    if not fields:
        raise LabNotesValidationError("没有可更新的字段")

    dao.update_note(resolved_id, fields, _now())
    updated = get_note(resolved_id)
    updated["previous_status"] = existing.get("status")
    return {"note": updated}


def delete_note(note_id) -> dict:
    resolved_id = _note_id(note_id)
    get_note(resolved_id)
    dao.delete_note(resolved_id)
    return {"note_id": resolved_id}
