# coding=utf-8
"""Read-only knowledge base and feature planning helpers.

This module deliberately does not execute the scaffold. The planner returns a
reviewable plan; creating files remains an explicit action for a developer.
"""

import re
from pathlib import Path

from ytla_plan import config

from ..const.constHarnessDocs import DOCS_DIR, DOCUMENT_BY_ID, HARNESS_DOCUMENTS

NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
FORBIDDEN_FEATURE_NAMES = {"core", "classic"}


def _public_metadata(document: dict) -> dict:
    return {
        "id": document["id"],
        "order": document["order"],
        "category": document["category"],
        "title": document["title"],
        "summary": document["summary"],
        "reading_minutes": document["reading_minutes"],
    }


def list_documents() -> dict:
    """Return the ordered document manifest without Markdown bodies."""
    documents = [_public_metadata(document) for document in HARNESS_DOCUMENTS]
    documents.sort(key=lambda item: item["order"])

    categories = []
    for document in documents:
        if document["category"] not in categories:
            categories.append(document["category"])

    return {
        "success": True,
        "documents": documents,
        "categories": categories,
        "count": len(documents),
    }


def get_document(document_id: str) -> dict | None:
    """Read one Markdown document through the manifest whitelist."""
    document = DOCUMENT_BY_ID.get(document_id)
    if not document:
        return None

    file_path = DOCS_DIR / document["file"]
    if not file_path.is_file():
        return None

    content = file_path.read_text(encoding="utf-8")
    data = _public_metadata(document)
    data["content"] = content
    data["char_count"] = len(content)
    return data


def _require_name(value, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label} 必须是字符串")
    name = value.strip()
    if not NAME_PATTERN.fullmatch(name):
        raise ValueError(
            f"{label} 只能包含小写字母、数字和下划线，并且必须以小写字母开头（最长 48 个字符）"
        )
    return name


def _display_name(value, fallback: str, label: str) -> str:
    if value is None or value == "":
        return fallback
    if not isinstance(value, str):
        raise ValueError(f"{label} 必须是字符串")
    cleaned = " ".join(value.split()).strip()
    if not cleaned:
        return fallback
    if len(cleaned) > 80:
        raise ValueError(f"{label} 不能超过 80 个字符")
    return cleaned


