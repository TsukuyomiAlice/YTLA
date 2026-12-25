# coding=utf-8
"""Business logic for instantiable agile Kanban boards.

Each ``agile/kanban`` module instance (plan_id + module_id) owns one logical
board in the shared Kanban database. On first use the board must be initialized
with an immutable scope and an optional list of AI agents. AI providers/versions,
agents, prompts, triggers and permissions are managed from the board settings.
"""

import json
import re
from datetime import datetime, timezone

from core.classic.frame.database.func import sqliteConnector
from ..const import constKanban as const
from ..dao import daoKanbanBoard as dao
from . import processKanbanDiscovery as discovery


class KanbanValidationError(ValueError):
    """A request field failed validation."""


class KanbanNotFoundError(LookupError):
    """A board, item, agent or provider does not exist."""


class KanbanConflictError(ValueError):
    """A state transition or immutable setting conflicts with the request."""


_IDENTITY_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_.-]{0,63}$')
_PROVIDER_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_.-]{0,63}$')
_SECRET_LIKE_PATTERN = re.compile(r'(^|\s)(sk-|bearer\s)', re.IGNORECASE)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _text(value, label: str, max_length: int, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise KanbanValidationError(f"{label} 必须是字符串")
    text = value.strip()
    if required and not text:
        raise KanbanValidationError(f"{label} 不能为空")
    if len(text) > max_length:
        raise KanbanValidationError(f"{label} 不能超过 {max_length} 个字符")
    return text


def _long_text(value, label: str, max_length: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise KanbanValidationError(f"{label} 必须是字符串")
    if len(value) > max_length:
        raise KanbanValidationError(f"{label} 不能超过 {max_length} 个字符")
    return value


def _enum(value, label: str, allowed: list[str], default: str | None = None) -> str:
    if value is None or value == "":
        if default is None:
            raise KanbanValidationError(f"{label} 不能为空")
        return default
    if not isinstance(value, str) or value not in allowed:
        raise KanbanValidationError(f"{label} 必须是 {', '.join(allowed)} 之一")
    return value


def _boolean(value, label: str, default: bool = False) -> bool:
    if value is None:
        return default
    if not isinstance(value, bool):
        raise KanbanValidationError(f"{label} 必须是布尔值")
    return value


def _positive_int(value, label: str) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise KanbanValidationError(f"{label} 必须是整数")
    if number <= 0:
        raise KanbanValidationError(f"{label} 必须大于 0")
    return number


def _nonnegative_int(value, label: str, default: int, maximum: int | None = None) -> int:
    if value is None or value == "":
        return default
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise KanbanValidationError(f"{label} 必须是整数")
    if number < 0:
        raise KanbanValidationError(f"{label} 不能小于 0")
    if maximum is not None and number > maximum:
        raise KanbanValidationError(f"{label} 不能大于 {maximum}")
    return number


def _tags(value) -> str:
    if value is None:
        return ""
    raw = value
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, (list, tuple)):
        raise KanbanValidationError("tags 必须是字符串数组或逗号分隔字符串")
    parts = []
    seen = set()
    for part in raw:
        if not isinstance(part, str):
            raise KanbanValidationError("tags 中的每一项都必须是字符串")
        tag = part.strip()
        if not tag:
            continue
        if len(tag) > 32:
            raise KanbanValidationError("单个 tag 不能超过 32 个字符")
        if tag not in seen:
            seen.add(tag)
            parts.append(tag)
    if len(parts) > 20:
        raise KanbanValidationError("最多只能设置 20 个 tag")
    return ", ".join(parts)


def _version_list(value) -> list[str]:
    if value is None:
        return []
    raw = value
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, (list, tuple)):
        raise KanbanValidationError("versions 必须是字符串数组或逗号分隔字符串")
    versions = []
    seen = set()
    for part in raw:
        if not isinstance(part, str):
            raise KanbanValidationError("versions 中的每一项都必须是字符串")
        version = part.strip()
        if not version:
            continue
        if len(version) > 80:
            raise KanbanValidationError("单个版本不能超过 80 个字符")
        if version not in seen:
            seen.add(version)
            versions.append(version)
    if len(versions) > 50:
        raise KanbanValidationError("最多只能配置 50 个版本")
    return versions


def _identity(value, label: str = "identity") -> str:
    text = _text(value, label, 64, required=True)
    if not _IDENTITY_PATTERN.match(text):
        raise KanbanValidationError(
            f"{label} 必须以字母开头，且只能包含字母、数字、下划线、点和连字符"
        )
    if text in const.RESERVED_IDENTITIES:
        raise KanbanValidationError(f"{label} 不能使用保留标识：{text}")
    return text


def _flag_text(row: dict, key: str, default: str) -> str:
    value = row.get(key)
    if value is None:
        return default
    return str(value)


def _get_valid_plan(plan_id: int) -> dict | None:
    """Return an active, non-deleted Plan row, or None when unavailable."""
    rows = sqliteConnector.execute_cursor(
        "life_plan",
        "SELECT PLAN_ID, NAME, ACTIVE_FLAG, DELETE_FLAG FROM PLANS WHERE PLAN_ID = ?",
        (plan_id,),
    )
    if not rows:
        return None
    row = rows[0]
    if _flag_text(row, "DELETE_FLAG", "0") == "1":
        return None
    if _flag_text(row, "ACTIVE_FLAG", "1") != "1":
        return None
    return row


def _validate_module(plan_id: int, module_id: int) -> dict:
    plan_id = _positive_int(plan_id, "plan_id")
    module_id = _positive_int(module_id, "module_id")
    plan = _get_valid_plan(plan_id)
    if not plan:
        raise KanbanNotFoundError(f"Plan 不存在或已删除/停用：{plan_id}")
    rows = sqliteConnector.execute_cursor(
        "life_plan",
        """
        SELECT MODULE_ID, BELONG_PLAN_ID, NAME, MODULE_TYPE, MODULE_SUB_TYPE,
               ACTIVE_FLAG, DELETE_FLAG
        FROM MODULES
        WHERE MODULE_ID = ?
        """,
        (module_id,),
    )
    if not rows:
        raise KanbanNotFoundError(f"模组不存在：{module_id}")
    row = rows[0]
    if _flag_text(row, "DELETE_FLAG", "0") == "1":
        raise KanbanNotFoundError(f"模组不存在：{module_id}")
    if _flag_text(row, "ACTIVE_FLAG", "1") != "1":
        raise KanbanNotFoundError(f"模组已停用：{module_id}")
    if int(row.get("BELONG_PLAN_ID") or 0) != plan_id:
        raise KanbanValidationError("plan_id 与 module_id 的归属不一致")
    if row.get("MODULE_TYPE") != "agile" or row.get("MODULE_SUB_TYPE") != "kanban":
        raise KanbanValidationError("该模组不是 agile/kanban 看板实例")
    result = dict(row)
    result["PLAN_NAME"] = plan.get("NAME") or ""
    return result


