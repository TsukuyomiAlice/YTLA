# coding=utf-8
"""Read-only status observer for the Harness Board watcher.

This module only reads the watcher runtime files under
``{DATA_SOURCE_PATH}/deepseek_harness/harness_board/``:

* ``watcher_state.json`` (cursor, daily idea phase state, inflight recovery
  record, processed event history);
* ``watcher.log`` (optional log tail).

It never reads the board SQLite database, never writes any state/log/board
file, and never starts or stops the watcher. Remaining daily quota is computed
for display only; the watcher remains the source of truth for enforcement.
"""

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ytla_plan import config as ytla_config

from ..const import constWatcherMonitor as const


class WatcherMonitorValidationError(ValueError):
    """A request query parameter failed validation."""


_SECRET_PATTERNS = (
    (
        re.compile(
            r'(?i)\b(DEEPSEEK_API_KEY|HARNESS_[A-Z0-9_]*KEY)\s*[=:]\s*["\']?([^\s"\']+)'
        ),
        r'\1=***',
    ),
    (re.compile(r'\bsk-[A-Za-z0-9_-]{8,}\b'), 'sk-***'),
)


def _utc_now(now=None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def _parse_iso(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text[-1] in ("Z", "z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _int_or_none(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r'[+-]?\d+', text):
            try:
                return int(text)
            except ValueError:
                return None
    return None


def _non_negative_int(value, default: int = 0) -> int:
    parsed = _int_or_none(value)
    if parsed is None or parsed < 0:
        return default
    return parsed


def _string_or_none(value) -> str | None:
    if isinstance(value, str) and value.strip():
        return value
    return None


def _int_list(value) -> list[int]:
    if not isinstance(value, list):
        return []
    result = []
    seen = set()
    for entry in value:
        parsed = _int_or_none(entry)
        if parsed is None or parsed <= 0 or parsed in seen:
            continue
        seen.add(parsed)
        result.append(parsed)
    return result


def _redact_line(line: str) -> str:
    redacted = line
    for pattern, replacement in _SECRET_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def normalize_log_lines(value) -> int:
    """Normalize the optional log tail line count.

    ``None``/empty uses the default, negative or non-integer values are
    rejected, and values above the cap are clamped to ``MAX_LOG_TAIL_LINES``.
    """
    if value is None or value == "":
        return const.DEFAULT_LOG_TAIL_LINES
    if isinstance(value, bool):
        raise WatcherMonitorValidationError("log_lines 必须是非负整数")
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return const.DEFAULT_LOG_TAIL_LINES
        if not re.fullmatch(r'[+-]?\d+', text):
            raise WatcherMonitorValidationError("log_lines 必须是非负整数")
        lines = int(text)
    elif isinstance(value, int):
        lines = value
    else:
        raise WatcherMonitorValidationError("log_lines 必须是非负整数")
    if lines < 0:
        raise WatcherMonitorValidationError("log_lines 不能小于 0")
    return min(lines, const.MAX_LOG_TAIL_LINES)


def _summarize_inflight(raw, now_utc: datetime) -> dict | None:
    if not isinstance(raw, dict):
        return None
    event_ids = _int_list(raw.get("event_ids"))
    event_id = _int_or_none(raw.get("event_id"))
    if event_id is not None and event_id <= 0:
        event_id = None
    if event_id is None and event_ids:
        event_id = event_ids[-1]
    if event_id is not None and event_id not in event_ids:
        event_ids.append(event_id)
    started_at = _string_or_none(raw.get("started_at"))
    age_seconds = None
    started = _parse_iso(started_at)
    if started is not None:
        age_seconds = max(0, int((now_utc - started).total_seconds()))
    return {
        "run_id": _string_or_none(raw.get("run_id")),
        "pid": _int_or_none(raw.get("pid")),
        "event_id": event_id,
        "event_ids": event_ids,
        "item_id": _int_or_none(raw.get("item_id")),
        "action": _string_or_none(raw.get("action")),
        "started_at": started_at,
        "fingerprint": _string_or_none(raw.get("fingerprint")),
        "age_seconds": age_seconds,
    }


def _summarize_processed(raw) -> dict:
    if not isinstance(raw, list):
        return {"count": 0, "last_processed_at": None}
    entries = [entry for entry in raw if isinstance(entry, dict)]
    parsed_stamps = []
    raw_stamps = []
    for entry in entries:
        stamp = entry.get("processed_at")
        if not isinstance(stamp, str) or not stamp.strip():
            continue
        raw_stamps.append(stamp)
        parsed = _parse_iso(stamp)
        if parsed is not None:
            parsed_stamps.append((parsed, stamp))
    if parsed_stamps:
        last_stamp = max(parsed_stamps, key=lambda item: item[0])[1]
    elif raw_stamps:
        last_stamp = max(raw_stamps)
    else:
        last_stamp = None
    return {"count": len(entries), "last_processed_at": last_stamp}


def _read_log_tail(log_path: Path, limit: int) -> dict:
    payload = {
        "exists": False,
        "requested_lines": limit,
        "returned_lines": 0,
        "shortened_lines": 0,
        "max_lines": const.MAX_LOG_TAIL_LINES,
        "max_line_chars": const.MAX_LOG_LINE_CHARS,
        "lines": [],
    }
    try:
        exists = log_path.is_file()
    except OSError:
        exists = False
    if not exists:
        return payload
    payload["exists"] = True
    if limit <= 0:
        return payload

    try:
        with open(log_path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            read_size = min(size, const.MAX_LOG_READ_BYTES)
            if read_size > 0:
                handle.seek(size - read_size)
                raw_bytes = handle.read(read_size)
            else:
                raw_bytes = b""
    except OSError:
        return payload

    text = raw_bytes.decode("utf-8", errors="replace")
    lines = text.splitlines()
    if read_size < size and lines:
        # The first line may start in the middle of a UTF-8 character/line.
        lines = lines[1:]
    selected = lines[-limit:]
    out_lines = []
    shortened = 0
    for line in selected:
        cleaned = _redact_line(line.rstrip("\r"))
        if len(cleaned) > const.MAX_LOG_LINE_CHARS:
            cleaned = cleaned[: const.MAX_LOG_LINE_CHARS - 1] + "…"
            shortened += 1
        out_lines.append(cleaned)
    payload["returned_lines"] = len(out_lines)
    payload["shortened_lines"] = shortened
    payload["lines"] = out_lines
    return payload


def get_status(
    log_lines=None,
    *,
    now=None,
    data_source_path=None,
) -> dict:
    """Return a read-only watcher status snapshot."""
    limit = normalize_log_lines(log_lines)
    now_utc = _utc_now(now)
    shanghai = timezone(timedelta(hours=const.ASIA_SHANGHAI_OFFSET_HOURS))
    today = now_utc.astimezone(shanghai).strftime("%Y-%m-%d")

    base_path = (
        Path(data_source_path)
        if data_source_path is not None
        else Path(ytla_config.DATA_SOURCE_PATH)
    )
    watcher_dir = base_path.joinpath(*const.WATCHER_RELATIVE_DIR)
    state_path = watcher_dir / const.STATE_FILENAME
    log_path = watcher_dir / const.LOG_FILENAME

    exists = False
    parse_error = None
    state = {}
    try:
        if state_path.is_file():
            exists = True
            try:
                raw_state = json.loads(state_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError):
                parse_error = "watcher_state.json 无法读取或不是有效 JSON"
            else:
                if isinstance(raw_state, dict):
                    state = raw_state
                else:
                    parse_error = "watcher_state.json 内容不是 JSON 对象"
    except OSError:
        exists = False

    last_event_id = _int_or_none(state.get("last_event_id"))
    updated_at = _string_or_none(state.get("updated_at"))
    last_poll_at = _string_or_none(state.get("last_poll_at"))
    last_idea_date = _string_or_none(state.get("last_idea_date"))
    idea_status = _string_or_none(state.get("idea_status"))
    idea_count = _non_negative_int(state.get("idea_count"), 0)
    idea_item_ids = _int_list(state.get("idea_item_ids"))
    idea_attempt_at = _string_or_none(state.get("idea_attempt_at"))

    is_today = last_idea_date == today
    today_count = idea_count if is_today else 0
    remaining_quota = max(0, const.MAX_DAILY_IDEAS - today_count)
    if is_today:
        today_status = idea_status if idea_status in const.KNOWN_IDEA_STATUSES else "unknown"
    else:
        today_status = "not_started"

    return {
        "exists": exists,
        "parse_error": parse_error,
        "last_event_id": last_event_id,
        "updated_at": updated_at,
        "last_poll_at": last_poll_at,
        "last_idea_date": last_idea_date,
        "idea_status": idea_status,
        "idea_count": idea_count,
        "idea_item_ids": idea_item_ids,
        "idea_attempt_at": idea_attempt_at,
        "daily_idea": {
            "today": today,
            "timezone": const.ASIA_SHANGHAI_LABEL,
            "max_daily_quota": const.MAX_DAILY_IDEAS,
            "is_today": is_today,
            "today_status": today_status,
            "today_count": today_count,
            "remaining_quota": remaining_quota,
        },
        "inflight_event": _summarize_inflight(state.get("inflight_event"), now_utc),
        "processed_events": _summarize_processed(state.get("processed_events")),
        "log_tail": _read_log_tail(log_path, limit),
    }
