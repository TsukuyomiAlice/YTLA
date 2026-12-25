# coding=utf-8
"""Cross-board item transfer for agile Kanban boards and the Harness Board.

Transfers support copy/move, single/batch, full content (item fields, comments,
event history, original timestamps/authors), and work between any two boards
identified by board (not by Plan). Harness Board is treated as another board
kind and can be both a source and a target.
"""

import json
import uuid
from datetime import datetime, timezone

from ..const import constKanban as const
from ..dao import daoKanbanBoard as dao
from . import processKanbanBoard as board_proc


class KanbanTransferError(ValueError):
    """A transfer request is invalid."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _positive_int(value, label: str) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise KanbanTransferError(f"{label} 必须是整数")
    if number <= 0:
        raise KanbanTransferError(f"{label} 必须大于 0")
    return number


def _item_ids(value) -> list[int]:
    if not isinstance(value, (list, tuple)) or not value:
        raise KanbanTransferError("item_ids 必须是非空数组")
    result = []
    for raw in value:
        item_id = _positive_int(raw, "item_ids 中的每一项")
        if item_id not in result:
            result.append(item_id)
    if len(result) > 200:
        raise KanbanTransferError("单次最多迁移 200 条")
    return result


def _descriptor(kind: str, board_id, name: str, plan_id=None, module_id=None) -> dict:
    return {
        "kind": kind,
        "board_id": board_id,
        "plan_id": plan_id,
        "module_id": module_id,
        "name": name,
    }


def _resolve_kanban_board(board_id=None, plan_id=None, module_id=None,
                          require_initialized: bool = True) -> dict:
    row = None
    if board_id not in (None, ""):
        board_id_int = _positive_int(board_id, "board_id")
        row = dao.get_board(board_id_int)
        if not row:
            raise board_proc.KanbanNotFoundError(f"看板不存在：{board_id_int}")
    elif plan_id not in (None, "") and module_id not in (None, ""):
        row = board_proc.ensure_board_record(plan_id, module_id)
    else:
        raise KanbanTransferError("看板来源/目标需要 board_id，或 plan_id + module_id")
    if require_initialized and not bool(row.get("INITIALIZED", 0)):
        raise board_proc.KanbanConflictError(
            f"看板 {row.get('NAME')} 尚未初始化"
        )
    return row


def _resolve_source(payload: dict) -> dict:
    source = payload.get("source")
    if source is not None:
        if not isinstance(source, dict):
            raise KanbanTransferError("source 必须是对象")
        kind = source.get("kind") or "kanban"
        if kind == const.HARNESS_BOARD_KIND:
            return {
                "kind": const.HARNESS_BOARD_KIND,
                "board_id": None,
                "plan_id": None,
                "module_id": None,
                "name": const.HARNESS_BOARD_NAME,
            }
        if kind != "kanban":
            raise KanbanTransferError("source.kind 必须是 kanban 或 harness_board")
        row = _resolve_kanban_board(
            source.get("board_id"), source.get("plan_id"), source.get("module_id")
        )
        return {
            "kind": "kanban",
            "board_id": row["BOARD_ID"],
            "plan_id": row.get("PLAN_ID"),
            "module_id": row.get("MODULE_ID"),
            "name": row.get("NAME", ""),
        }
    if payload.get("plan_id") in (None, "") or payload.get("module_id") in (None, ""):
        raise KanbanTransferError("缺少 source 或 plan_id/module_id")
    row = board_proc.ensure_board_record(payload.get("plan_id"), payload.get("module_id"))
    if not bool(row.get("INITIALIZED", 0)):
        raise board_proc.KanbanConflictError(f"看板 {row.get('NAME')} 尚未初始化")
    return {
        "kind": "kanban",
        "board_id": row["BOARD_ID"],
        "plan_id": row.get("PLAN_ID"),
        "module_id": row.get("MODULE_ID"),
        "name": row.get("NAME", ""),
    }


def _resolve_target(payload: dict) -> dict:
    target = payload.get("target")
    if not isinstance(target, dict):
        raise KanbanTransferError("target 必须是对象")
    kind = target.get("kind") or "kanban"
    if kind == const.HARNESS_BOARD_KIND:
        return {
            "kind": const.HARNESS_BOARD_KIND,
            "board_id": None,
            "plan_id": None,
            "module_id": None,
            "name": const.HARNESS_BOARD_NAME,
        }
    if kind != "kanban":
        raise KanbanTransferError("target.kind 必须是 kanban 或 harness_board")
    row = _resolve_kanban_board(
        target.get("board_id"), target.get("plan_id"), target.get("module_id")
    )
    # Targets must still belong to an active, non-deleted Plan and module.
    board_proc._validate_module(row.get("PLAN_ID"), row.get("MODULE_ID"))
    return {
        "kind": "kanban",
        "board_id": row["BOARD_ID"],
        "plan_id": row.get("PLAN_ID"),
        "module_id": row.get("MODULE_ID"),
        "name": row.get("NAME", ""),
    }


def _same_board(left: dict, right: dict) -> bool:
    if left["kind"] != right["kind"]:
        return False
    if left["kind"] == const.HARNESS_BOARD_KIND:
        return True
    return int(left.get("board_id") or 0) == int(right.get("board_id") or 0)


def _export_kanban_items(source: dict, item_ids: list[int]) -> list[dict]:
    board_id = source["board_id"]
    items = []
    for item_id in item_ids:
        row = dao.get_item(item_id)
        if (not row or row.get("BOARD_ID") != board_id
                or bool(row.get("TRANSFERRED_OUT", 0))):
            raise board_proc.KanbanNotFoundError(f"看板条目不存在：{item_id}")
        normalized = board_proc._normalize_item(row)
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
        for event_row in dao.list_events_for_item(board_id, item_id):
            event = board_proc._normalize_event(event_row)
            events.append({
                "event_type": event["event_type"],
                "actor": event["actor"],
                "detail": event["detail"],
                "created_at": event["created_at"],
            })
        items.append({
            "item_id": item_id,
            "title": normalized["title"],
            "body": normalized["body"],
            "kind": normalized["kind"],
            "author": normalized["author"],
            "status": normalized["status"],
            "waiting_on": normalized["waiting_on"],
            "priority": normalized["priority"],
            "tags": normalized["tags"],
            "sort_order": normalized["sort_order"],
            "assigned_agent": normalized["assigned_agent"],
            "created_at": normalized["created_at"],
            "updated_at": normalized["updated_at"],
            "completed_at": normalized["completed_at"],
            "comments": comments,
            "events": events,
        })
    return items


def _target_ai_info(target: dict) -> tuple[bool, set[str]]:
    if target["kind"] == const.HARNESS_BOARD_KIND:
        identities = set(const.HARNESS_BOARD_AGENT_IDENTITIES)
        return True, identities
    board_id = target["board_id"]
    rows = [row for row in dao.list_agents(board_id) if bool(row.get("ENABLED", 0))]
    identities = {row.get("IDENTITY") for row in rows if row.get("IDENTITY")}
    return bool(rows), identities


def _should_downgrade(waiting_on: str, assigned_agent: str,
                      has_any_ai: bool, identities: set[str]) -> bool:
    if waiting_on != "agent":
        return False
    if assigned_agent:
        return assigned_agent not in identities
    return not has_any_ai


def _import_to_kanban(target: dict, item: dict, source_meta: dict,
                      actor: str, mode: str, batch_id: str, now: str,
                      has_any_ai: bool, identities: set[str]) -> dict:
    target_board_id = target["board_id"]
    waiting_before = item.get("waiting_on", "none")
    assigned_agent = item.get("assigned_agent") or ""
    downgraded = _should_downgrade(waiting_before, assigned_agent, has_any_ai, identities)
    waiting_after = "none" if downgraded else waiting_before

    record = {
        "board_id": target_board_id,
        "title": item["title"],
        "body": item.get("body", ""),
        "kind": item.get("kind", const.DEFAULT_KIND),
        "author": item.get("author", const.DEFAULT_AUTHOR),
        "status": item.get("status", const.DEFAULT_STATUS),
        "waiting_on": waiting_after,
        "priority": item.get("priority", const.DEFAULT_PRIORITY),
        "tags": item.get("tags", ""),
        "sort_order": item.get("sort_order", 0),
        "assigned_agent": assigned_agent,
        "created_at": item.get("created_at") or now,
        "updated_at": item.get("updated_at") or now,
        "completed_at": item.get("completed_at"),
        "source_board_kind": source_meta["kind"],
        "source_board_id": source_meta.get("board_id"),
        "source_board_name": source_meta.get("name", ""),
        "source_item_id": item.get("item_id"),
        "imported_at": now,
    }
    target_item_id = dao.create_item(record)

    for comment in item.get("comments") or []:
        dao.add_comment(
            target_item_id,
            comment.get("author", "human"),
            comment.get("body", ""),
            comment.get("created_at") or now,
            comment.get("source_comment_id"),
        )

    for event in item.get("events") or []:
        detail = dict(event.get("detail") or {})
        detail["imported_from_transfer"] = True
        detail["source_board_kind"] = source_meta["kind"]
        detail["source_board_name"] = source_meta.get("name", "")
        detail["source_item_id"] = item.get("item_id")
        event_type = event.get("event_type")
        if event_type not in const.EVENT_TYPES:
            event_type = "item_updated"
        dao.add_event(
            target_board_id,
            target_item_id,
            event_type,
            event.get("actor", "human"),
            json.dumps(detail, ensure_ascii=False),
            event.get("created_at") or now,
        )

    board_proc._record_event(
        target_board_id,
        target_item_id,
        "item_transferred",
        actor,
        {
            "mode": mode,
            "batch_id": batch_id,
            "source": source_meta,
            "source_item_id": item.get("item_id"),
            "waiting_on_before": waiting_before,
            "waiting_on_after": waiting_after,
            "downgraded": downgraded,
        },
        now,
    )
    if downgraded:
        board_proc._record_event(
            target_board_id,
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
    return {
        "source_item_id": item.get("item_id"),
        "target_item_id": target_item_id,
        "title": item.get("title", ""),
        "waiting_on_before": waiting_before,
        "waiting_on_after": waiting_after,
        "downgraded": downgraded,
    }


def _import_to_harness(target: dict, item: dict, source_meta: dict,
                       actor: str, mode: str, batch_id: str, now: str,
                       has_any_ai: bool, identities: set[str]) -> dict:
    from features.deepseek_harness.modules.harness_board.process import (
        processHarnessBoard as harness_process,
    )
    waiting_before = item.get("waiting_on", "none")
    assigned_agent = item.get("assigned_agent") or ""
    downgraded = _should_downgrade(waiting_before, assigned_agent, has_any_ai, identities)
    results = harness_process.import_items_from_transfer(
        [item],
        source_meta=source_meta,
        target_descriptor=target,
        mode=mode,
        actor=actor,
        now=now,
        batch_id=batch_id,
        downgrade_waiting=downgraded,
    )
    result = results[0]
    result["source_item_id"] = item.get("item_id")
    return result


def transfer_items(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanTransferError("请求体必须是 JSON 对象")
    source = _resolve_source(payload)
    target = _resolve_target(payload)
    if _same_board(source, target):
        raise KanbanTransferError("源看板与目标看板不能相同")
    item_ids = _item_ids(payload.get("item_ids"))
    mode = payload.get("mode") or "copy"
    if mode not in const.TRANSFER_MODES:
        raise KanbanTransferError("mode 必须是 copy 或 move")
    actor_board_id = source.get("board_id") if source["kind"] == "kanban" else None
    try:
        actor = board_proc.validate_actor(actor_board_id, payload.get("actor"), "human")
    except board_proc.KanbanValidationError as exc:
        raise KanbanTransferError(str(exc))

    # Export / validate all source items before any writes.
    if source["kind"] == "kanban":
        items = _export_kanban_items(source, item_ids)
    else:
        from features.deepseek_harness.modules.harness_board.process import (
            processHarnessBoard as harness_process,
        )
        items = harness_process.export_items(item_ids)

    has_any_ai, identities = _target_ai_info(target)
    batch_id = uuid.uuid4().hex
    now = _now()
    source_meta = {
        "kind": source["kind"],
        "board_id": source.get("board_id"),
        "name": source.get("name", ""),
    }
    target_meta = {
        "kind": target["kind"],
        "board_id": target.get("board_id"),
        "name": target.get("name", ""),
    }

    results = []
    transfer_ids = []
    for item in items:
        if target["kind"] == "kanban":
            result = _import_to_kanban(
                target, item, source_meta, actor, mode, batch_id, now,
                has_any_ai, identities,
            )
        else:
            result = _import_to_harness(
                target, item, source_meta, actor, mode, batch_id, now,
                has_any_ai, identities,
            )
        results.append(result)
        transfer_id = dao.add_transfer({
            "batch_id": batch_id,
            "source_board_kind": source["kind"],
            "source_board_id": source.get("board_id"),
            "source_board_name": source.get("name", ""),
            "target_board_kind": target["kind"],
            "target_board_id": target.get("board_id"),
            "target_board_name": target.get("name", ""),
            "mode": mode,
            "source_item_id": result.get("source_item_id"),
            "target_item_id": result.get("target_item_id"),
            "item_title": result.get("title", ""),
            "waiting_on_before": result.get("waiting_on_before", "none"),
            "waiting_on_after": result.get("waiting_on_after", "none"),
            "detail": json.dumps({
                "downgraded": bool(result.get("downgraded")),
                "source_board": source_meta,
                "target_board": target_meta,
            }, ensure_ascii=False),
            "actor": actor,
            "created_at": now,
        })
        transfer_ids.append(transfer_id)
        result["transfer_id"] = transfer_id

    if mode == "move":
        if source["kind"] == "kanban":
            source_board_id = source["board_id"]
            for result in results:
                source_item_id = result.get("source_item_id")
                board_proc._record_event(
                    source_board_id,
                    source_item_id,
                    "item_transferred",
                    actor,
                    {
                        "mode": "move",
                        "batch_id": batch_id,
                        "target": target_meta,
                        "target_item_id": result.get("target_item_id"),
                    },
                    now,
                )
                dao.hide_item_for_transfer(
                    source_item_id, now, target["kind"], target.get("board_id")
                )
        else:
            from features.deepseek_harness.modules.harness_board.process import (
                processHarnessBoard as harness_process,
            )
            harness_process.remove_items_for_transfer(item_ids)

    downgraded_count = sum(1 for r in results if r.get("downgraded"))
    return {
        "batch_id": batch_id,
        "mode": mode,
        "source": source,
        "target": target,
        "count": len(results),
        "downgraded_count": downgraded_count,
        "transfer_ids": transfer_ids,
        "items": results,
    }


def _normalize_transfer(row: dict) -> dict:
    detail = row.get("DETAIL") or "{}"
    try:
        detail_value = json.loads(detail)
    except (TypeError, ValueError):
        detail_value = {"raw": detail}
    return {
        "transfer_id": row.get("TRANSFER_ID"),
        "batch_id": row.get("BATCH_ID"),
        "source_board_kind": row.get("SOURCE_BOARD_KIND"),
        "source_board_id": row.get("SOURCE_BOARD_ID"),
        "source_board_name": row.get("SOURCE_BOARD_NAME", ""),
        "target_board_kind": row.get("TARGET_BOARD_KIND"),
        "target_board_id": row.get("TARGET_BOARD_ID"),
        "target_board_name": row.get("TARGET_BOARD_NAME", ""),
        "mode": row.get("MODE"),
        "source_item_id": row.get("SOURCE_ITEM_ID"),
        "target_item_id": row.get("TARGET_ITEM_ID"),
        "item_title": row.get("ITEM_TITLE", ""),
        "waiting_on_before": row.get("WAITING_ON_BEFORE", ""),
        "waiting_on_after": row.get("WAITING_ON_AFTER", ""),
        "detail": detail_value,
        "actor": row.get("ACTOR", "human"),
        "created_at": row.get("CREATED_AT"),
    }


def list_transfers(plan_id=None, module_id=None, board_kind=None, board_id=None,
                   limit=100) -> dict:
    try:
        limit_int = int(limit) if limit not in (None, "") else 100
    except (TypeError, ValueError):
        raise KanbanTransferError("limit 必须是整数")
    if limit_int <= 0 or limit_int > 500:
        raise KanbanTransferError("limit 必须在 1-500 之间")
    resolved_kind = board_kind
    resolved_id = board_id
    if not resolved_kind and plan_id not in (None, "") and module_id not in (None, ""):
        row = board_proc.ensure_board_record(plan_id, module_id)
        resolved_kind = "kanban"
        resolved_id = row["BOARD_ID"]
    if resolved_kind and resolved_kind not in const.BOARD_KINDS:
        raise KanbanTransferError("board_kind 必须是 kanban 或 harness_board")
    rows = dao.list_transfers(resolved_kind, resolved_id, limit_int)
    return {
        "transfers": [_normalize_transfer(row) for row in rows],
        "count": len(rows),
    }