def _seed_providers(board_id: int, now: str) -> None:
    for provider in const.DEFAULT_PROVIDERS:
        dao.create_provider(
            board_id,
            provider["name"],
            provider["display_name"],
            json.dumps(provider["versions"], ensure_ascii=False),
            now,
            now,
        )


def ensure_board_record(plan_id: int, module_id: int) -> dict:
    """Ensure the board row exists for this module instance and return it."""
    module = _validate_module(plan_id, module_id)
    existing = dao.get_board_by_module(plan_id, module_id)
    if existing:
        return existing
    now = _now()
    board_id = dao.create_board({
        "plan_id": int(plan_id),
        "module_id": int(module_id),
        "name": module.get("NAME") or const.DEFAULT_BOARD_NAME,
        "description": const.DEFAULT_BOARD_DESCRIPTION,
        "scope_type": "",
        "scope_feature": "",
        "scope_subtype": "",
        "scope_display": "",
        "initialized": 0,
        "created_at": now,
        "updated_at": now,
    })
    _seed_providers(board_id, now)
    return dao.get_board(board_id)


def _parse_versions(row: dict) -> list[str]:
    raw = row.get("VERSIONS") or "[]"
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        value = []
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item).strip()]


def _normalize_provider(row: dict) -> dict:
    return {
        "provider_id": row.get("PROVIDER_ID"),
        "board_id": row.get("BOARD_ID"),
        "name": row.get("NAME", ""),
        "display_name": row.get("DISPLAY_NAME", ""),
        "versions": _parse_versions(row),
        "created_at": row.get("CREATED_AT"),
        "updated_at": row.get("UPDATED_AT"),
    }


def _parse_permissions(row: dict) -> dict:
    raw = row.get("PERMISSIONS") or "{}"
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        value = {}
    return value if isinstance(value, dict) else {}


def _normalize_agent(row: dict) -> dict:
    permissions = _parse_permissions(row)
    instance_type = row.get("INSTANCE_TYPE", "api")
    return {
        "agent_id": row.get("AGENT_ID"),
        "board_id": row.get("BOARD_ID"),
        "name": row.get("NAME", ""),
        "identity": row.get("IDENTITY", ""),
        "provider": row.get("PROVIDER", ""),
        "version": row.get("VERSION", ""),
        "instance_type": instance_type,
        "prompt": row.get("PROMPT", ""),
        "trigger_mode": row.get("TRIGGER_MODE", "all_events"),
        "permissions": permissions,
        "can_execute_workspace": bool(
            instance_type == "harness" and permissions.get("workspace_execute")
        ),
        "requires_doing_approval": bool(
            instance_type == "harness" and permissions.get("requires_doing_approval", True)
        ),
        "credential_ref": row.get("CREDENTIAL_REF", ""),
        "enabled": bool(row.get("ENABLED", 0)),
        "is_default_responder": bool(row.get("IS_DEFAULT_RESPONDER", 0)),
        "created_at": row.get("CREATED_AT"),
        "updated_at": row.get("UPDATED_AT"),
    }


def _normalize_board(row: dict) -> dict:
    initialized = bool(row.get("INITIALIZED", 0))
    scope_type = row.get("SCOPE_TYPE", "")
    return {
        "board_id": row.get("BOARD_ID"),
        "plan_id": row.get("PLAN_ID"),
        "module_id": row.get("MODULE_ID"),
        "name": row.get("NAME", ""),
        "description": row.get("DESCRIPTION", ""),
        "initialized": initialized,
        "initialized_at": row.get("INITIALIZED_AT"),
        "scope_type": scope_type,
        "scope_feature": row.get("SCOPE_FEATURE", ""),
        "scope_subtype": row.get("SCOPE_SUBTYPE", ""),
        "scope_display": row.get("SCOPE_DISPLAY", "") if initialized else "",
        "scope": {
            "type": scope_type,
            "feature": row.get("SCOPE_FEATURE", ""),
            "subtype": row.get("SCOPE_SUBTYPE", ""),
            "display": row.get("SCOPE_DISPLAY", "") if initialized else "",
        },
        "created_at": row.get("CREATED_AT"),
        "updated_at": row.get("UPDATED_AT"),
    }


def _normalize_item(row: dict) -> dict:
    return {
        "item_id": row.get("ITEM_ID"),
        "board_id": row.get("BOARD_ID"),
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
        "transferred_out": bool(row.get("TRANSFERRED_OUT", 0)),
        "transferred_at": row.get("TRANSFERRED_AT"),
        "transferred_to_kind": row.get("TRANSFERRED_TO_KIND", ""),
        "transferred_to_id": row.get("TRANSFERRED_TO_ID"),
    }


def _normalize_comment(row: dict) -> dict:
    return {
        "comment_id": row.get("COMMENT_ID"),
        "item_id": row.get("ITEM_ID"),
        "author": row.get("AUTHOR", "human"),
        "body": row.get("BODY", ""),
        "created_at": row.get("CREATED_AT"),
        "source_comment_id": row.get("SOURCE_COMMENT_ID"),
    }


def _normalize_event(row: dict) -> dict:
    detail = row.get("DETAIL") or "{}"
    try:
        detail_value = json.loads(detail)
    except (TypeError, ValueError):
        detail_value = {"raw": detail}
    return {
        "event_id": row.get("EVENT_ID"),
        "board_id": row.get("BOARD_ID"),
        "item_id": row.get("ITEM_ID"),
        "event_type": row.get("EVENT_TYPE"),
        "actor": row.get("ACTOR"),
        "detail": detail_value,
        "created_at": row.get("CREATED_AT"),
    }


def _record_event(board_id: int, item_id: int, event_type: str, actor: str,
                  detail: dict | None = None, created_at: str | None = None) -> dict:
    if event_type not in const.EVENT_TYPES:
        raise KanbanValidationError(f"未知事件类型：{event_type}")
    now = created_at or _now()
    event_id = dao.add_event(
        board_id,
        item_id,
        event_type,
        actor,
        json.dumps(detail or {}, ensure_ascii=False),
        now,
    )
    return {
        "event_id": event_id,
        "board_id": board_id,
        "item_id": item_id,
        "event_type": event_type,
        "actor": actor,
        "detail": detail or {},
        "created_at": now,
    }


def _get_enabled_agents(board_id: int) -> list[dict]:
    return [
        _normalize_agent(row)
        for row in dao.list_agents(board_id)
        if bool(row.get("ENABLED", 0))
    ]


def _configured_agent_identities(board_id: int) -> list[str]:
    return [row.get("IDENTITY", "") for row in dao.list_agents(board_id)]


