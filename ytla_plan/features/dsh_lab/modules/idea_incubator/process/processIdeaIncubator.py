# coding=utf-8
"""Business logic for the DSH Lab Idea Incubator module.

The incubator is global on purpose: all Plans and Module instances share the
same idea tracking space. See utils/config_database_sqlite.py.
"""

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

from ..const import constIdeaIncubator as const
from ..dao import daoIdeaIncubator as dao


class IdeaIncubatorValidationError(ValueError):
    """A request field failed validation."""


class IdeaIncubatorNotFoundError(LookupError):
    """The requested idea does not exist."""


class IdeaIncubatorBoardError(RuntimeError):
    """Reading the Harness Board failed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _idea_id(value) -> int:
    try:
        idea_id = int(value)
    except (TypeError, ValueError):
        raise IdeaIncubatorValidationError("idea_id 必须是整数")
    if idea_id <= 0:
        raise IdeaIncubatorValidationError("idea_id 必须大于 0")
    return idea_id


def _text(value, label: str, max_length: int, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise IdeaIncubatorValidationError(f"{label} 必须是字符串")
    text = value.strip()
    if required and not text:
        raise IdeaIncubatorValidationError(f"{label} 不能为空")
    if len(text) > max_length:
        raise IdeaIncubatorValidationError(f"{label} 不能超过 {max_length} 个字符")
    return text


def _notes(value) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise IdeaIncubatorValidationError("备注必须是字符串")
    if len(value) > const.MAX_NOTES_CHARS:
        raise IdeaIncubatorValidationError(f"备注不能超过 {const.MAX_NOTES_CHARS} 个字符")
    return value


def _category(value, default: str | None = None) -> str:
    if value is None or value == "":
        if default is None:
            raise IdeaIncubatorValidationError("类别不能为空")
        return default
    if not isinstance(value, str) or value not in const.CATEGORY_KEYS:
        raise IdeaIncubatorValidationError(
            "类别必须是 " + ", ".join(const.CATEGORY_KEYS) + " 之一"
        )
    return value


def _status(value, default: str | None = None) -> str:
    if value is None or value == "":
        if default is None:
            raise IdeaIncubatorValidationError("状态不能为空")
        return default
    if not isinstance(value, str) or value not in const.STATUS_KEYS:
        raise IdeaIncubatorValidationError(
            "状态必须是 " + ", ".join(const.STATUS_KEYS) + " 之一"
        )
    return value


def _board_card_id(value) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise IdeaIncubatorValidationError("关联看板卡片 ID 必须是正整数")
    if isinstance(value, int):
        card_id = value
    elif isinstance(value, str) and value.strip().isdigit():
        card_id = int(value.strip())
    else:
        raise IdeaIncubatorValidationError("关联看板卡片 ID 必须是正整数")
    if card_id <= 0:
        raise IdeaIncubatorValidationError("关联看板卡片 ID 必须大于 0")
    return card_id


def _normalize(row: dict) -> dict:
    return {
        "idea_id": row.get("IDEA_ID"),
        "title": row.get("TITLE", ""),
        "category": row.get("CATEGORY", const.DEFAULT_CATEGORY),
        "status": row.get("STATUS", const.DEFAULT_STATUS),
        "board_card_id": row.get("BOARD_CARD_ID"),
        "target_feature": row.get("TARGET_FEATURE", ""),
        "notes": row.get("NOTES", ""),
        "created_at": row.get("CREATED_AT"),
        "updated_at": row.get("UPDATED_AT"),
    }


def _stats(items: list[dict]) -> dict:
    by_status = {key: 0 for key in const.STATUS_KEYS}
    by_category = {key: 0 for key in const.CATEGORY_KEYS}
    for item in items:
        status = item.get("status")
        if status in by_status:
            by_status[status] += 1
        category = item.get("category")
        if category in by_category:
            by_category[category] += 1
    return {
        "total": len(items),
        "by_status": by_status,
        "by_category": by_category,
    }


def list_ideas() -> dict:
    items = [_normalize(row) for row in dao.list_ideas()]
    return {
        "items": items,
        "count": len(items),
        "statuses": const.IDEA_STATUSES,
        "categories": const.IDEA_CATEGORIES,
        "stats": _stats(items),
    }


def get_idea(idea_id) -> dict:
    resolved_id = _idea_id(idea_id)
    row = dao.get_idea(resolved_id)
    if row is None:
        raise IdeaIncubatorNotFoundError("点子不存在")
    return _normalize(row)


def create_idea(payload) -> dict:
    if not isinstance(payload, dict):
        raise IdeaIncubatorValidationError("请求体必须是 JSON 对象")

    title = _text(payload.get("title"), "标题", const.MAX_TITLE_CHARS, required=True)
    category = _category(payload.get("category"), const.DEFAULT_CATEGORY)
    status = _status(payload.get("status"), const.DEFAULT_STATUS)
    board_card_id = _board_card_id(payload.get("board_card_id"))
    target_feature = _text(
        payload.get("target_feature"),
        "目标 feature",
        const.MAX_TARGET_FEATURE_CHARS,
    )
    notes = _notes(payload.get("notes"))

    idea_id = dao.create_idea(
        title,
        category,
        status,
        board_card_id,
        target_feature,
        notes,
        _now(),
    )
    return {"idea": get_idea(idea_id)}


def update_idea(idea_id, payload) -> dict:
    resolved_id = _idea_id(idea_id)
    if not isinstance(payload, dict):
        raise IdeaIncubatorValidationError("请求体必须是 JSON 对象")

    existing = get_idea(resolved_id)

    fields = {}
    if "title" in payload:
        fields["title"] = _text(
            payload.get("title"), "标题", const.MAX_TITLE_CHARS, required=True
        )
    if "category" in payload:
        fields["category"] = _category(payload.get("category"))
    if "status" in payload:
        fields["status"] = _status(payload.get("status"))
    if "board_card_id" in payload:
        fields["board_card_id"] = _board_card_id(payload.get("board_card_id"))
    if "target_feature" in payload:
        fields["target_feature"] = _text(
            payload.get("target_feature"),
            "目标 feature",
            const.MAX_TARGET_FEATURE_CHARS,
        )
    if "notes" in payload:
        fields["notes"] = _notes(payload.get("notes"))

    if not fields:
        raise IdeaIncubatorValidationError("没有可更新的字段")

    dao.update_idea(resolved_id, fields, _now())
    updated = get_idea(resolved_id)
    updated["previous_status"] = existing.get("status")
    return {"idea": updated}


def delete_idea(idea_id) -> dict:
    resolved_id = _idea_id(idea_id)
    get_idea(resolved_id)
    dao.delete_idea(resolved_id)
    return {"idea_id": resolved_id}


def _board_api_base(override=None) -> str:
    if override is not None and override != "":
        if not isinstance(override, str):
            raise IdeaIncubatorValidationError("看板 API 地址必须是字符串")
        raw = override
    else:
        raw = os.environ.get(const.BOARD_API_ENV) or const.BOARD_API_DEFAULT_BASE
    return raw.strip().rstrip("/")


def _fetch_board_items(api_base: str) -> list[dict]:
    if not (api_base.startswith("http://") or api_base.startswith("https://")):
        raise IdeaIncubatorBoardError(f"Harness Board API 地址配置无效：{api_base}")

    url = f"{api_base}/harness_board/board"
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(
            request, timeout=const.BOARD_API_TIMEOUT_SECONDS
        ) as response:
            raw_body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise IdeaIncubatorBoardError(f"读取 Harness Board 失败：HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        raise IdeaIncubatorBoardError(
            f"无法连接 Harness Board（{api_base}）：{reason}"
        ) from exc

    try:
        payload = json.loads(raw_body)
    except (TypeError, ValueError) as exc:
        raise IdeaIncubatorBoardError("Harness Board API 返回的不是有效 JSON") from exc
    if not isinstance(payload, dict):
        raise IdeaIncubatorBoardError("Harness Board API 返回格式不正确")
    if payload.get("success") is False:
        message = payload.get("message") or payload.get("error") or "未知错误"
        raise IdeaIncubatorBoardError(f"Harness Board API 返回错误：{message}")
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise IdeaIncubatorBoardError("Harness Board API 返回格式不正确：缺少 data.items")
    return [item for item in data["items"] if isinstance(item, dict)]


def _board_tags(value) -> list[str]:
    if isinstance(value, str):
        raw = value.split(",")
    elif isinstance(value, (list, tuple)):
        raw = value
    else:
        return []
    tags = []
    for part in raw:
        if not isinstance(part, str):
            continue
        tag = part.strip()
        if tag:
            tags.append(tag)
    return tags


def _category_from_tags(tags: list[str]) -> str:
    tag_set = set(tags)
    for tag, category in const.BOARD_CATEGORY_TAGS:
        if tag in tag_set:
            return category
    return const.DEFAULT_CATEGORY


def _card_id(value) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        card_id = int(value)
    except (TypeError, ValueError):
        return None
    return card_id if card_id > 0 else None


def _summary_notes(body: str) -> str:
    text = body.strip()
    if len(text) <= const.MAX_IMPORT_NOTES_CHARS:
        return text
    return text[: const.MAX_IMPORT_NOTES_CHARS - 1].rstrip() + "…"


def import_board_ideas(payload=None) -> dict:
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise IdeaIncubatorValidationError("请求体必须是 JSON 对象")

    api_base = _board_api_base(payload.get("board_api_base"))
    board_items = _fetch_board_items(api_base)

    candidates = []
    for item in board_items:
        if item.get("kind") != "idea":
            continue
        tags = _board_tags(item.get("tags"))
        if const.BOARD_DAILY_IDEA_TAG not in tags:
            continue
        card_id = _card_id(item.get("item_id"))
        if card_id is None:
            continue
        candidates.append((card_id, item, tags))
    candidates.sort(key=lambda entry: entry[0])

    seen_ids = set(dao.list_board_card_ids())
    imported = []
    skipped_count = 0
    now = _now()
    for card_id, item, tags in candidates:
        if card_id in seen_ids:
            skipped_count += 1
            continue
        title_raw = item.get("title")
        title = title_raw.strip() if isinstance(title_raw, str) else ""
        if not title:
            title = f"看板想法 #{card_id}"
        if len(title) > const.MAX_TITLE_CHARS:
            title = title[: const.MAX_TITLE_CHARS].rstrip()
        body_raw = item.get("body")
        notes = _summary_notes(body_raw if isinstance(body_raw, str) else "")
        idea_id = dao.create_idea(
            title,
            _category_from_tags(tags),
            const.DEFAULT_STATUS,
            card_id,
            "",
            notes,
            now,
        )
        seen_ids.add(card_id)
        imported.append(get_idea(idea_id))

    return {
        "imported": imported,
        "imported_count": len(imported),
        "skipped_count": skipped_count,
        "scanned_count": len(candidates),
        "board_api_base": api_base,
    }