def _boolean(value, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{label} 必须是布尔值")
    return value


def _find_module_conflicts(feature_name: str, module_subtype: str) -> list[str]:
    """Find same-named module subtypes inside the same feature on both stacks.

    Frontend registries use a (type, subtype) composite key, so different
    features may reuse a subtype name; uniqueness is scoped to the feature.
    """
    backend_features = Path(config.BACKEND_FOLDER) / "features"
    frontend_features = Path(config.FRONTEND_FOLDER) / "src" / "features"
    conflicts = []

    for root in (backend_features, frontend_features):
        if not root.exists():
            continue
        for match in root.glob(f"{feature_name}/modules/{module_subtype}"):
            if match.is_dir():
                conflicts.append(match.as_posix())

    return conflicts


def _relative(path: Path) -> str:
    return path.as_posix()


def _build_prd(feature_name: str, feature_display: str, module_subtype: str,
               module_display: str, need_card: bool, card_subtype: str,
               card_display: str, gen_backend: bool, gen_frontend: bool) -> str:
    card_section = ""
    if need_card:
        card_section = (
            f"\n## Card\n\n- subtype: `{card_subtype}`\n"
            f"- 显示名: {card_display}\n"
            "- Card 是全局能力，不隶属 Plan；需要单独设计数据范围。\n"
        )

    backend_note = "生成后端骨架" if gen_backend else "不生成后端骨架"
    frontend_note = "生成前端骨架" if gen_frontend else "不生成前端骨架"

    return f"""# PRD: {feature_name}/{module_subtype}

## 背景

{feature_display} 这条 feature 线的第一版包含 {module_display}。

## 用户场景

1. 用户从 Plan 仪表盘进入 {module_display}；
2. 用户完成核心操作后可以刷新并继续使用；
3. 失败时能看到明确的错误状态。

## 范围

- Feature: `{feature_name}`（{feature_display}）
- Module: `{module_subtype}`（{module_display}）
- 生成选项: {backend_note}，{frontend_note}
{card_section}
## 数据范围

请明确选择：

- 每个 Module 实例独立（plan_id + module_id）；
- 整个 Plan 共享（plan_id）；
- 全局共享；
- 只读静态数据。

## 数据模型

待填写：表、字段、主键、索引和删除策略。

## API 草案

待填写：查询、创建、更新、删除接口，以及归属校验。

## 前端

待填写：Main/Sub 内容、空态、加载态、错误态和窄屏表现。

## 验收

- [ ] Module 出现在添加列表；
- [ ] 可以在 Plan 中添加实例；
- [ ] 核心操作可完成；
- [ ] 刷新后数据持久化；
- [ ] 同类型多个实例数据隔离；
- [ ] 跨 Plan 数据隔离；
- [ ] 错误参数被拒绝；
- [ ] npm run type-check 通过；
- [ ] npm run build 通过。
"""


def build_plan(payload: dict) -> dict:
    """Build a reviewable scaffold/registration plan for a new Module."""
    if not isinstance(payload, dict):
        raise ValueError("请求体必须是 JSON 对象")

    feature_name = _require_name(payload.get("feature_name"), "feature_name")
    if feature_name in FORBIDDEN_FEATURE_NAMES:
        raise ValueError("feature_name 不能是 core 或 classic")

    module_subtype = _require_name(payload.get("module_subtype"), "module_subtype")
    feature_display = _display_name(
        payload.get("feature_display_name"), feature_name, "feature_display_name"
    )
    module_display = _display_name(
        payload.get("module_display_name"), module_subtype, "module_display_name"
    )

    gen_backend = _boolean(payload.get("gen_backend", True), "gen_backend")
    gen_frontend = _boolean(payload.get("gen_frontend", True), "gen_frontend")
    if not gen_backend and not gen_frontend:
        raise ValueError("gen_backend 和 gen_frontend 至少要有一个为 true")

    need_card = _boolean(payload.get("need_card", False), "need_card")
    card_subtype = ""
    card_display = ""
    if need_card:
        card_subtype = _require_name(payload.get("card_subtype"), "card_subtype")
        card_display = _display_name(
            payload.get("card_display_name"), card_subtype, "card_display_name"
        )

    backend_root = Path(config.BACKEND_FOLDER)
    frontend_root = Path(config.FRONTEND_FOLDER) / "src"
    backend_feature = backend_root / "features" / feature_name
    frontend_feature = frontend_root / "features" / feature_name

    backend_module = backend_feature / "modules" / module_subtype
    frontend_module = frontend_feature / "modules" / module_subtype
    backend_card = backend_feature / "cards" / card_subtype if need_card else None
    frontend_card = frontend_feature / "cards" / card_subtype if need_card else None

    feature_exists = backend_feature.exists() or frontend_feature.exists()
    conflicts = []
    warnings = []

    module_exists = backend_module.exists() or frontend_module.exists()
    if module_exists:
        conflicts.append(f"Module 目录已存在：{module_subtype}")
    else:
        module_conflicts = _find_module_conflicts(feature_name, module_subtype)
        if module_conflicts:
            conflicts.append(
                "当前 feature 下 module_subtype 已存在：" + "、".join(module_conflicts)
            )

    if need_card:
        if backend_card and backend_card.exists():
            conflicts.append(f"Card 目录已存在：{card_subtype}")
        if frontend_card and frontend_card.exists():
            conflicts.append(f"Card 目录已存在：{card_subtype}")
        if card_subtype == module_subtype:
            warnings.append("Card subtype 与 Module subtype 相同，建议区分以便排查")

    if feature_exists:
        warnings.append("feature 已存在；本次只会新增 Module，不会重建类型级文件")
    else:
        warnings.append("feature 尚不存在；生成后需要补齐 _type 级 locale 与 avatar")

    requests = [
        {
            "is_core": False,
            "type_name": feature_name,
            "structure": "modules",
            "sub_type_name": module_subtype,
            "gen_backend": gen_backend,
            "gen_frontend": gen_frontend,
        }
    ]
    if need_card:
        requests.append(
            {
                "is_core": False,
                "type_name": feature_name,
                "structure": "cards",
                "sub_type_name": card_subtype,
                "gen_backend": gen_backend,
                "gen_frontend": gen_frontend,
            }
        )

    registration = [
        f"确认 scaffold 已生成 {backend_module.as_posix()}/utils/settings.ini 且 AVAILABILITY=TRUE（并同步 _type 汇总）",
        f"填写 {frontend_feature.as_posix()}/modules/_type/locales/zh.json 的 type_name/type_description",
        f"填写 {frontend_feature.as_posix()}/modules/{module_subtype}/locales/zh.json 的 subtype_name/subtype_description",
        "确认 Blueprint 变量/名称为 {{type}}_{{subtype}} 形式，重启后端，刷新前端；确认后端启动日志出现新 Blueprint",
        "在 Plan → 添加模组中添加并验证 Module",
    ]
    if need_card:
        registration.append(
            f"Card 需要额外接线：{frontend_feature.as_posix()}/cards/_type/registries/registries.ts"
        )
        registration.append(
            "Card 后端需要继承 CardHandler，并实现 handle/parse_detail/soft_update"
        )

    result = {
        "success": True,
        "ready": not conflicts,
        "feature_name": feature_name,
        "feature_display_name": feature_display,
        "module_subtype": module_subtype,
        "module_display_name": module_display,
        "feature_exists": feature_exists,
        "conflicts": conflicts,
        "warnings": warnings,
        "scaffold_requests": requests,
        "paths": {
            "backend_feature": _relative(backend_feature),
            "frontend_feature": _relative(frontend_feature),
            "backend_module": _relative(backend_module),
            "frontend_module": _relative(frontend_module),
            "backend_card": _relative(backend_card) if backend_card else None,
            "frontend_card": _relative(frontend_card) if frontend_card else None,
        },
        "allowlist_file": _relative(backend_module / "utils" / "settings.ini"),
        "registration": registration,
        "prd_markdown": _build_prd(
            feature_name,
            feature_display,
            module_subtype,
            module_display,
            need_card,
            card_subtype,
            card_display,
            gen_backend,
            gen_frontend,
        ),
        "checklist": [
            "确认当前 feature 下 (type, subtype) 组合未重复",
            "确认数据范围是 plan 还是 plan + module",
            "确认 scaffold 只执行一次",
            "确认后端 utils/settings.ini 的 AVAILABILITY 符合预期",
            "确认前后端 type-check/build 通过",
            "确认同类型多实例与跨 Plan 数据隔离",
        ],
    }
    return result