def validate_actor(board_id: int | None, value, default: str = "human") -> str:
    if value is None or value == "":
        return default
    if not isinstance(value, str):
        raise KanbanValidationError("actor 必须是字符串")
    text = value.strip()
    if text == "human":
        return text
    if not _IDENTITY_PATTERN.match(text):
        raise KanbanValidationError("actor 必须是 human 或已配置的 AI 身份")
    if board_id is None:
        raise KanbanValidationError(f"未知的 actor：{text}")
    agent = dao.get_agent_by_identity(board_id, text)
    if not agent:
        raise KanbanValidationError(f"未配置的 AI 身份：{text}")
    return text


def _extract_mentions(text: str, identities: list[str]) -> list[str]:
    if not text:
        return []
    found = []
    for identity in identities:
        if identity and f'@{identity}' in text:
            found.append(identity)
    return sorted(set(found))


def _validate_permissions(value, instance_type: str) -> dict:
    if value is None:
        collaboration = list(const.COLLABORATION_PERMISSIONS)
        workspace = instance_type == "harness"
    elif isinstance(value, dict):
        raw_collab = value.get("collaboration")
        if raw_collab is None:
            collaboration = list(const.COLLABORATION_PERMISSIONS)
        else:
            if not isinstance(raw_collab, (list, tuple)):
                raise KanbanValidationError("permissions.collaboration 必须是字符串数组")
            collaboration = []
            for item in raw_collab:
                if not isinstance(item, str) or item not in const.COLLABORATION_PERMISSIONS:
                    raise KanbanValidationError(
                        "permissions.collaboration 只能包含 "
                        + ", ".join(const.COLLABORATION_PERMISSIONS)
                    )
                if item not in collaboration:
                    collaboration.append(item)
        workspace = bool(value.get("workspace_execute", instance_type == "harness"))
    elif isinstance(value, (list, tuple)):
        collaboration = []
        for item in value:
            if not isinstance(item, str) or item not in const.COLLABORATION_PERMISSIONS:
                raise KanbanValidationError(
                    "permissions 只能包含 " + ", ".join(const.COLLABORATION_PERMISSIONS)
                )
            if item not in collaboration:
                collaboration.append(item)
        workspace = instance_type == "harness"
    else:
        raise KanbanValidationError("permissions 必须是对象或数组")

    if instance_type != "harness":
        workspace = False
    return {
        "collaboration": collaboration,
        "workspace_execute": workspace,
        "requires_doing_approval": instance_type == "harness",
    }


