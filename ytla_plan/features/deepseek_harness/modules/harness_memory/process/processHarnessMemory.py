# coding=utf-8
"""Read and write the DeepSeek Harness handoff document.

The handoff is a plain Markdown file on purpose: a new DSH session can read it
with a normal file read, and a human can inspect or edit it in Git. The module
adds an API/UI around it and keeps automatic history snapshots on every save.
"""

import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from ..const import constHarnessMemory as const


class MemoryValidationError(ValueError):
    """The submitted handoff content is invalid."""


class MemoryNotFoundError(LookupError):
    """The requested memory file does not exist."""


def _now_iso(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    return current.isoformat(timespec="seconds").replace("+00:00", "Z")


def _file_updated_at(path: Path) -> str | None:
    if not path.is_file():
        return None
    return _now_iso(datetime.fromtimestamp(path.stat().st_mtime, timezone.utc))


def _ensure_directories() -> None:
    const.HANDOFF_DIR.mkdir(parents=True, exist_ok=True)
    const.HISTORY_DIR.mkdir(parents=True, exist_ok=True)


def _history_files() -> list[Path]:
    if not const.HISTORY_DIR.is_dir():
        return []
    return sorted(
        (path for path in const.HISTORY_DIR.glob("*.md") if path.is_file()),
        key=lambda path: path.name,
        reverse=True,
    )


def _handoff_metadata() -> dict:
    _ensure_directories()
    return {
        "path": const.HANDOFF_FILE.as_posix(),
        "history_dir": const.HISTORY_DIR.as_posix(),
        "updated_at": _file_updated_at(const.HANDOFF_FILE),
        "archive_count": len(_history_files()),
    }


def get_handoff() -> dict:
    _ensure_directories()
    if not const.HANDOFF_FILE.is_file():
        raise MemoryNotFoundError("HANDOFF.md 还不存在")
    content = const.HANDOFF_FILE.read_text(encoding="utf-8")
    return {
        "content": content,
        **_handoff_metadata(),
    }


def save_handoff(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise MemoryValidationError("请求体必须是 JSON 对象")

    content = payload.get("content")
    if not isinstance(content, str):
        raise MemoryValidationError("content 必须是字符串")
    if not content.strip():
        raise MemoryValidationError("记忆内容不能为空")
    if len(content) > const.MAX_CONTENT_CHARS:
        raise MemoryValidationError(
            f"记忆内容不能超过 {const.MAX_CONTENT_CHARS} 个字符"
        )

    _ensure_directories()
    previous = ""
    archived_name = None
    if const.HANDOFF_FILE.is_file():
        previous = const.HANDOFF_FILE.read_text(encoding="utf-8")

    if previous != content:
        if previous:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            archive_path = const.HISTORY_DIR / f"{stamp}.md"
            shutil.copy2(const.HANDOFF_FILE, archive_path)
            archived_name = archive_path.name

        temporary = const.HANDOFF_FILE.with_suffix(".md.tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, const.HANDOFF_FILE)

    return {
        "handoff": get_handoff(),
        "archived": archived_name,
    }


def list_history() -> dict:
    _ensure_directories()
    items = []
    for path in _history_files():
        items.append({
            "name": path.name,
            "size": path.stat().st_size,
            "updated_at": _file_updated_at(path),
        })
    return {
        "items": items,
        "count": len(items),
    }


def get_history(name: str) -> dict:
    _ensure_directories()
    if not isinstance(name, str) or not re.fullmatch(r"[0-9A-Za-z_.-]+\.md", name):
        raise MemoryValidationError("历史快照名称不合法")
    path = const.HISTORY_DIR / name
    if not path.is_file():
        raise MemoryNotFoundError("历史快照不存在")
    return {
        "name": name,
        "content": path.read_text(encoding="utf-8"),
        "updated_at": _file_updated_at(path),
    }


def get_protocol() -> dict:
    if not const.PROTOCOL_FILE.is_file():
        raise MemoryNotFoundError("记忆协议文件不存在")
    return {
        "title": "Harness Memory Protocol",
        "format": "markdown",
        "content": const.PROTOCOL_FILE.read_text(encoding="utf-8"),
    }