def _validate_agent_fields(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("AI 配置必须是 JSON 对象")
    name = _text(payload.get("name"), "name", 120, required=True)
    identity = _identity(payload.get("identity"))
    provider = _text(payload.get("provider"), "provider", 80, required=True)
    if not _PROVIDER_PATTERN.match(provider):
        raise KanbanValidationError(
            "provider 必须以字母开头，且只能包含字母、数字、下划线、点和连字符"
        )
    version = _text(payload.get("version"), "version", 80, required=True)
    instance_type = _enum(
        payload.get("instance_type"), "instance_type",
        const.INSTANCE_TYPE_KEYS, "api",
    )
    prompt = _long_text(payload.get("prompt"), "prompt", 20000)
    if not prompt:
        prompt = const.AI_DEFAULT_PROMPT
    trigger_mode = _enum(
        payload.get("trigger_mode"), "trigger_mode",
        const.TRIGGER_MODE_KEYS, "all_events",
    )
    permissions = _validate_permissions(payload.get("permissions"), instance_type)
    credential_ref = _text(
        payload.get("credential_ref"), "credential_ref", 200
    )
    if _SECRET_LIKE_PATTERN.search(credential_ref):
        raise KanbanValidationError("credential_ref 只能保存凭据引用，不能包含明文密钥")
    enabled = _boolean(payload.get("enabled"), "enabled", True)
    is_default = _boolean(
        payload.get("is_default_responder"), "is_default_responder", False
    )
    if is_default and not enabled:
        raise KanbanValidationError("默认响应 AI 必须处于启用状态")
    return {
        "name": name,
        "identity": identity,
        "provider": provider,
        "version": version,
        "instance_type": instance_type,
        "prompt": prompt,
        "trigger_mode": trigger_mode,
        "permissions": json.dumps(permissions, ensure_ascii=False),
        "credential_ref": credential_ref,
        "enabled": 1 if enabled else 0,
        "is_default_responder": 1 if is_default else 0,
    }


def _sync_provider_version(board_id: int, provider: str, version: str, now: str) -> None:
    row = dao.get_provider_by_name(board_id, provider)
    if not row:
        dao.create_provider(
            board_id,
            provider,
            provider,
            json.dumps([version], ensure_ascii=False),
            now,
            now,
        )
        return
    versions = _parse_versions(row)
    if version not in versions:
        versions.append(version)
        dao.update_provider(
            row["PROVIDER_ID"],
            row.get("DISPLAY_NAME") or provider,
            json.dumps(versions, ensure_ascii=False),
            now,
        )


def _summary(items: list[dict]) -> dict:
    by_status = {status: 0 for status in const.STATUS_KEYS}
    by_waiting = {waiting: 0 for waiting in const.WAITING_VALUES}
    ai_ideas = 0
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
        if item.get("kind") == "idea" and item.get("author") != "human":
            ai_ideas += 1
    return {
        "total": len(items),
        "open": open_count,
        "by_status": by_status,
        "by_waiting": by_waiting,
        "ai_ideas": ai_ideas,
    }


def get_options(refresh: bool = False) -> dict:
    return discovery.get_kanban_options(refresh=refresh)


def get_board_data(plan_id, module_id) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    initialized = bool(board_row.get("INITIALIZED", 0))
    items = []
    if initialized:
        items = [
            _normalize_item(row) for row in dao.list_items(board_id)
        ]
    agents = [
        _normalize_agent(row) for row in dao.list_agents(board_id)
    ]
    providers = [
        _normalize_provider(row) for row in dao.list_providers(board_id)
    ]
    return {
        "board": _normalize_board(board_row),
        "initialized": initialized,
        "scope": _normalize_board(board_row)["scope"],
        "lanes": const.LANES,
        "kinds": const.KINDS,
        "priorities": [
            {"key": p["key"], "title": p["title"]} for p in const.PRIORITIES
        ],
        "items": items,
        "summary": _summary(items),
        "ai_agents": agents,
        "ai_providers": providers,
        "generated_at": _now(),
    }


def initialize_board(plan_id, module_id, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    board_row = ensure_board_record(plan_id, module_id)
    if bool(board_row.get("INITIALIZED", 0)):
        raise KanbanConflictError("看板已完成初始化，范围设置不可再修改")
    board_id = board_row["BOARD_ID"]

    name = _text(payload.get("name"), "name", 120, required=True)
    description = _long_text(payload.get("description"), "description", 4000)

    scope_type = payload.get("scope_type")
    scope_feature = payload.get("scope_feature") or ""
    scope_subtype = payload.get("scope_subtype") or ""
    try:
        scope = discovery.validate_scope(scope_type, scope_feature, scope_subtype)
    except discovery.KanbanDiscoveryError as exc:
        raise KanbanValidationError(str(exc))

    # Validate providers / agents upfront before writing anything.
    providers_payload = payload.get("ai_providers")
    providers_to_write = []
    if providers_payload is not None:
        if not isinstance(providers_payload, list):
            raise KanbanValidationError("ai_providers 必须是数组")
        for provider_payload in providers_payload:
            if not isinstance(provider_payload, dict):
                raise KanbanValidationError("ai_providers 中的每一项都必须是对象")
            p_name = _text(provider_payload.get("name"), "provider.name", 80, required=True)
            if not _PROVIDER_PATTERN.match(p_name):
                raise KanbanValidationError(
                    "provider.name 必须以字母开头，且只能包含字母、数字、下划线、点和连字符"
                )
            p_display = _text(
                provider_payload.get("display_name"), "provider.display_name", 120
            ) or p_name
            p_versions = _version_list(provider_payload.get("versions"))
            providers_to_write.append((p_name, p_display, p_versions))

    agents_payload = payload.get("ai_agents")
    agents_to_write = []
    seen_identities = set()
    if agents_payload is not None:
        if not isinstance(agents_payload, list):
            raise KanbanValidationError("ai_agents 必须是数组")
        for agent_payload in agents_payload:
            fields = _validate_agent_fields(agent_payload)
            if fields["identity"] in seen_identities:
                raise KanbanValidationError(
                    f"AI 身份重复：{fields['identity']}"
                )
            seen_identities.add(fields["identity"])
            agents_to_write.append(fields)

    default_count = sum(1 for fields in agents_to_write if fields["is_default_responder"])
    if default_count > 1:
        raise KanbanValidationError("只能指定一个默认响应 AI")

    now = _now()
    # Merge/overwrite providers supplied during initialization (when user
    # supplied a provider catalog, replace seeded rows with same name).
    for p_name, p_display, p_versions in providers_to_write:
        existing = dao.get_provider_by_name(board_id, p_name)
        versions_json = json.dumps(p_versions, ensure_ascii=False)
        if existing:
            dao.update_provider(existing["PROVIDER_ID"], p_display, versions_json, now)
        else:
            dao.create_provider(board_id, p_name, p_display, versions_json, now, now)

    dao.update_board(board_id, {
        **scope,
        "name": name,
        "description": description,
        "initialized": 1,
        "initialized_at": now,
    }, now)

    for fields in agents_to_write:
        _sync_provider_version(board_id, fields["provider"], fields["version"], now)
        record = {
            **fields,
            "created_at": now,
            "updated_at": now,
        }
        if fields["is_default_responder"]:
            dao.clear_default_responder(board_id)
        agent_id = dao.create_agent(board_id, record)
        if fields["is_default_responder"]:
            dao.update_agent(agent_id, {"is_default_responder": 1}, now)

    return get_board_data(plan_id, module_id)


def update_board_settings(plan_id, module_id, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    for forbidden in ("scope_type", "scope_feature", "scope_subtype", "scope_display", "scope"):
        if forbidden in payload:
            raise KanbanConflictError("看板范围在初始化后不可再修改")
    fields = {}
    if "name" in payload:
        fields["name"] = _text(payload.get("name"), "name", 120, required=True)
    if "description" in payload:
        fields["description"] = _long_text(payload.get("description"), "description", 4000)
    if not fields:
        raise KanbanValidationError("没有可更新的字段")
    now = _now()
    dao.update_board(board_id, fields, now)
    return get_board_data(plan_id, module_id)


# ---------------------------------------------------------------------------
# AI providers
# ---------------------------------------------------------------------------

def list_providers(plan_id, module_id) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    return {
        "providers": [
            _normalize_provider(row)
            for row in dao.list_providers(board_row["BOARD_ID"])
        ],
        "suggested_providers": const.DEFAULT_PROVIDERS,
    }


def create_provider(plan_id, module_id, payload: dict) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    name = _text(payload.get("name"), "name", 80, required=True)
    if not _PROVIDER_PATTERN.match(name):
        raise KanbanValidationError(
            "name 必须以字母开头，且只能包含字母、数字、下划线、点和连字符"
        )
    if dao.get_provider_by_name(board_row["BOARD_ID"], name):
        raise KanbanConflictError(f"供应商已存在：{name}")
    display_name = _text(payload.get("display_name"), "display_name", 120) or name
    versions = _version_list(payload.get("versions"))
    now = _now()
    provider_id = dao.create_provider(
        board_row["BOARD_ID"], name, display_name,
        json.dumps(versions, ensure_ascii=False), now, now,
    )
    return _normalize_provider(dao.get_provider(board_row["BOARD_ID"], provider_id))


def update_provider(plan_id, module_id, provider_id, payload: dict) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    provider_id = _positive_int(provider_id, "provider_id")
    existing = dao.get_provider(board_id, provider_id)
    if not existing:
        raise KanbanNotFoundError(f"供应商不存在：{provider_id}")
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    display_name = existing.get("DISPLAY_NAME") or existing.get("NAME")
    if "display_name" in payload:
        display_name = _text(payload.get("display_name"), "display_name", 120, required=True)
    versions = _parse_versions(existing)
    if "versions" in payload:
        versions = _version_list(payload.get("versions"))
    now = _now()
    dao.update_provider(
        provider_id, display_name, json.dumps(versions, ensure_ascii=False), now
    )
    return _normalize_provider(dao.get_provider(board_id, provider_id))


def delete_provider(plan_id, module_id, provider_id) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    provider_id = _positive_int(provider_id, "provider_id")
    existing = dao.get_provider(board_id, provider_id)
    if not existing:
        raise KanbanNotFoundError(f"供应商不存在：{provider_id}")
    for row in dao.list_agents(board_id):
        if row.get("PROVIDER") == existing.get("NAME"):
            raise KanbanConflictError(
                f"供应商 {existing.get('NAME')} 仍被 AI 实例 {row.get('IDENTITY')} 使用"
            )
    dao.delete_provider(provider_id)
    return {"provider_id": provider_id}


# ---------------------------------------------------------------------------
# AI agents
# ---------------------------------------------------------------------------

def list_agents(plan_id, module_id) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    return {
        "agents": [
            _normalize_agent(row) for row in dao.list_agents(board_id)
        ],
        "providers": [
            _normalize_provider(row) for row in dao.list_providers(board_id)
        ],
        "trigger_modes": const.TRIGGER_MODES,
        "instance_types": const.INSTANCE_TYPES,
    }


def _check_identity_unique(board_id: int, identity: str, exclude_agent_id=None) -> None:
    existing = dao.get_agent_by_identity(board_id, identity)
    if existing and existing.get("AGENT_ID") != exclude_agent_id:
        raise KanbanConflictError(f"AI 身份已存在：{identity}")


def create_agent(plan_id, module_id, payload: dict) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    fields = _validate_agent_fields(payload)
    _check_identity_unique(board_id, fields["identity"])
    now = _now()
    _sync_provider_version(board_id, fields["provider"], fields["version"], now)
    if fields["is_default_responder"]:
        dao.clear_default_responder(board_id)
    agent_id = dao.create_agent(board_id, {
        **fields,
        "created_at": now,
        "updated_at": now,
    })
    return _normalize_agent(dao.get_agent(board_id, agent_id))


def update_agent(plan_id, module_id, agent_id, payload: dict) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    agent_id = _positive_int(agent_id, "agent_id")
    existing = dao.get_agent(board_id, agent_id)
    if not existing:
        raise KanbanNotFoundError(f"AI 实例不存在：{agent_id}")
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")

    # Merge with current values and run the same validation as creation.
    merged = {
        "name": existing.get("NAME"),
        "identity": existing.get("IDENTITY"),
        "provider": existing.get("PROVIDER"),
        "version": existing.get("VERSION"),
        "instance_type": existing.get("INSTANCE_TYPE"),
        "prompt": existing.get("PROMPT"),
        "trigger_mode": existing.get("TRIGGER_MODE"),
        "permissions": _parse_permissions(existing),
        "credential_ref": existing.get("CREDENTIAL_REF"),
        "enabled": bool(existing.get("ENABLED", 0)),
        "is_default_responder": bool(existing.get("IS_DEFAULT_RESPONDER", 0)),
    }
    for key in (
        "name", "identity", "provider", "version", "instance_type", "prompt",
        "trigger_mode", "permissions", "credential_ref", "enabled",
        "is_default_responder",
    ):
        if key in payload:
            merged[key] = payload[key]
    fields = _validate_agent_fields(merged)
    _check_identity_unique(board_id, fields["identity"], exclude_agent_id=agent_id)
    now = _now()
    _sync_provider_version(board_id, fields["provider"], fields["version"], now)
    if fields["is_default_responder"]:
        dao.clear_default_responder(board_id, except_agent_id=agent_id)
    dao.update_agent(agent_id, fields, now)
    return _normalize_agent(dao.get_agent(board_id, agent_id))


def delete_agent(plan_id, module_id, agent_id) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    agent_id = _positive_int(agent_id, "agent_id")
    existing = dao.get_agent(board_id, agent_id)
    if not existing:
        raise KanbanNotFoundError(f"AI 实例不存在：{agent_id}")
    dao.delete_agent(agent_id)
    return {"agent_id": agent_id}


# ---------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------

def _require_initialized(plan_id, module_id) -> tuple[dict, dict]:
    board_row = ensure_board_record(plan_id, module_id)
    if not bool(board_row.get("INITIALIZED", 0)):
        raise KanbanConflictError("看板尚未初始化，请先完成首次设置")
    return board_row, _normalize_board(board_row)


def _require_active_item(board_row: dict, item_id) -> dict:
    item_id = _positive_int(item_id, "item_id")
    row = dao.get_item(item_id)
    if not row or row.get("BOARD_ID") != board_row["BOARD_ID"] or bool(row.get("TRANSFERRED_OUT", 0)):
        raise KanbanNotFoundError(f"看板条目不存在：{item_id}")
    return row


def _item_with_comments_and_events(board_row: dict, item_id: int) -> dict:
    row = _require_active_item(board_row, item_id)
    item = _normalize_item(row)
    item["comments"] = [
        _normalize_comment(comment) for comment in dao.list_comments(item_id)
    ]
    item["comment_count"] = len(item["comments"])
    item["events"] = [
        _normalize_event(event)
        for event in dao.list_events_for_item(board_row["BOARD_ID"], item_id)
    ]
    return item


def get_item(plan_id, module_id, item_id) -> dict:
    board_row, _ = _require_initialized(plan_id, module_id)
    item_id = _positive_int(item_id, "item_id")
    return _item_with_comments_and_events(board_row, item_id)


def create_item(plan_id, module_id, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    actor = validate_actor(board_id, payload.get("author"), "human")

    title = _text(payload.get("title"), "title", 160, required=True)
    body = _long_text(payload.get("body"), "body", 40000)
    kind = _enum(payload.get("kind"), "kind", const.KIND_KEYS, const.DEFAULT_KIND)
    priority = _enum(
        payload.get("priority"), "priority", const.PRIORITY_KEYS, const.DEFAULT_PRIORITY
    )
    tags = _tags(payload.get("tags"))
    needs_response = _boolean(payload.get("needs_response"), "needs_response", True)
    assigned_agent = _text(payload.get("assigned_agent"), "assigned_agent", 64)
    if assigned_agent:
        agent = dao.get_agent_by_identity(board_id, assigned_agent)
        if not agent:
            raise KanbanValidationError(f"未配置的 AI 身份：{assigned_agent}")
        if not bool(agent.get("ENABLED", 0)):
            raise KanbanValidationError(f"AI 实例已停用：{assigned_agent}")

    has_ai = bool(_get_enabled_agents(board_id))
    waiting_on = "agent" if (needs_response and has_ai) else "none"
    if assigned_agent and needs_response and has_ai:
        waiting_on = "agent"

    now = _now()
    record = {
        "board_id": board_id,
        "title": title,
        "body": body,
        "kind": kind,
        "author": actor,
        "status": const.DEFAULT_STATUS,
        "waiting_on": waiting_on,
        "priority": priority,
        "tags": tags,
        "sort_order": dao.next_sort_order(board_id, const.DEFAULT_STATUS),
        "assigned_agent": assigned_agent,
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
    }
    item_id = dao.create_item(record)
    detail = {
        "title": title,
        "kind": kind,
        "status": const.DEFAULT_STATUS,
        "waiting_on": waiting_on,
    }
    if assigned_agent:
        detail["assigned_agent"] = assigned_agent
    _record_event(board_id, item_id, "item_created", actor, detail, now)
    return _item_with_comments_and_events(board_row, item_id)


def update_item(plan_id, module_id, item_id, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    item_id = _positive_int(item_id, "item_id")
    current = _require_active_item(board_row, item_id)
    actor = validate_actor(board_id, payload.get("actor"), "human")
    if actor != "human":
        agent = dao.get_agent_by_identity(board_id, actor)
        _require_permission(agent, "move_item")

    updates = {}
    if "title" in payload:
        updates["title"] = _text(payload.get("title"), "title", 160, required=True)
    if "body" in payload:
        updates["body"] = _long_text(payload.get("body"), "body", 40000)
    if "kind" in payload:
        updates["kind"] = _enum(payload.get("kind"), "kind", const.KIND_KEYS)
    if "priority" in payload:
        updates["priority"] = _enum(payload.get("priority"), "priority", const.PRIORITY_KEYS)
    if "tags" in payload:
        updates["tags"] = _tags(payload.get("tags"))
    assigned_changed = False
    if "assigned_agent" in payload:
        assigned_agent = _text(payload.get("assigned_agent"), "assigned_agent", 64)
        if assigned_agent:
            agent = dao.get_agent_by_identity(board_id, assigned_agent)
            if not agent:
                raise KanbanValidationError(f"未配置的 AI 身份：{assigned_agent}")
        updates["assigned_agent"] = assigned_agent
        assigned_changed = assigned_agent != (current.get("ASSIGNED_AGENT") or "")
    if not updates:
        raise KanbanValidationError("没有可更新的字段")

    now = _now()
    dao.update_item(item_id, updates, now)
    _record_event(
        board_id, item_id, "item_updated", actor,
        {"fields": sorted(updates.keys())}, now,
    )
    if assigned_changed:
        _record_event(
            board_id, item_id, "item_assigned", actor,
            {"assigned_agent": updates.get("assigned_agent", "")}, now,
        )
        if updates.get("assigned_agent") and current.get("STATUS") != "done":
            dao.set_waiting_on(item_id, "agent", now)
    return _item_with_comments_and_events(board_row, item_id)


def _waiting_for_status(board_id: int, status: str) -> str:
    waiting = const.DEFAULT_WAITING_BY_STATUS[status]
    if waiting == "agent" and not _get_enabled_agents(board_id):
        return "none"
    return waiting


def move_item(plan_id, module_id, item_id, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    item_id = _positive_int(item_id, "item_id")
    current = _require_active_item(board_row, item_id)
    actor = validate_actor(board_id, payload.get("actor"), "human")
    if actor != "human":
        agent = dao.get_agent_by_identity(board_id, actor)
        _require_permission(agent, "move_item")
    status = _enum(payload.get("status"), "status", const.STATUS_KEYS)
    now = _now()
    waiting_on = _waiting_for_status(board_id, status)
    completed_at = now if status == "done" else None
    sort_order = dao.next_sort_order(board_id, status)
    dao.move_item(item_id, status, waiting_on, sort_order, now, completed_at)
    _record_event(
        board_id, item_id, "item_moved", actor,
        {
            "from_status": current.get("STATUS"),
            "to_status": status,
            "waiting_on": waiting_on,
        },
        now,
    )
    return _item_with_comments_and_events(board_row, item_id)


def add_comment(plan_id, module_id, item_id, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    item_id = _positive_int(item_id, "item_id")
    current = _require_active_item(board_row, item_id)
    actor = validate_actor(board_id, payload.get("author"), "human")
    if actor != "human":
        agent = dao.get_agent_by_identity(board_id, actor)
        _require_permission(agent, "comment")

    body = _text(payload.get("body"), "body", 20000, required=True)
    notify_agent = _boolean(payload.get("notify_agent"), "notify_agent", True)
    now = _now()
    comment_id = dao.add_comment(item_id, actor, body, now)
    identities = _configured_agent_identities(board_id)
    mentions = _extract_mentions(body, identities)

    if notify_agent and current.get("STATUS") != "done":
        has_ai = bool(_get_enabled_agents(board_id))
        if has_ai and current.get("WAITING_ON") != "agent":
            dao.set_waiting_on(item_id, "agent", now)
        else:
            dao.touch_item(item_id, now)
    else:
        dao.touch_item(item_id, now)

    _record_event(
        board_id, item_id, "comment_added", actor,
        {
            "comment_id": comment_id,
            "notify_agent": notify_agent,
            "status": current.get("STATUS"),
            "mentions": mentions,
        },
        now,
    )
    comment = {
        "comment_id": comment_id,
        "item_id": item_id,
        "author": actor,
        "body": body,
        "created_at": now,
        "source_comment_id": None,
    }
    return {"item": _item_with_comments_and_events(board_row, item_id), "comment": comment}


def get_events(plan_id, module_id, after_event_id=0, limit=100) -> dict:
    board_row = ensure_board_record(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    after = _nonnegative_int(after_event_id, "after", 0)
    limit = _nonnegative_int(limit, "limit", 100, 500)
    if not bool(board_row.get("INITIALIZED", 0)):
        return {
            "events": [],
            "cursor": after,
            "latest_event_id": 0,
            "has_more": False,
        }
    events = []
    if limit:
        events = [
            _normalize_event(row)
            for row in dao.list_events(board_id, after, limit)
        ]
    latest = dao.latest_event_id(board_id)
    last_id = events[-1]["event_id"] if events else after
    return {
        "events": events,
        "cursor": last_id,
        "latest_event_id": latest,
        "has_more": latest > last_id,
    }


# ---------------------------------------------------------------------------
# Board list / transfer targets
# ---------------------------------------------------------------------------

def list_boards(source_kind: str | None = None, source_board_id=None,
                plan_id=None, module_id=None) -> dict:
    boards = []
    current_plan = None
    current_module = None
    if plan_id not in (None, "") and module_id not in (None, ""):
        current_plan = _positive_int(plan_id, "plan_id")
        current_module = _positive_int(module_id, "module_id")

    for row in dao.list_boards():
        try:
            module = _validate_module(row.get("PLAN_ID"), row.get("MODULE_ID"))
        except (KanbanNotFoundError, KanbanValidationError):
            # Orphaned boards whose Plan/module was deleted or disabled must
            # not appear in board pickers or transfer targets.
            continue
        normalized = _normalize_board(row)
        board_id = row["BOARD_ID"]
        normalized.update({
            "kind": "kanban",
            "plan_name": module.get("PLAN_NAME", ""),
            "module_name": module.get("NAME", "") or "",
            "module_type": module.get("MODULE_TYPE", "") or "",
            "module_sub_type": module.get("MODULE_SUB_TYPE", "") or "",
            "item_count": dao.count_items(board_id),
            "is_source": bool(
                source_kind == "kanban" and source_board_id is not None
                and int(source_board_id) == int(board_id)
            ),
            "is_current_module": bool(
                current_plan is not None and current_module is not None
                and row.get("PLAN_ID") == current_plan
                and row.get("MODULE_ID") == current_module
            ),
            "ai_agents": [
                _normalize_agent(agent) for agent in dao.list_agents(board_id)
            ],
        })
        boards.append(normalized)

    harness_count = 0
    try:
        from features.deepseek_harness.modules.harness_board.dao import daoHarnessBoard
        harness_count = len(daoHarnessBoard.list_items())
    except Exception:
        harness_count = 0
    boards.append({
        "kind": "harness_board",
        "board_id": None,
        "plan_id": None,
        "module_id": None,
        "plan_name": "",
        "module_name": "",
        "module_type": "",
        "module_sub_type": "",
        "name": const.HARNESS_BOARD_NAME,
        "description": "全局 DeepSeek Harness 讨论板",
        "initialized": True,
        "initialized_at": None,
        "scope_type": "generic",
        "scope_feature": "",
        "scope_subtype": "",
        "scope_display": "全局",
        "scope": {
            "type": "generic",
            "feature": "",
            "subtype": "",
            "display": "全局",
        },
        "created_at": None,
        "updated_at": None,
        "item_count": harness_count,
        "is_source": source_kind == "harness_board",
        "is_current_module": False,
        "ai_agents": [
            {
                "identity": identity,
                "name": "DeepSeek Harness",
                "instance_type": "harness",
                "enabled": True,
            }
            for identity in const.HARNESS_BOARD_AGENT_IDENTITIES
        ],
    })
    return {
        "boards": boards,
        "current_board_id": next(
            (
                board["board_id"] for board in boards
                if board.get("kind") == "kanban" and board.get("is_current_module")
            ),
            None,
        ),
    }


# ---------------------------------------------------------------------------
# Agent collaboration API
# ---------------------------------------------------------------------------

def _get_agent_or_error(board_id: int, identity: str, *, require_enabled: bool = True) -> dict:
    text = _text(identity, "agent_identity", 64, required=True)
    row = dao.get_agent_by_identity(board_id, text)
    if not row:
        raise KanbanNotFoundError(f"AI 实例不存在：{text}")
    if require_enabled and not bool(row.get("ENABLED", 0)):
        raise KanbanConflictError(f"AI 实例已停用：{text}")
    return row


def _require_permission(agent_row: dict, permission: str) -> None:
    permissions = _parse_permissions(agent_row)
    collaboration = permissions.get("collaboration")
    if not isinstance(collaboration, list):
        collaboration = list(const.COLLABORATION_PERMISSIONS)
    if permission not in collaboration:
        raise KanbanConflictError(
            f"AI 实例 {agent_row.get('IDENTITY')} 没有权限：{permission}"
        )


def _eligible_agents_for_event(board_id: int, event: dict, agents: list[dict],
                               item: dict | None) -> list[dict]:
    if event.get("actor") != "human":
        return []
    detail = event.get("detail") or {}
    if detail.get("imported_from_transfer"):
        return []
    if event.get("event_type") in ("item_transferred", "waiting_downgraded"):
        return []
    matches = []
    for agent in agents:
        if not agent.get("enabled"):
            continue
        mode = agent.get("trigger_mode", "all_events")
        identity = agent.get("identity", "")
        if mode == "all_events":
            matched = True
        elif mode == "new_items":
            matched = event.get("event_type") == "item_created"
        else:  # mention_or_assign
            mentions = detail.get("mentions") or []
            assigned = (item or {}).get("assigned_agent") or ""
            matched = (
                identity in mentions
                or assigned == identity
                or detail.get("target_identity") == identity
            )
        if matched:
            matches.append(agent)
    if not matches:
        return []
    defaults = [agent for agent in matches if agent.get("is_default_responder")]
    return defaults if defaults else matches


def _annotate_events(board_id: int, events: list[dict], agents: list[dict],
                     agent_identity: str | None = None) -> list[dict]:
    item_cache = {}
    claims = {}
    result = []
    for event in events:
        item_id = event.get("item_id")
        if item_id not in item_cache:
            row = dao.get_item(item_id)
            item_cache[item_id] = _normalize_item(row) if row else None
        eligible = _eligible_agents_for_event(
            board_id, event, agents, item_cache.get(item_id)
        )
        eligible_identities = [agent["identity"] for agent in eligible]
        claim = dao.get_claim(board_id, event["event_id"])
        annotated = dict(event)
        annotated["eligible_agents"] = eligible_identities
        annotated["claimed_by"] = claim.get("AGENT_IDENTITY") if claim else None
        annotated["claim_status"] = claim.get("STATUS") if claim else None
        if agent_identity is not None:
            annotated["eligible_for_agent"] = agent_identity in eligible_identities
        result.append(annotated)
    return result


def get_agent_brief(plan_id, module_id, agent_identity: str | None = None) -> dict:
    board_row, board = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    agent = None
    if agent_identity:
        agent_row = _get_agent_or_error(board_id, agent_identity)
        agent = _normalize_agent(agent_row)

    raw_items = dao.list_items(board_id)
    items = [_normalize_item(row) for row in raw_items]
    summary = _summary(items)

    needs_response = [
        _item_with_comments_and_events(board_row, item["item_id"])
        for item in items
        if item["waiting_on"] == "agent" and item["status"] != "done"
    ]
    awaiting_human = [
        _item_with_comments_and_events(board_row, item["item_id"])
        for item in items
        if item["waiting_on"] == "human" and item["status"] != "done"
    ]
    if agent:
        my_ideas = [
            _item_with_comments_and_events(board_row, item["item_id"])
            for item in items
            if item["author"] == agent["identity"] and item["kind"] == "idea"
        ]
    else:
        my_ideas = [
            _item_with_comments_and_events(board_row, item["item_id"])
            for item in items
            if item["author"] != "human" and item["kind"] == "idea"
        ]

    priority_order = const.PRIORITY_WEIGHT
    for collection in (needs_response, awaiting_human):
        collection.sort(
            key=lambda entry: (
                -priority_order.get(entry.get("priority", "medium"), 0),
                entry.get("item_id", 0),
            )
        )
    my_ideas.sort(key=lambda entry: entry.get("item_id", 0))

    agents = [_normalize_agent(row) for row in dao.list_agents(board_id)]
    return {
        "board": board,
        "summary": summary,
        "lanes": const.LANES,
        "scope": board["scope"],
        "agent_identity": agent["identity"] if agent else None,
        "agent": agent,
        "agents": agents,
        "needs_response": needs_response,
        "awaiting_human": awaiting_human,
        "my_ideas": my_ideas,
        "human_identity": "human",
        "protocol_version": const.AGENT_PROTOCOL_VERSION,
        "generated_at": _now(),
    }


def get_agent_events(plan_id, module_id, after_event_id=0, limit=100,
                     agent_identity: str | None = None) -> dict:
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    if agent_identity:
        _get_agent_or_error(board_id, agent_identity)
    feed = get_events(plan_id, module_id, after_event_id, limit)
    agents = [_normalize_agent(row) for row in dao.list_agents(board_id)]
    feed["events"] = _annotate_events(
        board_id, feed["events"], agents, agent_identity
    )
    return feed


def claim_event(plan_id, module_id, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    identity = _text(payload.get("agent_identity"), "agent_identity", 64, required=True)
    agent_row = _get_agent_or_error(board_id, identity)
    _require_permission(agent_row, "respond")
    event_id = _positive_int(payload.get("event_id"), "event_id")
    event_row = dao.get_event(board_id, event_id)
    if not event_row:
        raise KanbanNotFoundError(f"看板事件不存在：{event_id}")

    event = _normalize_event(event_row)
    agents = [_normalize_agent(row) for row in dao.list_agents(board_id)]
    item_row = dao.get_item(event["item_id"])
    item = _normalize_item(item_row) if item_row else None
    eligible = _eligible_agents_for_event(board_id, event, agents, item)
    eligible_identities = [entry["identity"] for entry in eligible]
    if identity not in eligible_identities:
        raise KanbanConflictError("该 AI 的触发规则不匹配此事件")

    now = _now()
    result = dao.create_claim(board_id, event_id, identity, now)
    row = result["row"]
    claimed = bool(result["inserted"] or row.get("AGENT_IDENTITY") == identity)
    if claimed and row.get("AGENT_IDENTITY") == identity and row.get("STATUS") != "claimed":
        # Same agent previously claimed; keep existing claim record.
        pass
    return {
        "claimed": claimed,
        "claimed_by": row.get("AGENT_IDENTITY"),
        "event_id": event_id,
        "agent_identity": identity,
        "eligible_agents": eligible_identities,
        "claim_status": row.get("STATUS"),
    }


def _complete_claim_if_any(board_id: int, event_id, identity: str, now: str) -> None:
    if not event_id:
        return
    try:
        event_id_int = _positive_int(event_id, "event_id")
    except KanbanValidationError:
        return
    claim = dao.get_claim(board_id, event_id_int)
    if claim and claim.get("AGENT_IDENTITY") == identity:
        dao.update_claim_status(claim["CLAIM_ID"], "completed", now)


def agent_respond(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    plan_id = payload.get("plan_id")
    module_id = payload.get("module_id")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    identity = _text(payload.get("agent_identity"), "agent_identity", 64, required=True)
    agent_row = _get_agent_or_error(board_id, identity)
    _require_permission(agent_row, "respond")
    item_id = _positive_int(payload.get("item_id"), "item_id")
    current = _require_active_item(board_row, item_id)
    message = _text(payload.get("message"), "message", 20000, required=True)
    status = _enum(payload.get("status"), "status", const.STATUS_KEYS, "review")

    event_id = payload.get("event_id")
    if event_id not in (None, ""):
        event_id_int = _positive_int(event_id, "event_id")
        claim = dao.get_claim(board_id, event_id_int)
        if claim and claim.get("AGENT_IDENTITY") != identity:
            raise KanbanConflictError(
                f"该事件已由 {claim.get('AGENT_IDENTITY')} 响应"
            )
        if not claim:
            event_row = dao.get_event(board_id, event_id_int)
            if not event_row:
                raise KanbanNotFoundError(f"看板事件不存在：{event_id_int}")
            dao.create_claim(board_id, event_id_int, identity, _now())

    now = _now()
    comment_id = dao.add_comment(item_id, identity, message, now)
    waiting_on = _waiting_for_status(board_id, status)
    completion = now if status == "done" else None
    dao.move_item(
        item_id, status, waiting_on, dao.next_sort_order(board_id, status),
        now, completion,
    )
    identities = _configured_agent_identities(board_id)
    mentions = _extract_mentions(message, identities)
    _record_event(
        board_id, item_id, "comment_added", identity,
        {"comment_id": comment_id, "status": status, "mentions": mentions},
        now,
    )
    _record_event(
        board_id, item_id, "item_moved", identity,
        {
            "from_status": current.get("STATUS"),
            "to_status": status,
            "waiting_on": waiting_on,
        },
        now,
    )
    _complete_claim_if_any(board_id, event_id, identity, now)
    return {
        "item": _item_with_comments_and_events(board_row, item_id),
        "comment": {
            "comment_id": comment_id,
            "item_id": item_id,
            "author": identity,
            "body": message,
            "created_at": now,
            "source_comment_id": None,
        },
    }


def agent_idea(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    plan_id = payload.get("plan_id")
    module_id = payload.get("module_id")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    identity = _text(payload.get("agent_identity"), "agent_identity", 64, required=True)
    agent_row = _get_agent_or_error(board_id, identity)
    _require_permission(agent_row, "create_idea")

    title = _text(payload.get("title"), "title", 160, required=True)
    body = _long_text(payload.get("body"), "body", 40000)
    priority = _enum(
        payload.get("priority"), "priority", const.PRIORITY_KEYS, const.DEFAULT_PRIORITY
    )
    tags = _tags(payload.get("tags"))
    now = _now()
    record = {
        "board_id": board_id,
        "title": title,
        "body": body,
        "kind": "idea",
        "author": identity,
        "status": "review",
        "waiting_on": "human",
        "priority": priority,
        "tags": tags,
        "sort_order": dao.next_sort_order(board_id, "review"),
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
    }
    item_id = dao.create_item(record)
    _record_event(
        board_id, item_id, "item_created", identity,
        {
            "title": title,
            "kind": "idea",
            "status": "review",
            "waiting_on": "human",
        },
        now,
    )
    return _item_with_comments_and_events(board_row, item_id)


def agent_comment(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    return add_comment(
        payload.get("plan_id"),
        payload.get("module_id"),
        payload.get("item_id"),
        {
            "author": payload.get("agent_identity"),
            "body": payload.get("body"),
            "notify_agent": payload.get("notify_agent", True),
        },
    )


def agent_move(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise KanbanValidationError("请求体必须是 JSON 对象")
    plan_id = payload.get("plan_id")
    module_id = payload.get("module_id")
    board_row, _ = _require_initialized(plan_id, module_id)
    board_id = board_row["BOARD_ID"]
    identity = _text(payload.get("agent_identity"), "agent_identity", 64, required=True)
    agent_row = _get_agent_or_error(board_id, identity)
    _require_permission(agent_row, "move_item")
    item_id = _positive_int(payload.get("item_id"), "item_id")
    current = _require_active_item(board_row, item_id)
    status = _enum(payload.get("status"), "status", const.STATUS_KEYS)
    now = _now()
    event_id = payload.get("event_id")
    if event_id not in (None, ""):
        event_id_int = _positive_int(event_id, "event_id")
        claim = dao.get_claim(board_id, event_id_int)
        if claim and claim.get("AGENT_IDENTITY") != identity:
            raise KanbanConflictError(
                f"该事件已由 {claim.get('AGENT_IDENTITY')} 响应"
            )
        if not claim:
            dao.create_claim(board_id, event_id_int, identity, now)
    waiting_on = _waiting_for_status(board_id, status)
    completion = now if status == "done" else None
    dao.move_item(
        item_id, status, waiting_on, dao.next_sort_order(board_id, status),
        now, completion,
    )
    _record_event(
        board_id, item_id, "item_moved", identity,
        {
            "from_status": current.get("STATUS"),
            "to_status": status,
            "waiting_on": waiting_on,
        },
        now,
    )
    _complete_claim_if_any(board_id, event_id, identity, now)
    return _item_with_comments_and_events(board_row, item_id)
