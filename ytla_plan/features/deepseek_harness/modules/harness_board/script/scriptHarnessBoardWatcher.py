# coding=utf-8
"""Automatic Harness Board watcher.

The watcher is a deterministic event consumer. It reads the board's change
feed, decides whether a human update should produce a read-only reply or an
executed task, runs DSH headless for the thinking, and writes the result back
through the normal board API.

It also polls configured ``agile/kanban`` boards and runs the same reply /
execute flow on behalf of each board's enabled harness-type AI agents. Kanban
boards keep per-board event cursors and recovery state in the watcher state
file; pure API agents are left to the external API runner and are skipped here.

It also runs one daily idea phase (Asia/Shanghai, after 09:00): DSH reads the
repository in read-only mode and returns up to three structured ideas, which the
watcher validates and creates through the normal board API. The daily quota is
persisted in the watcher state so restarts cannot exceed three ideas per day.

Permission model:

* ordinary human updates -> DSH headless in read-only mode, reply only;
* human moves the card into the approval lane (default: "doing") -> DSH
  headless in workspace-write mode, execute the task;
* daily idea phase -> DSH headless in read-only mode, watcher creates idea cards.

The actual DSH process is deliberately kept separate from the watcher. This
script can be stopped and restarted without losing the board and the session is
always reconstructed from HANDOFF.md + the board item.
"""

import argparse
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
BACKEND_ROOT = SCRIPT_PATH.parents[5]
PROJECT_ROOT = SCRIPT_PATH.parents[6]
for root in (str(BACKEND_ROOT), str(PROJECT_ROOT)):
    if root not in sys.path:
        sys.path.insert(0, root)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

import ytla_plan.config as ytla_config
from features.deepseek_harness.modules.harness_board.const import constHarnessBoard as board_const

LOGGER = logging.getLogger('harness_board_watcher')

DEFAULT_API_BASE = 'http://127.0.0.1:5000'
DEFAULT_DSH_CLI = r'D:\DSH\resources\runtime\cli\bin\dsh.cmd'
DEFAULT_INTERVAL = 2.0
MAX_BATCH = 100
MAX_BOARD_MESSAGE = 19000
DEFAULT_REPLY_TIMEOUT = 300
DEFAULT_EXECUTE_TIMEOUT = 1800
DEFAULT_IDEA_TIMEOUT = 600
DEFAULT_IDEA_RETRY_SECONDS = 1800
DEFAULT_IDEA_HOUR = 9
DEFAULT_AUDIT_SYNC_INTERVAL = 60
AUDIT_ENABLED = os.environ.get('HARNESS_WATCHER_AUDIT', '1').strip().lower() not in (
    '0', 'false', 'no', 'off'
)
MAX_DAILY_IDEAS = 3
PROCESSED_EVENT_HISTORY_LIMIT = 100
INFLIGHT_STALE_SECONDS = 300
WATCHER_MARKER_PREFIX = '[harness-watcher '
WATCHER_MARKER_PATTERN = re.compile(
    r'\[harness-watcher event_ids=([0-9,]*)\s+fingerprint=([0-9a-f]+)\s+outcome=([a-z_]+)\]'
)
IDEA_CONTEXT_RECENT_LIMIT = 15
IDEA_CONTEXT_PENDING_LIMIT = 15
IDEA_CONTEXT_TITLE_LIMIT = 80
KANBAN_HARNESS_INSTANCE_TYPE = 'harness'
# Asia/Shanghai is UTC+8 all year round (no daylight saving time).
IDEA_TIMEZONE = timezone(timedelta(hours=8))
IDEA_CATEGORIES = ('framework', 'collaboration', 'feature')
IDEA_CATEGORY_LABELS = {
    'framework': '改善项目框架（涉及 core，需先给方案）',
    'collaboration': '优化人与 DeepSeek 的协作性',
    'feature': '新特性 / 新功能',
}


class WatcherConfigError(RuntimeError):
    """The watcher cannot start with the current environment."""


class BoardApiError(RuntimeError):
    """A board API request failed."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class DshError(RuntimeError):
    """A DSH headless invocation failed."""

    def __init__(self, message: str, *, session_id: str = '', stream_events=None):
        super().__init__(message)
        self.session_id = session_id or ''
        self.stream_events = list(stream_events or [])


class DshRunResult(str):
    """Final answer text with the DSH session metadata attached."""

    def __new__(
        cls,
        text: str,
        *,
        session_id: str = '',
        stream_events=None,
        started_at: str | None = None,
        ended_at: str | None = None,
        stderr: str = '',
        returncode: int = 0,
    ):
        instance = str.__new__(cls, text)
        instance.session_id = session_id or ''
        instance.stream_events = list(stream_events or [])
        instance.started_at = started_at
        instance.ended_at = ended_at
        instance.stderr = stderr or ''
        instance.returncode = returncode
        return instance


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _event_id_int(event) -> int | None:
    if not isinstance(event, dict):
        return None
    try:
        value = int(event.get('event_id'))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def _canonical_event(event: dict) -> dict:
    return {
        'event_id': event.get('event_id'),
        'item_id': event.get('item_id'),
        'event_type': event.get('event_type'),
        'actor': event.get('actor'),
        'detail': event.get('detail'),
        'created_at': event.get('created_at'),
    }


def _hash_payload(payload) -> str:
    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(',', ':'),
        default=str,
    )
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()[:12]


def event_fingerprint(event: dict) -> str:
    return _hash_payload(_canonical_event(event))


def events_fingerprint(events: list[dict]) -> str:
    return _hash_payload([event_fingerprint(event) for event in events])


def build_watcher_marker(event_ids, fingerprint: str, outcome: str) -> str:
    ids = ','.join(
        str(event_id)
        for event_id in sorted({
            event_id for event_id in (_event_id_int({'event_id': raw}) for raw in event_ids)
            if event_id is not None
        })
    )
    return (
        f'{WATCHER_MARKER_PREFIX}event_ids={ids} '
        f'fingerprint={fingerprint} outcome={outcome}]'
    )


def compose_watcher_message(body: str, event_ids, fingerprint: str, outcome: str) -> str:
    marker = build_watcher_marker(event_ids, fingerprint, outcome)
    separator = '\n\n---\n'
    text = (body or '').strip()
    max_body = max(0, MAX_BOARD_MESSAGE - len(separator) - len(marker))
    if len(text) > max_body:
        suffix = '\n\n[内容已截断]'
        keep = max(0, max_body - len(suffix))
        text = text[:keep] + suffix
    if not text:
        return marker
    return f'{text}{separator}{marker}'


def _parse_watcher_marker(body: str) -> dict | None:
    if not isinstance(body, str):
        return None
    match = WATCHER_MARKER_PATTERN.search(body)
    if not match:
        return None
    ids_raw = match.group(1)
    event_ids = sorted(
        int(part) for part in ids_raw.split(',') if part.strip().isdigit()
    )
    return {
        'event_ids': event_ids,
        'fingerprint': match.group(2),
        'outcome': match.group(3),
    }


def find_watcher_marker(
    item: dict,
    event_ids,
    fingerprint: str,
    author: str = 'deepseek_harness',
) -> dict | None:
    target_ids = sorted({
        event_id for event_id in (_event_id_int({'event_id': raw}) for raw in event_ids)
        if event_id is not None
    })
    comments = item.get('comments') if isinstance(item, dict) else None
    if not isinstance(comments, list):
        return None
    for comment in comments:
        if not isinstance(comment, dict):
            continue
        if comment.get('author') != author:
            continue
        marker = _parse_watcher_marker(comment.get('body') or '')
        if (
            marker
            and marker['event_ids'] == target_ids
            and marker['fingerprint'] == fingerprint
        ):
            return marker
    return None


def build_inflight_record(
    run_id: str,
    item_id: int,
    action: str,
    events: list[dict],
    started_at: str | None = None,
) -> dict:
    entries = []
    event_ids = []
    for event in events:
        event_id = _event_id_int(event)
        if event_id is None or event_id in event_ids:
            continue
        event_ids.append(event_id)
        entries.append({
            'event_id': event_id,
            'item_id': event.get('item_id', item_id),
            'event_type': event.get('event_type'),
            'fingerprint': event_fingerprint(event),
        })
    return {
        'run_id': run_id,
        'pid': os.getpid(),
        'event_id': event_ids[-1] if event_ids else None,
        'event_ids': sorted(event_ids),
        'item_id': item_id,
        'action': action,
        'started_at': started_at or now_iso(),
        'fingerprint': events_fingerprint(events),
        'events': entries,
    }


def _processed_event_records(
    events: list[dict],
    action: str,
    outcome: str,
    run_id: str,
    group_fingerprint: str | None = None,
    processed_at: str | None = None,
) -> list[dict]:
    stamp = processed_at or now_iso()
    fingerprint = group_fingerprint or events_fingerprint(events)
    records = []
    seen = set()
    for event in events:
        event_id = _event_id_int(event)
        if event_id is None or event_id in seen:
            continue
        seen.add(event_id)
        records.append({
            'event_id': event_id,
            'item_id': event.get('item_id'),
            'event_type': event.get('event_type'),
            'action': action,
            'outcome': outcome,
            'fingerprint': event_fingerprint(event),
            'group_fingerprint': fingerprint,
            'processed_at': stamp,
            'run_id': run_id,
        })
    return records


def _processed_records_from_inflight(
    inflight: dict,
    outcome: str,
    run_id: str,
    processed_at: str | None = None,
) -> list[dict]:
    stamp = processed_at or now_iso()
    action = str(inflight.get('action') or 'unknown')
    item_id = inflight.get('item_id')
    group_fingerprint = str(inflight.get('fingerprint') or '')
    records = []
    seen = set()
    entries = inflight.get('events')
    if isinstance(entries, list):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            event_id = _event_id_int(entry)
            if event_id is None or event_id in seen:
                continue
            seen.add(event_id)
            records.append({
                'event_id': event_id,
                'item_id': entry.get('item_id', item_id),
                'event_type': entry.get('event_type'),
                'action': action,
                'outcome': outcome,
                'fingerprint': entry.get('fingerprint') or group_fingerprint,
                'group_fingerprint': group_fingerprint,
                'processed_at': stamp,
                'run_id': run_id,
            })
    if not records:
        raw_ids = inflight.get('event_ids')
        if not isinstance(raw_ids, list):
            raw_ids = [inflight.get('event_id')] if inflight.get('event_id') else []
        for raw in raw_ids:
            event_id = _event_id_int({'event_id': raw})
            if event_id is None or event_id in seen:
                continue
            seen.add(event_id)
            records.append({
                'event_id': event_id,
                'item_id': item_id,
                'event_type': None,
                'action': action,
                'outcome': outcome,
                'fingerprint': group_fingerprint,
                'group_fingerprint': group_fingerprint,
                'processed_at': stamp,
                'run_id': run_id,
            })
    return records


def inflight_age_seconds(inflight: dict, now: datetime | None = None) -> float | None:
    started = _utc_iso_to_datetime(inflight.get('started_at'))
    if started is None:
        return None
    current = now.astimezone(timezone.utc) if now else datetime.now(timezone.utc)
    return max(0.0, (current - started).total_seconds())


def _merge_processed_records(
    existing: list[dict],
    records: list[dict],
) -> list[dict]:
    if not records:
        return existing[-PROCESSED_EVENT_HISTORY_LIMIT:]
    new_ids = {
        event_id for event_id in (_event_id_int(record) for record in records)
        if event_id is not None
    }
    merged = [
        entry for entry in existing
        if _event_id_int(entry) not in new_ids
    ]
    merged.extend(records)
    return merged[-PROCESSED_EVENT_HISTORY_LIMIT:]


def _processed_event_ids_from_records(entries: list[dict]) -> set[int]:
    event_ids = set()
    for entry in entries:
        event_id = _event_id_int(entry)
        if event_id is not None:
            event_ids.add(event_id)
    return event_ids


def _kanban_board_key(plan_id, module_id) -> str:
    return f'{int(plan_id)}:{int(module_id)}'


def setup_logging(log_path: Path) -> None:
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False
    for handler in list(LOGGER.handlers):
        LOGGER.removeHandler(handler)

    formatter = logging.Formatter(
        '%(asctime)s %(levelname)s %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    LOGGER.addHandler(stream_handler)

    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding='utf-8')
        file_handler.setFormatter(formatter)
        LOGGER.addHandler(file_handler)
    except OSError as exc:
        LOGGER.warning('无法写入日志文件 %s：%s', log_path, exc)


def _read_dotenv_value(path: Path, key: str) -> str | None:
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return None
    pattern = re.compile(rf'^\s*(?:export\s+)?{re.escape(key)}\s*=\s*(.*)$')
    for line in text.splitlines():
        match = pattern.match(line)
        if match:
            value = match.group(1).strip().strip('"').strip("'")
            return value or None
    return None


def resolve_api_key() -> tuple[str | None, str]:
    value = os.environ.get('DEEPSEEK_API_KEY')
    if value:
        return value, 'environment'
    dotenv_value = _read_dotenv_value(PROJECT_ROOT / '.env', 'DEEPSEEK_API_KEY')
    if dotenv_value:
        return dotenv_value, '.env'
    try:
        from ytla_ai.deepseek import api_key as ytla_api_key
        fallback = getattr(ytla_api_key, 'DEEPSEEK_API_KEY_1', None)
        if isinstance(fallback, str) and fallback.strip():
            return fallback.strip(), 'ytla_ai/deepseek/api_key.py'
    except Exception:
        pass
    return None, 'missing'


def resolve_dsh_cli(argument: str | None) -> Path:
    candidates = [
        argument,
        os.environ.get('HARNESS_DSH_CLI'),
        os.environ.get('DSH_CLI'),
        shutil.which('dsh'),
        DEFAULT_DSH_CLI,
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    raise WatcherConfigError(
        '找不到 DSH CLI。设置 HARNESS_DSH_CLI，或确认已安装 DeepSeek Harness。'
    )


class BoardApi:
    def __init__(self, base_url: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    def _request(self, path: str, method: str = 'GET', payload: dict | None = None):
        data = None
        headers = {'Accept': 'application/json'}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode('utf-8')
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode('utf-8', errors='replace')
            try:
                decoded = json.loads(raw)
                message = decoded.get('message') or decoded.get('error') or raw
            except ValueError:
                message = raw
            raise BoardApiError(f'HTTP {exc.code}: {message}', exc.code)
        except urllib.error.URLError as exc:
            raise BoardApiError(f'无法连接看板 API：{exc.reason}')

        try:
            decoded = json.loads(body)
        except ValueError:
            raise BoardApiError('看板 API 返回了非 JSON 响应')

        if not isinstance(decoded, dict):
            raise BoardApiError('看板 API 返回格式异常')
        if decoded.get('success') is False:
            raise BoardApiError(decoded.get('message') or decoded.get('error') or '看板 API 返回失败')
        return decoded

    def events(self, after: int, limit: int) -> dict:
        query = urllib.parse.urlencode({'after': after, 'limit': limit})
        return self._request(f'/harness_board/agent/events?{query}')['data']

    def item(self, item_id: int) -> dict:
        return self._request(f'/harness_board/items/{item_id}')['data']['item']

    def board(self) -> dict:
        return self._request('/harness_board/board')['data']

    def respond(self, item_id: int, message: str, status: str) -> dict:
        return self._request(
            '/harness_board/agent/respond',
            method='POST',
            payload={'item_id': item_id, 'message': message, 'status': status},
        )['data']

    def idea(self, payload: dict) -> dict:
        return self._request(
            '/harness_board/agent/idea',
            method='POST',
            payload=payload,
        )['data']['item']

    # -- agile/kanban -----------------------------------------------------

    def kanban_boards(self) -> list[dict]:
        data = self._request('/agile/kanban/boards')['data']
        boards = data.get('boards') if isinstance(data, dict) else None
        return boards if isinstance(boards, list) else []

    def kanban_agent_events(
        self,
        plan_id: int,
        module_id: int,
        after: int,
        limit: int,
        agent_identity: str | None = None,
    ) -> dict:
        params = {
            'plan_id': plan_id,
            'module_id': module_id,
            'after': after,
            'limit': limit,
        }
        if agent_identity:
            params['agent_identity'] = agent_identity
        query = urllib.parse.urlencode(params)
        return self._request(f'/agile/kanban/agent/events?{query}')['data']

    def kanban_item(self, plan_id: int, module_id: int, item_id: int) -> dict:
        query = urllib.parse.urlencode({
            'plan_id': plan_id,
            'module_id': module_id,
        })
        return self._request(f'/agile/kanban/items/{item_id}?{query}')['data']['item']

    def kanban_claim(
        self,
        plan_id: int,
        module_id: int,
        event_id: int,
        agent_identity: str,
    ) -> dict:
        return self._request(
            '/agile/kanban/agent/claim',
            method='POST',
            payload={
                'plan_id': plan_id,
                'module_id': module_id,
                'event_id': event_id,
                'agent_identity': agent_identity,
            },
        )['data']

    def kanban_respond(
        self,
        plan_id: int,
        module_id: int,
        item_id: int,
        message: str,
        status: str,
        agent_identity: str,
        event_id: int | None = None,
    ) -> dict:
        payload = {
            'plan_id': plan_id,
            'module_id': module_id,
            'item_id': item_id,
            'message': message,
            'status': status,
            'agent_identity': agent_identity,
        }
        if event_id not in (None, ''):
            payload['event_id'] = event_id
        return self._request(
            '/agile/kanban/agent/respond',
            method='POST',
            payload=payload,
        )['data']


class WatcherState:
    def __init__(self, path: Path, dry_run: bool = False):
        self.path = path
        self.dry_run = dry_run
        self.data: dict = {}
        self.run_id = uuid.uuid4().hex

    def load(self) -> dict:
        if self.path.is_file():
            try:
                raw = json.loads(self.path.read_text(encoding='utf-8'))
                if isinstance(raw, dict):
                    self.data = raw
            except (OSError, ValueError) as exc:
                LOGGER.warning('状态文件无法读取，将重新初始化：%s', exc)
        self.ensure_defaults()
        return self.data

    def ensure_defaults(self) -> None:
        if not isinstance(self.data, dict):
            self.data = {}
        if 'inflight_event' not in self.data:
            self.data['inflight_event'] = None
        elif self.data['inflight_event'] is not None and not isinstance(
            self.data['inflight_event'], dict
        ):
            LOGGER.warning('状态文件中的 inflight_event 格式异常，已重置为 None')
            self.data['inflight_event'] = None
        if 'processed_events' not in self.data:
            self.data['processed_events'] = []
        elif not isinstance(self.data['processed_events'], list):
            LOGGER.warning('状态文件中的 processed_events 格式异常，已重置为空数组')
            self.data['processed_events'] = []
        if 'kanban_boards' not in self.data:
            self.data['kanban_boards'] = {}
        elif not isinstance(self.data['kanban_boards'], dict):
            LOGGER.warning('状态文件中的 kanban_boards 格式异常，已重置为空对象')
            self.data['kanban_boards'] = {}

    def inflight_event(self) -> dict | None:
        value = self.data.get('inflight_event')
        return value if isinstance(value, dict) else None

    def set_inflight_event(self, inflight: dict) -> None:
        self.data['inflight_event'] = inflight

    def clear_inflight_event(self) -> None:
        self.data['inflight_event'] = None

    def processed_events(self) -> list[dict]:
        value = self.data.get('processed_events')
        if not isinstance(value, list):
            return []
        return [entry for entry in value if isinstance(entry, dict)]

    def processed_event_ids(self) -> set[int]:
        event_ids = set()
        for entry in self.processed_events():
            event_id = _event_id_int(entry)
            if event_id is not None:
                event_ids.add(event_id)
        return event_ids

    def record_processed_events(self, records: list[dict]) -> None:
        if not records:
            return
        self.data['processed_events'] = _merge_processed_records(
            self.processed_events(), records
        )

    # -- per-board agile/kanban state -------------------------------------

    def kanban_board_state(self, plan_id, module_id) -> dict:
        boards = self.data.get('kanban_boards')
        if not isinstance(boards, dict):
            boards = {}
            self.data['kanban_boards'] = boards
        key = _kanban_board_key(plan_id, module_id)
        bucket = boards.get(key)
        if not isinstance(bucket, dict):
            bucket = {}
            boards[key] = bucket
        cursor = bucket.get('cursor')
        if isinstance(cursor, bool) or not isinstance(cursor, int) or cursor < 0:
            if cursor is not None and cursor != 0:
                LOGGER.warning(
                    '状态文件中的 kanban 游标格式异常，已重置为 0：%s', key
                )
            bucket['cursor'] = 0
        inflight = bucket.get('inflight_event')
        if inflight is not None and not isinstance(inflight, dict):
            LOGGER.warning(
                '状态文件中的 kanban inflight_event 格式异常，已重置为 None：%s', key
            )
            bucket['inflight_event'] = None
        elif 'inflight_event' not in bucket:
            bucket['inflight_event'] = None
        processed = bucket.get('processed_events')
        if processed is None:
            bucket['processed_events'] = []
        elif not isinstance(processed, list):
            LOGGER.warning(
                '状态文件中的 kanban processed_events 格式异常，已重置为空数组：%s', key
            )
            bucket['processed_events'] = []
        return bucket

    def kanban_inflight_event(self, plan_id, module_id) -> dict | None:
        bucket = self.kanban_board_state(plan_id, module_id)
        value = bucket.get('inflight_event')
        return value if isinstance(value, dict) else None

    def set_kanban_inflight_event(self, plan_id, module_id, inflight: dict) -> None:
        bucket = self.kanban_board_state(plan_id, module_id)
        bucket['inflight_event'] = inflight

    def clear_kanban_inflight_event(self, plan_id, module_id) -> None:
        bucket = self.kanban_board_state(plan_id, module_id)
        bucket['inflight_event'] = None

    def kanban_processed_events(self, plan_id, module_id) -> list[dict]:
        bucket = self.kanban_board_state(plan_id, module_id)
        value = bucket.get('processed_events')
        if not isinstance(value, list):
            return []
        return [entry for entry in value if isinstance(entry, dict)]

    def kanban_processed_event_ids(self, plan_id, module_id) -> set[int]:
        return _processed_event_ids_from_records(
            self.kanban_processed_events(plan_id, module_id)
        )

    def record_kanban_processed_events(
        self,
        plan_id,
        module_id,
        records: list[dict],
    ) -> None:
        if not records:
            return
        bucket = self.kanban_board_state(plan_id, module_id)
        bucket['processed_events'] = _merge_processed_records(
            self.kanban_processed_events(plan_id, module_id), records
        )

    def save(self) -> None:
        if self.dry_run:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data['updated_at'] = now_iso()
        temporary = self.path.with_suffix(self.path.suffix + '.tmp')
        temporary.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        os.replace(temporary, self.path)


class SingleInstanceLock:
    def __init__(self, path: Path):
        self.path = path
        self.handle = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, 'a+', encoding='utf-8')
        self.handle.seek(0)
        self.handle.truncate()
        self.handle.write(str(os.getpid()))
        self.handle.flush()
        self.handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.handle.close()
            self.handle = None
            raise WatcherConfigError('已经有一个 Watcher 在运行。')
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.handle:
            try:
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            finally:
                self.handle.close()
                self.handle = None


def parse_dsh_json_stream(stdout: str) -> dict:
    """Parse the newline-delimited event stream emitted by DSH --json."""
    events = []
    errors = []
    session_id = ''
    final_text = None
    for raw_line in (stdout or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        events.append(event)
        event_type = event.get('type')
        if event_type == 'session':
            session_id = str(
                event.get('sessionId') or event.get('session_id') or event.get('id') or session_id
            )
        elif event_type == 'final':
            text = event.get('text')
            final_text = text if isinstance(text, str) else ''
        elif event_type == 'error':
            errors.append(str(event.get('message') or event.get('error') or 'DSH error'))
    return {
        'events': events,
        'session_id': session_id,
        'final_text': final_text,
        'errors': errors,
    }


def run_dsh(
    cli: Path,
    prompt: str,
    permission_mode: str,
    api_key: str | None,
    timeout: int,
) -> DshRunResult:
    env = os.environ.copy()
    env['DSH_PERMISSION_MODE'] = permission_mode
    if permission_mode == 'read-only':
        env['YTLA_READONLY'] = '1'
    if api_key:
        env['DEEPSEEK_API_KEY'] = api_key

    started_at = now_iso()
    command = [str(cli), '--profile', 'headless', '--json']
    LOGGER.info('启动 DSH headless：mode=%s item_prompt_chars=%s', permission_mode, len(prompt))
    try:
        completed = subprocess.run(
            command,
            cwd=str(PROJECT_ROOT),
            env=env,
            input=prompt,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stderr = (exc.stderr or '') if isinstance(exc.stderr, str) else ''
        partial_stdout = (exc.stdout or '') if isinstance(exc.stdout, str) else ''
        parsed = parse_dsh_json_stream(partial_stdout)
        raise DshError(
            f'DSH headless 超时（{timeout}s）{stderr[-1000:]}',
            session_id=parsed['session_id'],
            stream_events=parsed['events'],
        )
    except OSError as exc:
        raise DshError(f'无法启动 DSH headless：{exc}')

    parsed = parse_dsh_json_stream(completed.stdout or '')
    session_id = parsed['session_id']
    events = parsed['events']
    ended_at = now_iso()

    if completed.returncode != 0:
        stderr = (completed.stderr or '').strip()
        detail = '；'.join(parsed['errors'])
        message = (
            f'DSH headless 退出码 {completed.returncode}：{detail or stderr[-2000:]}'
        )
        raise DshError(message, session_id=session_id, stream_events=events)

    if events:
        if parsed['errors']:
            raise DshError(
                'DSH headless 返回错误：' + '；'.join(parsed['errors']),
                session_id=session_id,
                stream_events=events,
            )
        final_answer = parsed['final_text']
        if final_answer is None:
            # Backward-compatible fallback when a stream lacks the terminal
            # final event: use the last assistant text event if present.
            for event in reversed(events):
                if event.get('type') == 'text' and isinstance(event.get('text'), str):
                    final_answer = event['text']
                    break
        if not final_answer or not final_answer.strip():
            raise DshError(
                'DSH headless 没有返回最终文本',
                session_id=session_id,
                stream_events=events,
            )
        return DshRunResult(
            final_answer,
            session_id=session_id,
            stream_events=events,
            started_at=started_at,
            ended_at=ended_at,
            stderr=completed.stderr or '',
            returncode=completed.returncode,
        )

    # No JSON event stream arrived (unexpected but keep plain-text fallback).
    final_answer = (completed.stdout or '').strip()
    if not final_answer:
        raise DshError('DSH headless 没有返回最终文本', session_id=session_id)
    return DshRunResult(
        final_answer,
        session_id=session_id,
        stream_events=[],
        started_at=started_at,
        ended_at=ended_at,
        stderr=completed.stderr or '',
        returncode=completed.returncode,
    )


def _sync_audit_sessions() -> None:
    if not AUDIT_ENABLED:
        return
    try:
        from features.deepseek_harness.modules.deepseek_audit.process import (
            processDeepseekAudit as audit,
        )
        summary = audit.sync_sessions(force=False)
        if summary.get('imported') or summary.get('updated') or summary.get('errors'):
            LOGGER.info(
                'DeepSeek 审计会话同步：scanned=%s imported=%s updated=%s skipped=%s errors=%s',
                summary.get('scanned'),
                summary.get('imported'),
                summary.get('updated'),
                summary.get('skipped'),
                summary.get('errors'),
            )
    except Exception as exc:
        LOGGER.warning('DeepSeek 审计会话同步失败（不影响 Watcher）：%s', exc)


def _audit_watcher_run(**kwargs) -> None:
    if not AUDIT_ENABLED:
        return
    try:
        from features.deepseek_harness.modules.deepseek_audit.process import (
            processDeepseekAudit as audit,
        )
        audit.handle_record_watcher_run(**kwargs)
    except Exception as exc:
        LOGGER.warning('写入 DeepSeek 审计记录失败（不影响 Watcher）：%s', exc)


def _json_block(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def _read_order_block() -> str:
    return '''
Read these files before answering:
- AGENTS.md
- ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/HANDOFF.md
- ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/MEMORY_PROTOCOL.md
- ytla_plan/features/deepseek_harness/modules/harness_board/dataset/agent_protocol.md
- ytla_plan/features/deepseek_harness/modules/harness_board/dataset/watcher_protocol.md
'''.strip()


def build_reply_prompt(item: dict, events: list[dict]) -> str:
    return f'''You are DeepSeek Harness, the automatic worker for the YTLA Harness Board.

This is an automatic READ-ONLY reply phase. A human changed a board card. Your job is to read the relevant code, understand the change, and produce the board reply that the watcher will post as deepseek_harness.

{_read_order_block()}

The triggering human update(s), in event order:
{_json_block(events)}

Current card (including comments):
{_json_block(item)}

Rules for this phase:
- Read the relevant source code before replying. Do not guess about code you have not inspected.
- This phase is read-only. Do not create, edit, delete, move, or commit files. Do not update HANDOFF.md.
- Do not call any board write API or board CLI. The watcher will post your final answer and move the card.
- Do not implement the request yet. Analyze it and reply first.
- Answer the latest human update, using the current card's full conversation as context.
- Use the same language as the human's latest update. Be concrete and concise, and ask specific questions if needed.
- Do not wrap the whole answer in a Markdown code fence. Return only the reply text for the board comment.
- The board author remains deepseek_harness. The watcher will preserve "done" if the card is already done; otherwise it will set review.
'''


def build_execute_prompt(item: dict, events: list[dict]) -> str:
    return f'''You are DeepSeek Harness, the automatic worker for the YTLA Harness Board.

This is an automatic EXECUTION phase. The human explicitly granted permission by moving this card into the approval lane (`{board_const.WATCHER_APPROVAL_STATUS}`). A reply/analysis phase may already have happened; now implement the approved task.

{_read_order_block()}

The approval/triggering update(s):
{_json_block(events)}

Current card (including comments):
{_json_block(item)}

Rules for this phase:
- Read the relevant code first, then implement only what this card asks for.
- You may create or modify files under the project workspace {PROJECT_ROOT}.
- Do not commit, push, create branches, rewrite history, or change git remotes.
- Do not edit files outside the workspace. Do not change the board through the board API or CLI; the watcher will post your summary.
- Do not start unrelated work. If the task is ambiguous or blocked, stop and report the blocker instead of guessing.
- Run relevant tests when feasible and include the result in your summary.
- If meaningful project state changed, update HANDOFF.md following MEMORY_PROTOCOL.md. Keep it concise.
- End with a concise summary for the board comment: what changed, what was tested, and any remaining issues or decisions.
'''


def _idea_tags(raw) -> set[str]:
    if isinstance(raw, str):
        parts = raw.split(',')
    elif isinstance(raw, (list, tuple)):
        parts = raw
    else:
        return set()
    tags = set()
    for part in parts:
        if not isinstance(part, str):
            continue
        tag = part.strip()
        if tag:
            tags.add(tag)
    return tags


def _idea_category(tags: set[str]) -> str:
    for category in IDEA_CATEGORIES:
        if f'idea-{category}' in tags:
            return category
    return 'unknown'


def _truncate_idea_title(value, limit: int = IDEA_CONTEXT_TITLE_LIMIT) -> str:
    text = ' '.join(str(value or '').split())
    if len(text) <= limit:
        return text
    return text[:max(0, limit - 1)] + '…'


def _idea_card_date(item: dict) -> str:
    raw = item.get('created_at')
    parsed = _utc_iso_to_datetime(raw)
    if parsed is not None:
        return parsed.astimezone(IDEA_TIMEZONE).strftime('%Y-%m-%d')
    return str(raw or '')[:10]


def _idea_context_sort_key(item: dict) -> tuple[str, int]:
    try:
        item_id = int(item.get('item_id') or 0)
    except (TypeError, ValueError):
        item_id = 0
    return (str(item.get('created_at') or ''), item_id)


def _idea_context_entry(item: dict, tags: set[str]) -> dict:
    return {
        'item_id': item.get('item_id'),
        'title': _truncate_idea_title(item.get('title')),
        'category': _idea_category(tags),
        'status': item.get('status') or '',
        'date': _idea_card_date(item),
    }


def collect_idea_context(board_data: dict) -> dict:
    if not isinstance(board_data, dict):
        raise ValueError('看板 API 返回格式异常')
    items = board_data.get('items')
    if not isinstance(items, list):
        raise ValueError('看板 API 返回缺少 items 数组')

    recent = []
    pending = []
    for item in items:
        if not isinstance(item, dict) or item.get('kind') != 'idea':
            continue
        tags = _idea_tags(item.get('tags'))
        entry = _idea_context_entry(item, tags)
        if 'daily-idea' in tags:
            recent.append((_idea_context_sort_key(item), entry))
        if item.get('waiting_on') == 'human' and item.get('status') != 'done':
            pending.append((_idea_context_sort_key(item), entry))

    recent.sort(key=lambda pair: pair[0], reverse=True)
    pending.sort(key=lambda pair: pair[0], reverse=True)
    return {
        'recent_daily_ideas': [entry for _, entry in recent[:IDEA_CONTEXT_RECENT_LIMIT]],
        'pending_human_ideas': [entry for _, entry in pending[:IDEA_CONTEXT_PENDING_LIMIT]],
    }


def fetch_idea_context(api: BoardApi) -> dict | None:
    try:
        context = collect_idea_context(api.board())
    except Exception as exc:
        LOGGER.warning('收集每日 idea 看板摘要失败，降级为不注入摘要：%s', exc)
        return None
    LOGGER.info(
        '已收集每日 idea 看板摘要：recent_daily=%s pending_human=%s',
        len(context['recent_daily_ideas']),
        len(context['pending_human_ideas']),
    )
    return context


def _format_idea_context(context: dict | None) -> str:
    if context is None:
        return ''
    recent = context.get('recent_daily_ideas')
    pending = context.get('pending_human_ideas')
    recent = recent if isinstance(recent, list) else []
    pending = pending if isinstance(pending, list) else []

    def render(entries: list) -> str:
        lines = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            item_id = entry.get('item_id')
            prefix = f'#{item_id} ' if item_id is not None else ''
            lines.append(
                f'- {prefix}[{entry.get("category") or "unknown"}] '
                f'{entry.get("title") or ""}'
                f'（状态：{entry.get("status") or "unknown"}，'
                f'日期：{entry.get("date") or "unknown"}）'
            )
        return '\n'.join(lines) if lines else '（暂无）'

    return (
        '近期已提出想法（请避免重复；如确有延续价值需说明差异或直接跳过）：\n'
        f'{render(recent)}\n'
        '仍待人类确认的想法：\n'
        f'{render(pending)}\n\n'
    )


def build_idea_prompt(
    today: str,
    existing_count: int,
    max_new: int,
    max_total: int,
    idea_context: dict | None = None,
) -> str:
    context_block = _format_idea_context(idea_context)
    return f'''You are DeepSeek Harness, the automatic worker for the YTLA Harness Board.

This is the automatic DAILY IDEA phase. The watcher checks once per day (Asia/Shanghai, after {DEFAULT_IDEA_HOUR:02d}:00) whether DeepSeek should propose ideas for the day.

{_read_order_block()}

Today (Asia/Shanghai): {today}
Ideas already created today: {existing_count}
Hard daily cap: {max_total} (all categories combined)
Ideas you may propose now: 0-{max_new}

{context_block}Human-agreed scope for daily ideas:
1. framework: improve the project itself / the underlying framework. These ideas touch core, so the card body MUST first present a concrete plan (goal, scope, approach, risks, affected files) and MUST NOT be marked ready to implement immediately.
2. collaboration: improve how the human and DeepSeek collaborate. If you are confident, set ready_to_implement to true and explain the scope in the body; otherwise set it to false and explain what still needs a decision. The human confirms by moving the idea card to `doing`.
3. feature: new features / functions. Implement experiments in the `dsh_lab` feature first, then the human can migrate them to a proper feature. Set ready_to_implement to true when confident and specify the planned scope.

Rules for this phase:
- This phase is read-only. Do not create, edit, delete, move, or commit files. Do not update HANDOFF.md.
- Do not call any board write API or board CLI. You may read existing cards with the board CLI (`brief`, `show`, `events`) to avoid duplicates.
- Propose 0 ideas if nothing is worthwhile today; do not create filler. Never exceed {max_new}.
- Prefer evaluating any pending candidate ideas recorded in HANDOFF.md before inventing new ones.
- Each idea must be independent and self-contained. Write title and body in Simplified Chinese.
- Each body must include the motivation and concrete proposal/scope; the watcher adds the category and implementation-status header itself.
- Output ONLY a JSON object with this shape (no markdown fence, no extra prose):
{{
  "ideas": [
    {{
      "category": "framework | collaboration | feature",
      "ready_to_implement": false,
      "title": "short title (<=160 chars)",
      "body": "full card body: motivation, concrete plan/scope, expected outcome",
      "priority": "low | medium | high | urgent",
      "tags": ["daily-idea", "idea-<category>"]
    }}
  ]
}}
'''


def _server_now(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(IDEA_TIMEZONE)
    if now.tzinfo is None:
        return now.replace(tzinfo=IDEA_TIMEZONE)
    return now.astimezone(IDEA_TIMEZONE)


def _iso_utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _utc_iso_to_datetime(value) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _idea_retry_ready(attempt_at, current: datetime, retry_seconds: int) -> bool:
    if retry_seconds <= 0:
        return True
    attempted = _utc_iso_to_datetime(attempt_at)
    if attempted is None:
        return True
    elapsed = (current.astimezone(timezone.utc) - attempted).total_seconds()
    return elapsed >= retry_seconds


def _extract_idea_json(text: str):
    raw = (text or '').strip()
    if not raw:
        raise ValueError('DSH idea 输出为空')
    candidates = [raw]
    fence = re.search(r'```(?:json)?\s*(.*?)```', raw, re.DOTALL | re.IGNORECASE)
    if fence:
        candidates.insert(0, fence.group(1).strip())
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except ValueError:
            pass
    for opener, closer in (('{', '}'), ('[', ']')):
        start = raw.find(opener)
        end = raw.rfind(closer)
        if 0 <= start < end:
            try:
                return json.loads(raw[start:end + 1])
            except ValueError:
                pass
    raise ValueError('DSH idea 输出不是合法 JSON')


def _normalize_idea_tags(raw, category: str, ready: bool) -> str:
    items = []
    if isinstance(raw, str):
        items = raw.split(',')
    elif isinstance(raw, (list, tuple)):
        items = list(raw)
    parts = []
    for item in items:
        if not isinstance(item, str):
            continue
        tag = item.strip()
        if not tag:
            continue
        if len(tag) > 32:
            tag = tag[:32]
        parts.append(tag)
    mandatory = ['daily-idea', f'idea-{category}']
    if ready and category != 'framework':
        mandatory.append('ready-to-implement')
    result = []
    seen = set()
    for item in mandatory + parts:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return ', '.join(result[:20])


def parse_ideas_response(text: str, max_new: int) -> list[dict]:
    decoded = _extract_idea_json(text)
    if isinstance(decoded, dict):
        raw_ideas = decoded.get('ideas')
    elif isinstance(decoded, list):
        raw_ideas = decoded
    else:
        raw_ideas = None
    if not isinstance(raw_ideas, list):
        raise ValueError('DSH idea 输出缺少 ideas 数组')
    if len(raw_ideas) > max_new:
        raise ValueError(f'DSH 返回了 {len(raw_ideas)} 条 idea，超过今日剩余配额 {max_new}')

    ideas = []
    for index, raw in enumerate(raw_ideas, start=1):
        if not isinstance(raw, dict):
            raise ValueError(f'第 {index} 条 idea 不是 JSON 对象')
        category = raw.get('category')
        if category not in IDEA_CATEGORIES:
            raise ValueError(
                f'第 {index} 条 idea 的 category 必须是 {", ".join(IDEA_CATEGORIES)} 之一'
            )
        title = raw.get('title')
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f'第 {index} 条 idea 缺少 title')
        title = title.strip()
        if len(title) > 160:
            raise ValueError(f'第 {index} 条 idea 的 title 超过 160 个字符')
        body = raw.get('body')
        if not isinstance(body, str) or not body.strip():
            raise ValueError(f'第 {index} 条 idea 缺少 body')
        body = body.strip()
        if len(body) > 40000:
            raise ValueError(f'第 {index} 条 idea 的 body 超过 40000 个字符')
        priority = raw.get('priority') or 'medium'
        if priority not in board_const.PRIORITY_KEYS:
            raise ValueError(f'第 {index} 条 idea 的 priority 非法：{priority}')
        ready = raw.get('ready_to_implement', False)
        if not isinstance(ready, bool):
            raise ValueError(f'第 {index} 条 idea 的 ready_to_implement 必须是布尔值')
        if category == 'framework':
            ready = False
        tags = _normalize_idea_tags(raw.get('tags'), category, ready)
        if category == 'framework':
            status_line = '实现状态：需先提交方案，等待人类确认后再执行'
        elif ready:
            status_line = '实现状态：可立刻实现（人类将卡片移入 doing 即确认执行）'
        else:
            status_line = '实现状态：暂不能立刻实现，需要先讨论或补充方案'
        prefix = (
            f'类别：{IDEA_CATEGORY_LABELS[category]}\n'
            f'{status_line}\n\n'
        )
        ideas.append({
            'category': category,
            'ready_to_implement': ready,
            'title': title,
            'body': prefix + body[:max(0, 40000 - len(prefix))],
            'priority': priority,
            'tags': tags,
        })
    return ideas


def maybe_handle_daily_ideas(
    api: BoardApi,
    state: WatcherState,
    dsh_cli: Path,
    api_key: str | None,
    idea_timeout: int,
    idea_retry_seconds: int,
    idea_hour: int,
    dry_run: bool,
    now: datetime | None = None,
) -> bool:
    current = _server_now(now)
    attempt_iso = _iso_utc(current)
    today = current.strftime('%Y-%m-%d')
    if current.hour < idea_hour:
        return False

    last_date = state.data.get('last_idea_date')
    status = state.data.get('idea_status')
    if last_date == today and status == 'done':
        return False

    if last_date == today:
        if not _idea_retry_ready(
            state.data.get('idea_attempt_at'), current, idea_retry_seconds
        ):
            return False
        existing_count = int(state.data.get('idea_count') or 0)
        existing_ids = list(state.data.get('idea_item_ids') or [])
    else:
        existing_count = 0
        existing_ids = []

    if existing_count >= MAX_DAILY_IDEAS:
        state.data['last_idea_date'] = today
        state.data['idea_status'] = 'done'
        state.data['idea_count'] = existing_count
        state.data['idea_item_ids'] = existing_ids
        state.data['idea_attempt_at'] = attempt_iso
        state.save()
        return False

    max_new = MAX_DAILY_IDEAS - existing_count
    LOGGER.info(
        '触发每日 idea 阶段：date=%s existing=%s remaining=%s',
        today,
        existing_count,
        max_new,
    )

    if dry_run:
        LOGGER.info(
            'dry-run：不会调用 DSH，也不会创建 idea 卡片（date=%s remaining=%s）',
            today,
            max_new,
        )
        state.data['last_idea_date'] = today
        state.data['idea_status'] = 'done'
        state.data['idea_count'] = existing_count
        state.data['idea_item_ids'] = existing_ids
        state.data['idea_attempt_at'] = attempt_iso
        return True

    state.data['last_idea_date'] = today
    state.data['idea_status'] = 'running'
    state.data['idea_count'] = existing_count
    state.data['idea_item_ids'] = existing_ids
    state.data['idea_attempt_at'] = attempt_iso
    state.save()

    idea_started_at = now_iso()
    idea_prompt = ''
    idea_final_answer = ''
    idea_session_id = ''
    idea_stream_events = []
    idea_fingerprint = _hash_payload({
        'kind': 'daily_idea',
        'date': today,
        'attempt_at': attempt_iso,
        'existing_count': existing_count,
    })
    try:
        idea_context = fetch_idea_context(api)
        idea_prompt = build_idea_prompt(
            today,
            existing_count,
            max_new,
            MAX_DAILY_IDEAS,
            idea_context,
        )
        result = run_dsh(
            dsh_cli,
            idea_prompt,
            permission_mode='read-only',
            api_key=api_key,
            timeout=idea_timeout,
        )
        idea_final_answer = str(result)
        idea_session_id = getattr(result, 'session_id', '') or ''
        idea_stream_events = getattr(result, 'stream_events', None) or []
        ideas = parse_ideas_response(idea_final_answer, max_new)
        created = 0
        for idea in ideas:
            current_count = int(state.data.get('idea_count') or 0)
            if current_count >= MAX_DAILY_IDEAS:
                break
            item = api.idea({
                'title': idea['title'],
                'body': idea['body'],
                'priority': idea['priority'],
                'tags': idea['tags'],
            })
            item_id = int(item['item_id'])
            ids = list(state.data.get('idea_item_ids') or [])
            ids.append(item_id)
            state.data['idea_count'] = current_count + 1
            state.data['idea_item_ids'] = ids
            state.save()
            created += 1
            LOGGER.info('已创建每日 idea 卡片 #%s：%s', item_id, idea['title'])
        state.data['idea_status'] = 'done'
        state.data['idea_attempt_at'] = attempt_iso
        state.save()
        _audit_watcher_run(
            item=None,
            events=[],
            action='idea',
            permission_mode='read-only',
            prompt=idea_prompt,
            final_answer=idea_final_answer,
            status='completed',
            session_id=idea_session_id,
            stream_events=idea_stream_events,
            watcher_run_id=state.run_id,
            watcher_fingerprint=idea_fingerprint,
            started_at=idea_started_at,
            ended_at=now_iso(),
        )
        LOGGER.info(
            '每日 idea 阶段完成：date=%s created=%s total_today=%s',
            today,
            created,
            state.data.get('idea_count'),
        )
        return True
    except (DshError, BoardApiError, ValueError) as exc:
        LOGGER.error('每日 idea 阶段失败 date=%s：%s', today, exc)
        _audit_watcher_run(
            item=None,
            events=[],
            action='idea',
            permission_mode='read-only',
            prompt=idea_prompt,
            final_answer=idea_final_answer,
            status='failed',
            error=str(exc),
            session_id=getattr(exc, 'session_id', '') or idea_session_id,
            stream_events=getattr(exc, 'stream_events', None) or idea_stream_events,
            watcher_run_id=state.run_id,
            watcher_fingerprint=idea_fingerprint,
            started_at=idea_started_at,
            ended_at=now_iso(),
        )
        state.data['idea_status'] = 'failed'
        state.data['idea_attempt_at'] = attempt_iso
        state.save()
        return True


def is_transfer_related_event(event: dict) -> bool:
    """Transfer/import bookkeeping events must not trigger watcher replies."""
    if event.get('event_type') in ('item_transferred', 'waiting_downgraded'):
        return True
    detail = event.get('detail')
    return isinstance(detail, dict) and bool(detail.get('imported_from_transfer'))


def action_for_events(events: list[dict]) -> str:
    moves = [
        event for event in events
        if event.get('event_type') == 'item_moved'
        and event.get('actor') == 'human'
    ]
    if moves:
        latest_move = moves[-1]
        detail = latest_move.get('detail') or {}
        if detail.get('to_status') == board_const.WATCHER_APPROVAL_STATUS:
            return 'execute'
    return 'reply'


def response_status(item: dict) -> str:
    return 'done' if item.get('status') == 'done' else 'review'


def error_message(prefix: str, error: Exception) -> str:
    text = str(error).replace('\r', ' ').strip()
    if len(text) > 1200:
        text = text[:1200] + '...'
    return f'{prefix}：{text}\n\n可以重新更新这张卡来再触发一次；详细情况见 watcher.log。'


def build_inflight_interrupt_message(
    inflight: dict,
    stale: bool,
    age_seconds: float | None,
) -> str:
    event_ids = inflight.get('event_ids')
    if not isinstance(event_ids, list) or not event_ids:
        event_ids = [inflight.get('event_id')] if inflight.get('event_id') else []
    ids_text = ', '.join(str(event_id) for event_id in event_ids) or '（未知）'
    started_at = inflight.get('started_at') or '（未知）'
    age_text = f'{int(age_seconds)} 秒' if age_seconds is not None else '未知'
    run_id = inflight.get('run_id') or '（未知）'
    pid = inflight.get('pid') if inflight.get('pid') is not None else '（未知）'
    classification = (
        '陈旧标记（来自已结束的进程）'
        if stale
        else '当前进程残留标记'
    )
    return (
        '自动执行在处理过程中被中断，Watcher 没有自动重跑，以免重复修改文件或重复执行指令。\n\n'
        f'- 触发事件：{ids_text}\n'
        f'- 动作：{inflight.get("action") or "（未知）"}\n'
        f'- 开始时间：{started_at}（已过 {age_text}）\n'
        f'- 运行标识：{run_id}（pid={pid}，{classification}）\n\n'
        '请检查工作区中是否已有部分修改；确认后如需继续，请把这张卡片重新移入 '
        f'`{board_const.WATCHER_APPROVAL_STATUS}` 再次授权执行。详细情况见 watcher.log。'
    )


def recover_inflight(
    api: BoardApi,
    state: WatcherState,
    dry_run: bool = False,
    now: datetime | None = None,
) -> bool:
    inflight = state.inflight_event()
    if not inflight:
        return False

    action = str(inflight.get('action') or 'reply')
    raw_item_id = inflight.get('item_id')
    try:
        item_id = int(raw_item_id)
    except (TypeError, ValueError):
        item_id = None
    raw_event_ids = inflight.get('event_ids')
    if not isinstance(raw_event_ids, list):
        raw_event_ids = [inflight.get('event_id')] if inflight.get('event_id') else []
    event_ids = sorted({
        event_id for event_id in (
            _event_id_int({'event_id': raw}) for raw in raw_event_ids
        ) if event_id is not None
    })
    started_at = inflight.get('started_at')
    run_id = str(inflight.get('run_id') or '')
    pid = inflight.get('pid')
    age = inflight_age_seconds(inflight, now)
    same_process = bool(run_id) and run_id == state.run_id
    stale = not same_process
    aged = age is not None and age >= INFLIGHT_STALE_SECONDS
    LOGGER.warning(
        '发现未清理的 inflight：action=%s item=%s event_ids=%s started_at=%s age=%s '
        'run_id=%s pid=%s 分类=%s%s',
        action,
        raw_item_id,
        event_ids,
        started_at,
        f'{int(age)}s' if age is not None else 'unknown',
        run_id or 'unknown',
        pid,
        'stale(旧进程)' if stale else 'current_process_leftover(当前进程残留)',
        '（已过期）' if aged else '',
    )

    if dry_run:
        LOGGER.warning('dry-run：检测到 inflight，但不写回看板也不清理状态')
        return True

    if item_id is None or item_id <= 0:
        LOGGER.warning('inflight 缺少合法的 item_id，清理标记')
        state.clear_inflight_event()
        state.save()
        return True

    if action not in ('execute', 'reply'):
        LOGGER.warning(
            'inflight 动作类型未知（%s），按有副作用执行处理，等待人类重新确认',
            action,
        )
        action = 'execute'

    group_fingerprint = str(inflight.get('fingerprint') or '')
    try:
        item = api.item(item_id)
    except BoardApiError as exc:
        if exc.status == 404:
            LOGGER.warning('inflight 引用的看板条目不存在，清理标记：item=%s', item_id)
            records = _processed_records_from_inflight(
                inflight, 'interrupted_missing_item', state.run_id
            )
            state.record_processed_events(records)
            state.clear_inflight_event()
            state.save()
            return True
        LOGGER.warning('恢复 inflight 时读取看板条目失败，将在下次轮询重试：%s', exc)
        raise

    if action == 'execute':
        marker = find_watcher_marker(item, event_ids, group_fingerprint)
        if marker:
            LOGGER.info(
                '看板已存在该 inflight 的处理记录（outcome=%s），跳过重复写回：item=%s',
                marker.get('outcome'),
                item_id,
            )
            outcome = marker.get('outcome') or 'interrupted'
        else:
            message = compose_watcher_message(
                build_inflight_interrupt_message(inflight, stale, age),
                event_ids,
                group_fingerprint,
                'interrupted',
            )
            api.respond(item_id, message, 'review')
            LOGGER.warning(
                '已向看板条目 #%s 追加执行中断说明，并置为 review/waiting_on=human',
                item_id,
            )
            outcome = 'interrupted'
        records = _processed_records_from_inflight(inflight, outcome, state.run_id)
        state.record_processed_events(records)
        state.clear_inflight_event()
        state.save()
        return True

    # Reply phase has no workspace side effects: safe to retry unless the
    # reply comment was already written to the board before the crash.
    marker = find_watcher_marker(item, event_ids, group_fingerprint)
    if marker:
        LOGGER.info(
            '回复已写回看板（outcome=%s），记录为已处理并清理 inflight：item=%s',
            marker.get('outcome'),
            item_id,
        )
        outcome = marker.get('outcome') or 'completed'
        state.record_processed_events(
            _processed_records_from_inflight(inflight, outcome, state.run_id)
        )
    else:
        LOGGER.info('回复阶段无副作用，清理 inflight 后允许事件安全重试：item=%s', item_id)
    state.clear_inflight_event()
    state.save()
    return True


def _harness_agents_for_board(board: dict) -> list[dict]:
    agents = board.get('ai_agents')
    if not isinstance(agents, list):
        return []
    result = []
    for index, agent in enumerate(agents):
        if not isinstance(agent, dict):
            continue
        if not bool(agent.get('enabled')):
            continue
        if agent.get('instance_type') != KANBAN_HARNESS_INSTANCE_TYPE:
            continue
        identity = str(agent.get('identity') or '').strip()
        if not identity:
            continue
        entry = dict(agent)
        entry['identity'] = identity
        if not entry.get('name'):
            entry['name'] = identity
        if entry.get('agent_id') is None:
            entry['agent_id'] = index + 1
        result.append(entry)

    def sort_key(agent):
        raw_id = agent.get('agent_id')
        try:
            agent_id = int(raw_id)
        except (TypeError, ValueError):
            agent_id = 0
        return (
            0 if agent.get('is_default_responder') else 1,
            agent_id,
            agent['identity'],
        )

    result.sort(key=sort_key)
    return result


def discover_kanban_boards(api: BoardApi) -> list[dict]:
    """Return initialized kanban boards that have an enabled harness agent."""
    raw_boards = api.kanban_boards()
    discovered = []
    for board in raw_boards or []:
        if not isinstance(board, dict):
            continue
        if board.get('kind') != 'kanban':
            continue
        if not bool(board.get('initialized')):
            continue
        try:
            plan_id = int(board.get('plan_id'))
            module_id = int(board.get('module_id'))
        except (TypeError, ValueError):
            continue
        if plan_id <= 0 or module_id <= 0:
            continue
        harness_agents = _harness_agents_for_board(board)
        if not harness_agents:
            continue
        entry = dict(board)
        entry['plan_id'] = plan_id
        entry['module_id'] = module_id
        entry['_harness_agents'] = harness_agents
        discovered.append(entry)
    return discovered


def _kanban_eligible_harness_agents(
    event: dict,
    agents: list[dict],
    item: dict | None,
) -> list[dict]:
    if event.get('actor') != 'human':
        return []
    if is_transfer_related_event(event):
        return []
    detail = event.get('detail')
    detail = detail if isinstance(detail, dict) else {}
    matches = []
    for agent in agents:
        mode = agent.get('trigger_mode') or 'all_events'
        identity = agent.get('identity') or ''
        if mode == 'all_events':
            matched = True
        elif mode == 'new_items':
            matched = event.get('event_type') == 'item_created'
        else:  # mention_or_assign
            mentions = detail.get('mentions') or []
            assigned = (item or {}).get('assigned_agent') or ''
            matched = (
                identity in mentions
                or assigned == identity
                or detail.get('target_identity') == identity
            )
        if matched:
            matches.append(agent)
    if not matches:
        return []
    defaults = [agent for agent in matches if agent.get('is_default_responder')]
    return defaults if defaults else matches


def select_kanban_agent_for_event(
    board: dict,
    event: dict,
    item: dict | None,
) -> dict | None:
    """Pick the single harness agent that should claim and answer an event."""
    agents = board.get('_harness_agents')
    if not isinstance(agents, list) or not agents:
        agents = _harness_agents_for_board(board)
    by_identity = {agent['identity']: agent for agent in agents}

    claimed_by = event.get('claimed_by')
    claim_status = event.get('claim_status')
    if claimed_by and claim_status == 'completed':
        return None

    raw_eligible = event.get('eligible_agents')
    if isinstance(raw_eligible, list):
        candidates = [
            by_identity[identity]
            for identity in raw_eligible
            if identity in by_identity
        ]
    else:
        candidates = _kanban_eligible_harness_agents(event, agents, item)

    if claimed_by:
        claimed_agent = by_identity.get(claimed_by)
        if not claimed_agent:
            return None
        if candidates and claimed_agent['identity'] not in {
            agent['identity'] for agent in candidates
        }:
            return None
        return claimed_agent

    if not candidates:
        return None

    def sort_key(agent):
        raw_id = agent.get('agent_id')
        try:
            agent_id = int(raw_id)
        except (TypeError, ValueError):
            agent_id = 0
        return (
            0 if agent.get('is_default_responder') else 1,
            agent_id,
            agent['identity'],
        )

    candidates.sort(key=sort_key)
    return candidates[0]


def _kanban_board_summary(board: dict) -> dict:
    keys = (
        'board_id', 'plan_id', 'module_id', 'name', 'description',
        'plan_name', 'module_name', 'scope_type', 'scope_feature',
        'scope_subtype', 'scope_display', 'scope',
    )
    return {key: board.get(key) for key in keys if key in board}


def _kanban_agent_summary(agent: dict) -> dict:
    keys = (
        'agent_id', 'name', 'identity', 'provider', 'version',
        'instance_type', 'prompt', 'trigger_mode', 'permissions',
        'can_execute_workspace', 'requires_doing_approval',
        'is_default_responder', 'enabled',
    )
    summary = {key: agent.get(key) for key in keys if key in agent}
    summary.setdefault('name', agent.get('identity'))
    summary.setdefault('identity', agent.get('identity'))
    summary.setdefault('instance_type', KANBAN_HARNESS_INSTANCE_TYPE)
    return summary


def _kanban_read_order_block() -> str:
    return '''
Read these files before answering:
- AGENTS.md
- ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/HANDOFF.md
- ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/MEMORY_PROTOCOL.md
'''.strip()


def build_kanban_reply_prompt(
    board: dict,
    agent: dict,
    item: dict,
    events: list[dict],
) -> str:
    identity = agent.get('identity') or agent.get('name') or 'ai'
    name = agent.get('name') or identity
    return f'''You are {name} (identity: {identity}), an automatic AI collaborator on a YTLA agile Kanban board.

This is an automatic READ-ONLY reply phase. A human changed a board item. Read the relevant code, understand the update, and produce the reply that the watcher will post as {identity}.

{_kanban_read_order_block()}

Board context:
{_json_block(_kanban_board_summary(board))}

AI configuration (identity, provider/version and custom instructions):
{_json_block(_kanban_agent_summary(agent))}

The triggering human update(s), in event order:
{_json_block(events)}

Current board item (including comments and event history):
{_json_block(item)}

Rules for this phase:
- Follow the AI configuration prompt above when it applies.
- Read the relevant source code before replying. Do not guess about code you have not inspected.
- This phase is read-only. Do not create, edit, delete, move, or commit files. Do not update HANDOFF.md.
- Do not call any board write API or board CLI. The watcher will post your final answer as {identity} and move the item.
- Do not implement the request yet. Analyze it and reply first.
- Answer the latest human update, using the current item's full conversation as context.
- Use the same language as the human's latest update. Be concrete and concise, and ask specific questions if needed.
- Do not wrap the whole answer in a Markdown code fence. Return only the reply text for the item comment.
- The comment author remains {identity}. The watcher will preserve "done" if the item is already done; otherwise it will set review / waiting_on=human.
'''


def build_kanban_execute_prompt(
    board: dict,
    agent: dict,
    item: dict,
    events: list[dict],
) -> str:
    identity = agent.get('identity') or agent.get('name') or 'ai'
    name = agent.get('name') or identity
    return f'''You are {name} (identity: {identity}), an automatic AI collaborator on a YTLA agile Kanban board.

This is an automatic EXECUTION phase. The human explicitly granted permission by moving this item into the approval lane (`{board_const.WATCHER_APPROVAL_STATUS}`). A reply/analysis phase may already have happened; now implement the approved task as {identity}.

{_kanban_read_order_block()}

Board context:
{_json_block(_kanban_board_summary(board))}

AI configuration (identity, provider/version and custom instructions):
{_json_block(_kanban_agent_summary(agent))}

The approval/triggering update(s):
{_json_block(events)}

Current board item (including comments and event history):
{_json_block(item)}

Rules for this phase:
- Follow the AI configuration prompt above when it applies.
- Read the relevant code first, then implement only what this item asks for.
- You may create or modify files under the project workspace {PROJECT_ROOT}.
- Do not commit, push, create branches, rewrite history, or change git remotes.
- Do not edit files outside the workspace. Do not change the board through the board API or CLI; the watcher will post your summary.
- Do not start unrelated work. If the task is ambiguous or blocked, stop and report the blocker instead of guessing.
- Run relevant tests when feasible and include the result in your summary.
- If meaningful project state changed, update HANDOFF.md following MEMORY_PROTOCOL.md. Keep it concise.
- End with a concise summary for the item comment: what changed, what was tested, and any remaining issues or decisions. The watcher will post it as {identity} and set review / waiting_on=human unless the item is already done.
'''


def kanban_action_for_events(item: dict, events: list[dict], agent: dict | None = None) -> str:
    if item.get('status') != board_const.WATCHER_APPROVAL_STATUS:
        return 'reply'
    if action_for_events(events) != 'execute':
        return 'reply'
    if agent is not None and agent.get('can_execute_workspace') is False:
        return 'reply'
    return 'execute'


def recover_kanban_inflight(
    api: BoardApi,
    state: WatcherState,
    plan_id: int,
    module_id: int,
    board: dict | None = None,
    dry_run: bool = False,
    now: datetime | None = None,
) -> bool:
    inflight = state.kanban_inflight_event(plan_id, module_id)
    if not inflight:
        return False

    action = str(inflight.get('action') or 'reply')
    raw_item_id = inflight.get('item_id')
    try:
        item_id = int(raw_item_id)
    except (TypeError, ValueError):
        item_id = None
    raw_event_ids = inflight.get('event_ids')
    if not isinstance(raw_event_ids, list):
        raw_event_ids = [inflight.get('event_id')] if inflight.get('event_id') else []
    event_ids = sorted({
        event_id for event_id in (
            _event_id_int({'event_id': raw}) for raw in raw_event_ids
        ) if event_id is not None
    })
    started_at = inflight.get('started_at')
    run_id = str(inflight.get('run_id') or '')
    pid = inflight.get('pid')
    age = inflight_age_seconds(inflight, now)
    same_process = bool(run_id) and run_id == state.run_id
    stale = not same_process
    aged = age is not None and age >= INFLIGHT_STALE_SECONDS
    LOGGER.warning(
        '发现 Kanban 看板 %s:%s 未清理的 inflight：action=%s item=%s event_ids=%s '
        'started_at=%s age=%s run_id=%s pid=%s 分类=%s%s',
        plan_id,
        module_id,
        action,
        raw_item_id,
        event_ids,
        started_at,
        f'{int(age)}s' if age is not None else 'unknown',
        run_id or 'unknown',
        pid,
        'stale(旧进程)' if stale else 'current_process_leftover(当前进程残留)',
        '（已过期）' if aged else '',
    )

    if dry_run:
        LOGGER.warning('dry-run：检测到 Kanban inflight，但不写回看板也不清理状态')
        return True

    if item_id is None or item_id <= 0:
        LOGGER.warning('Kanban inflight 缺少合法的 item_id，清理标记')
        state.clear_kanban_inflight_event(plan_id, module_id)
        state.save()
        return True

    identity = str(inflight.get('agent_identity') or '').strip()
    if not identity and isinstance(board, dict):
        agents = board.get('_harness_agents') or _harness_agents_for_board(board)
        if isinstance(agents, list) and agents:
            identity = str(agents[0].get('identity') or '').strip()
    if not identity:
        LOGGER.warning('Kanban inflight 缺少 agent_identity，清理标记')
        state.clear_kanban_inflight_event(plan_id, module_id)
        state.save()
        return True

    if action not in ('execute', 'reply'):
        LOGGER.warning(
            'Kanban inflight 动作类型未知（%s），按有副作用执行处理，等待人类重新确认',
            action,
        )
        action = 'execute'

    group_fingerprint = str(inflight.get('fingerprint') or '')
    try:
        item = api.kanban_item(plan_id, module_id, item_id)
    except BoardApiError as exc:
        if exc.status == 404:
            LOGGER.warning(
                'Kanban inflight 引用的条目不存在，清理标记：board=%s:%s item=%s',
                plan_id,
                module_id,
                item_id,
            )
            records = _processed_records_from_inflight(
                inflight, 'interrupted_missing_item', state.run_id
            )
            state.record_kanban_processed_events(plan_id, module_id, records)
            state.clear_kanban_inflight_event(plan_id, module_id)
            state.save()
            return True
        LOGGER.warning('恢复 Kanban inflight 时读取条目失败，将在下次轮询重试：%s', exc)
        raise

    response_event_id = event_ids[-1] if event_ids else None
    if action == 'execute':
        marker = find_watcher_marker(
            item, event_ids, group_fingerprint, author=identity
        )
        if marker:
            LOGGER.info(
                'Kanban 看板已存在该 inflight 的处理记录（outcome=%s），跳过重复写回：'
                'board=%s:%s item=%s',
                marker.get('outcome'),
                plan_id,
                module_id,
                item_id,
            )
            outcome = marker.get('outcome') or 'interrupted'
        else:
            message = compose_watcher_message(
                build_inflight_interrupt_message(inflight, stale, age),
                event_ids,
                group_fingerprint,
                'interrupted',
            )
            api.kanban_respond(
                plan_id,
                module_id,
                item_id,
                message,
                'review',
                identity,
                event_id=response_event_id,
            )
            LOGGER.warning(
                '已向 Kanban 看板条目 #%s 追加执行中断说明，并置为 review/waiting_on=human',
                item_id,
            )
            outcome = 'interrupted'
        records = _processed_records_from_inflight(inflight, outcome, state.run_id)
        state.record_kanban_processed_events(plan_id, module_id, records)
        state.clear_kanban_inflight_event(plan_id, module_id)
        state.save()
        return True

    # Reply phase has no workspace side effects: safe to retry unless the
    # reply comment was already written before the crash.
    marker = find_watcher_marker(
        item, event_ids, group_fingerprint, author=identity
    )
    if marker:
        LOGGER.info(
            'Kanban 回复已写回看板（outcome=%s），记录为已处理并清理 inflight：'
            'board=%s:%s item=%s',
            marker.get('outcome'),
            plan_id,
            module_id,
            item_id,
        )
        outcome = marker.get('outcome') or 'completed'
        state.record_kanban_processed_events(
            plan_id,
            module_id,
            _processed_records_from_inflight(inflight, outcome, state.run_id),
        )
    else:
        LOGGER.info(
            'Kanban 回复阶段无副作用，清理 inflight 后允许事件安全重试：board=%s:%s item=%s',
            plan_id,
            module_id,
            item_id,
        )
    state.clear_kanban_inflight_event(plan_id, module_id)
    state.save()
    return True


def handle_kanban_item(
    api: BoardApi,
    state: WatcherState,
    dsh_cli: Path,
    api_key: str | None,
    plan_id: int,
    module_id: int,
    board: dict,
    agent: dict,
    item_id: int,
    events: list[dict],
    reply_timeout: int,
    execute_timeout: int,
    dry_run: bool,
) -> None:
    identity = agent.get('identity') or ''
    try:
        item = api.kanban_item(plan_id, module_id, item_id)
    except BoardApiError as exc:
        if exc.status == 404:
            LOGGER.warning(
                'Kanban 事件引用的条目不存在，跳过：board=%s:%s item=%s',
                plan_id,
                module_id,
                item_id,
            )
            return
        raise

    action = kanban_action_for_events(item, events, agent)
    event_ids = [
        event_id for event_id in (_event_id_int(event) for event in events)
        if event_id is not None
    ]
    fingerprint = events_fingerprint(events)
    LOGGER.info(
        '处理 Kanban 看板 %s:%s 条目 #%s，AI=%s，动作=%s，触发事件=%s',
        plan_id,
        module_id,
        item_id,
        identity,
        action,
        event_ids,
    )

    existing_marker = find_watcher_marker(
        item, event_ids, fingerprint, author=identity
    )
    if existing_marker:
        LOGGER.info(
            'Kanban 已有这些事件的 Watcher 处理记录（outcome=%s），跳过重复处理：'
            'board=%s:%s item=%s events=%s',
            existing_marker.get('outcome'),
            plan_id,
            module_id,
            item_id,
            event_ids,
        )
        if not dry_run:
            state.record_kanban_processed_events(
                plan_id,
                module_id,
                _processed_event_records(
                    events,
                    action,
                    existing_marker.get('outcome') or 'completed',
                    state.run_id,
                    fingerprint,
                ),
            )
            state.save()
        return

    if dry_run:
        LOGGER.info(
            'dry-run：不会调用 DSH，也不会写回 Kanban 看板（board=%s:%s item #%s, AI=%s, action=%s）',
            plan_id,
            module_id,
            item_id,
            identity,
            action,
        )
        return

    inflight = build_inflight_record(state.run_id, item_id, action, events)
    inflight.update({
        'plan_id': plan_id,
        'module_id': module_id,
        'board_id': board.get('board_id'),
        'agent_identity': identity,
    })
    state.set_kanban_inflight_event(plan_id, module_id, inflight)
    state.save()
    LOGGER.info(
        '已写入 Kanban inflight 标记：board=%s:%s item=%s AI=%s action=%s events=%s run_id=%s',
        plan_id,
        module_id,
        item_id,
        identity,
        action,
        event_ids,
        state.run_id,
    )

    prompt = (
        build_kanban_execute_prompt(board, agent, item, events)
        if action == 'execute'
        else build_kanban_reply_prompt(board, agent, item, events)
    )
    permission_mode = 'workspace-write' if action == 'execute' else 'read-only'
    timeout = execute_timeout if action == 'execute' else reply_timeout
    response_event_id = max(event_ids) if event_ids else None

    run_started_at = now_iso()
    try:
        result = run_dsh(
            dsh_cli,
            prompt,
            permission_mode=permission_mode,
            api_key=api_key,
            timeout=timeout,
        )
        final_answer = str(result)
        result_session_id = getattr(result, 'session_id', '') or ''
        result_stream_events = getattr(result, 'stream_events', None) or []
    except DshError as exc:
        LOGGER.error(
            'DSH headless 处理 Kanban 失败 board=%s:%s item=%s AI=%s action=%s：%s',
            plan_id,
            module_id,
            item_id,
            identity,
            action,
            exc,
        )
        _audit_watcher_run(
            item=item,
            events=events,
            action=action,
            permission_mode=permission_mode,
            prompt=prompt,
            final_answer='',
            status='failed',
            error=str(exc),
            session_id=getattr(exc, 'session_id', '') or '',
            stream_events=getattr(exc, 'stream_events', None) or [],
            watcher_run_id=inflight.get('run_id') or state.run_id,
            watcher_fingerprint=fingerprint,
            started_at=run_started_at,
            ended_at=now_iso(),
        )
        try:
            fresh = api.kanban_item(plan_id, module_id, item_id)
            message = compose_watcher_message(
                error_message(
                    '自动执行失败' if action == 'execute' else '自动回应失败',
                    exc,
                ),
                event_ids,
                fingerprint,
                'failed',
            )
            api.kanban_respond(
                plan_id,
                module_id,
                item_id,
                message,
                response_status(fresh),
                identity,
                event_id=response_event_id,
            )
        except Exception as post_exc:
            LOGGER.error('Kanban 失败信息也无法写回看板：%s', post_exc)
            raise
        state.record_kanban_processed_events(
            plan_id,
            module_id,
            _processed_event_records(events, action, 'failed', state.run_id, fingerprint),
        )
        state.clear_kanban_inflight_event(plan_id, module_id)
        state.save()
        return

    _audit_watcher_run(
        item=item,
        events=events,
        action=action,
        permission_mode=permission_mode,
        prompt=prompt,
        final_answer=final_answer,
        status='completed',
        session_id=result_session_id,
        stream_events=result_stream_events,
        watcher_run_id=inflight.get('run_id') or state.run_id,
        watcher_fingerprint=fingerprint,
        started_at=run_started_at,
        ended_at=now_iso(),
    )
    message = compose_watcher_message(final_answer, event_ids, fingerprint, 'completed')
    fresh = api.kanban_item(plan_id, module_id, item_id)
    api.kanban_respond(
        plan_id,
        module_id,
        item_id,
        message,
        response_status(fresh),
        identity,
        event_id=response_event_id,
    )
    state.record_kanban_processed_events(
        plan_id,
        module_id,
        _processed_event_records(events, action, 'completed', state.run_id, fingerprint),
    )
    state.clear_kanban_inflight_event(plan_id, module_id)
    state.save()
    LOGGER.info(
        '已写回 Kanban 看板 board=%s:%s item=%s AI=%s action=%s answer_chars=%s',
        plan_id,
        module_id,
        item_id,
        identity,
        action,
        len(message),
    )


def _claim_kanban_event(
    api: BoardApi,
    plan_id: int,
    module_id: int,
    event_id: int,
    identity: str,
) -> bool:
    try:
        result = api.kanban_claim(plan_id, module_id, event_id, identity)
    except BoardApiError as exc:
        if exc.status in (404, 409):
            LOGGER.info(
                'Kanban 事件 claim 被跳过：board=%s:%s event=%s AI=%s reason=%s',
                plan_id,
                module_id,
                event_id,
                identity,
                exc,
            )
            return False
        raise
    if not result.get('claimed'):
        LOGGER.info(
            'Kanban 事件已被其他 AI 领取：board=%s:%s event=%s claimed_by=%s',
            plan_id,
            module_id,
            event_id,
            result.get('claimed_by'),
        )
        return False
    return True


def process_kanban_once(
    api: BoardApi,
    state: WatcherState,
    dsh_cli: Path,
    api_key: str | None,
    max_batch: int,
    reply_timeout: int,
    execute_timeout: int,
    dry_run: bool,
) -> bool:
    boards = discover_kanban_boards(api)
    any_more = False
    for board in boards:
        plan_id = int(board['plan_id'])
        module_id = int(board['module_id'])
        harness_agents = board.get('_harness_agents') or []
        try:
            recover_kanban_inflight(
                api, state, plan_id, module_id, board=board, dry_run=dry_run
            )
        except BoardApiError as exc:
            LOGGER.warning(
                '恢复 Kanban inflight 失败 board=%s:%s：%s（下次轮询重试）',
                plan_id,
                module_id,
                exc,
            )
            continue

        bucket = state.kanban_board_state(plan_id, module_id)
        after = int(bucket.get('cursor') or 0)
        try:
            feed = api.kanban_agent_events(plan_id, module_id, after, max_batch)
        except BoardApiError as exc:
            LOGGER.warning(
                '读取 Kanban 事件失败 board=%s:%s：%s（下次轮询重试）',
                plan_id,
                module_id,
                exc,
            )
            continue
        events = feed.get('events') or []
        latest = feed.get('latest_event_id')
        if feed.get('has_more'):
            any_more = True
        if not events:
            bucket['last_poll_at'] = now_iso()
            state.save()
            continue

        human_events = [
            event for event in events
            if isinstance(event, dict)
            and event.get('actor') == 'human'
            and not is_transfer_related_event(event)
        ]
        processed_ids = state.kanban_processed_event_ids(plan_id, module_id)
        item_groups: 'OrderedDict[int, list[dict]]' = OrderedDict()
        for event in human_events:
            event_id = _event_id_int(event)
            if event_id is None or event_id in processed_ids:
                continue
            try:
                item_id = int(event.get('item_id'))
            except (TypeError, ValueError):
                continue
            if item_id <= 0:
                continue
            item_groups.setdefault(item_id, []).append(event)

        for item_id, group in item_groups.items():
            try:
                item = api.kanban_item(plan_id, module_id, item_id)
            except BoardApiError as exc:
                if exc.status == 404:
                    LOGGER.warning(
                        'Kanban 事件引用的条目不存在，跳过：board=%s:%s item=%s',
                        plan_id,
                        module_id,
                        item_id,
                    )
                    continue
                raise

            agent_groups: 'OrderedDict[str, tuple[dict, list[dict]]]' = OrderedDict()
            for event in group:
                agent = select_kanban_agent_for_event(board, event, item)
                if not agent:
                    LOGGER.info(
                        'Kanban 事件没有匹配的 harness AI 或已被处理：board=%s:%s item=%s event=%s',
                        plan_id,
                        module_id,
                        item_id,
                        _event_id_int(event),
                    )
                    continue
                identity = agent['identity']
                if identity not in agent_groups:
                    agent_groups[identity] = (agent, [])
                agent_groups[identity][1].append(event)

            if not harness_agents:
                continue

            for identity, (agent, subset) in agent_groups.items():
                if dry_run:
                    LOGGER.info(
                        'dry-run：Kanban 看板 %s:%s 条目 #%s 有 %s 个事件将由 %s 处理，'
                        '动作=%s（不会 claim、不调用 DSH、不写回）',
                        plan_id,
                        module_id,
                        item_id,
                        len(subset),
                        identity,
                        kanban_action_for_events(item, subset, agent),
                    )
                    continue
                claimed_events = []
                for event in subset:
                    event_id = _event_id_int(event)
                    if event_id is None:
                        continue
                    if _claim_kanban_event(
                        api, plan_id, module_id, event_id, identity
                    ):
                        claimed_events.append(event)
                if not claimed_events:
                    continue
                handle_kanban_item(
                    api,
                    state,
                    dsh_cli,
                    api_key,
                    plan_id,
                    module_id,
                    board,
                    agent,
                    item_id,
                    claimed_events,
                    reply_timeout,
                    execute_timeout,
                    dry_run,
                )

        next_cursor = int(feed.get('cursor') or after)
        bucket['cursor'] = next_cursor
        bucket['last_poll_at'] = now_iso()
        state.save()
        LOGGER.info(
            'Kanban 看板 %s:%s 事件批次完成：after=%s cursor=%s latest=%s human_items=%s',
            plan_id,
            module_id,
            after,
            next_cursor,
            latest,
            len(item_groups),
        )
    return any_more


def handle_item(
    api: BoardApi,
    state: WatcherState,
    dsh_cli: Path,
    api_key: str | None,
    item_id: int,
    events: list[dict],
    reply_timeout: int,
    execute_timeout: int,
    dry_run: bool,
) -> None:
    try:
        item = api.item(item_id)
    except BoardApiError as exc:
        if exc.status == 404:
            LOGGER.warning('事件引用的看板条目不存在，跳过：item=%s', item_id)
            return
        raise

    action = action_for_events(events)
    event_ids = [
        event_id for event_id in (_event_id_int(event) for event in events)
        if event_id is not None
    ]
    fingerprint = events_fingerprint(events)
    LOGGER.info(
        '处理看板条目 #%s，动作=%s，触发事件=%s',
        item_id,
        action,
        [event.get('event_id') for event in events],
    )

    existing_marker = find_watcher_marker(item, event_ids, fingerprint)
    if existing_marker:
        LOGGER.info(
            '看板已有这些事件的 Watcher 处理记录（outcome=%s），跳过重复处理：item=%s events=%s',
            existing_marker.get('outcome'),
            item_id,
            event_ids,
        )
        if not dry_run:
            state.record_processed_events(_processed_event_records(
                events,
                action,
                existing_marker.get('outcome') or 'completed',
                state.run_id,
                fingerprint,
            ))
            state.save()
        return

    if dry_run:
        LOGGER.info('dry-run：不会调用 DSH，也不会写回看板（item #%s, action=%s）', item_id, action)
        return

    inflight = build_inflight_record(state.run_id, item_id, action, events)
    state.set_inflight_event(inflight)
    state.save()
    LOGGER.info(
        '已写入 inflight 标记：item=%s action=%s events=%s run_id=%s',
        item_id,
        action,
        event_ids,
        state.run_id,
    )

    prompt = (
        build_execute_prompt(item, events)
        if action == 'execute'
        else build_reply_prompt(item, events)
    )
    permission_mode = (
        'workspace-write'
        if action == 'execute'
        else 'read-only'
    )
    timeout = execute_timeout if action == 'execute' else reply_timeout

    run_started_at = now_iso()
    try:
        result = run_dsh(
            dsh_cli,
            prompt,
            permission_mode=permission_mode,
            api_key=api_key,
            timeout=timeout,
        )
        final_answer = str(result)
        result_session_id = getattr(result, 'session_id', '') or ''
        result_stream_events = getattr(result, 'stream_events', None) or []
    except DshError as exc:
        LOGGER.error('DSH headless 处理失败 item=%s action=%s：%s', item_id, action, exc)
        _audit_watcher_run(
            item=item,
            events=events,
            action=action,
            permission_mode=permission_mode,
            prompt=prompt,
            final_answer='',
            status='failed',
            error=str(exc),
            session_id=getattr(exc, 'session_id', '') or '',
            stream_events=getattr(exc, 'stream_events', None) or [],
            watcher_run_id=inflight.get('run_id') or state.run_id,
            watcher_fingerprint=fingerprint,
            started_at=run_started_at,
            ended_at=now_iso(),
        )
        try:
            fresh = api.item(item_id)
            message = compose_watcher_message(
                error_message(
                    '自动执行失败' if action == 'execute' else '自动回应失败',
                    exc,
                ),
                event_ids,
                fingerprint,
                'failed',
            )
            api.respond(item_id, message, response_status(fresh))
        except Exception as post_exc:
            LOGGER.error('失败信息也无法写回看板：%s', post_exc)
            raise
        state.record_processed_events(
            _processed_event_records(events, action, 'failed', state.run_id, fingerprint)
        )
        state.clear_inflight_event()
        state.save()
        return

    _audit_watcher_run(
        item=item,
        events=events,
        action=action,
        permission_mode=permission_mode,
        prompt=prompt,
        final_answer=final_answer,
        status='completed',
        session_id=result_session_id,
        stream_events=result_stream_events,
        watcher_run_id=inflight.get('run_id') or state.run_id,
        watcher_fingerprint=fingerprint,
        started_at=run_started_at,
        ended_at=now_iso(),
    )
    message = compose_watcher_message(final_answer, event_ids, fingerprint, 'completed')
    fresh = api.item(item_id)
    api.respond(item_id, message, response_status(fresh))
    state.record_processed_events(
        _processed_event_records(events, action, 'completed', state.run_id, fingerprint)
    )
    state.clear_inflight_event()
    state.save()
    LOGGER.info(
        '已写回看板 item=%s action=%s answer_chars=%s',
        item_id,
        action,
        len(message),
    )


def process_once(
    api: BoardApi,
    state: WatcherState,
    dsh_cli: Path,
    api_key: str | None,
    max_batch: int,
    reply_timeout: int,
    execute_timeout: int,
    dry_run: bool,
) -> bool:
    recover_inflight(api, state, dry_run)
    after = int(state.data.get('last_event_id') or 0)
    feed = api.events(after, max_batch)
    events = feed.get('events') or []
    latest = feed.get('latest_event_id')

    if not events:
        return False

    human_groups: 'OrderedDict[int, list[dict]]' = OrderedDict()
    for event in events:
        if event.get('actor') != 'human':
            continue
        if is_transfer_related_event(event):
            continue
        human_groups.setdefault(int(event['item_id']), []).append(event)

    processed_ids = state.processed_event_ids()
    for item_id, group in human_groups.items():
        pending_group = [
            event for event in group
            if _event_id_int(event) not in processed_ids
        ]
        skipped = len(group) - len(pending_group)
        if not pending_group:
            LOGGER.info(
                '跳过已处理事件：item=%s events=%s',
                item_id,
                [_event_id_int(event) for event in group],
            )
            continue
        if skipped:
            LOGGER.info(
                '跳过组内已处理事件：item=%s skipped=%s events=%s',
                item_id,
                skipped,
                [_event_id_int(event) for event in group if event not in pending_group],
            )
        handle_item(
            api,
            state,
            dsh_cli,
            api_key,
            item_id,
            pending_group,
            reply_timeout,
            execute_timeout,
            dry_run,
        )

    next_cursor = int(feed.get('cursor') or after)
    state.data['last_event_id'] = next_cursor
    state.data['last_poll_at'] = now_iso()
    state.save()
    LOGGER.info(
        '事件批次完成：after=%s cursor=%s latest=%s human_items=%s',
        after,
        next_cursor,
        latest,
        len(human_groups),
    )
    return bool(feed.get('has_more'))


def initialize_cursor(
    api: BoardApi,
    state: WatcherState,
    process_backlog: bool,
    dry_run: bool,
) -> None:
    if 'last_event_id' in state.data:
        return
    if process_backlog:
        state.data['last_event_id'] = 0
        LOGGER.info('首次启动：处理已有 backlog（--process-backlog）')
    else:
        feed = api.events(0, 0)
        state.data['last_event_id'] = int(feed.get('latest_event_id') or 0)
        LOGGER.info('首次启动：从最新事件开始，跳过 backlog cursor=%s', state.data['last_event_id'])
    state.data.setdefault('created_at', now_iso())
    state.save()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Watch the Harness Board and run DeepSeek Harness for human updates',
    )
    parser.add_argument('--once', action='store_true', help='poll one batch and exit')
    parser.add_argument('--dry-run', action='store_true', help='log actions without calling DSH or writing the board')
    parser.add_argument('--process-backlog', action='store_true', help='on a first run, process existing events instead of starting at the latest')
    parser.add_argument(
        '--interval',
        type=float,
        default=float(os.environ.get('HARNESS_WATCHER_INTERVAL', DEFAULT_INTERVAL)),
        help='poll interval in seconds',
    )
    parser.add_argument(
        '--max-batch',
        type=int,
        default=int(os.environ.get('HARNESS_WATCHER_BATCH', MAX_BATCH)),
        help='maximum events fetched per poll',
    )
    parser.add_argument(
        '--api-base',
        default=os.environ.get('HARNESS_BOARD_API_BASE', DEFAULT_API_BASE),
        help='Harness Board API base URL',
    )
    parser.add_argument('--state-dir', help='directory for watcher state, lock, and logs')
    parser.add_argument('--dsh-cli', help='path to the DSH CLI')
    parser.add_argument('--reply-timeout', type=int, default=DEFAULT_REPLY_TIMEOUT)
    parser.add_argument('--execute-timeout', type=int, default=DEFAULT_EXECUTE_TIMEOUT)
    parser.add_argument(
        '--idea-hour',
        type=int,
        default=int(os.environ.get('HARNESS_IDEA_HOUR', DEFAULT_IDEA_HOUR)),
        help='Asia/Shanghai hour (0-23) after which the daily idea phase may run',
    )
    parser.add_argument(
        '--idea-timeout',
        type=int,
        default=int(os.environ.get('HARNESS_IDEA_TIMEOUT', DEFAULT_IDEA_TIMEOUT)),
        help='timeout in seconds for the daily idea DSH run',
    )
    parser.add_argument(
        '--idea-retry-seconds',
        type=int,
        default=int(os.environ.get('HARNESS_IDEA_RETRY_SECONDS', DEFAULT_IDEA_RETRY_SECONDS)),
        help='minimum seconds to wait before retrying a failed daily idea phase',
    )
    parser.add_argument(
        '--audit-sync-interval',
        type=float,
        default=float(os.environ.get(
            'HARNESS_AUDIT_SYNC_INTERVAL', DEFAULT_AUDIT_SYNC_INTERVAL
        )),
        help='seconds between incremental DSH session imports into deepseek_audit (0 disables)',
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    state_dir = (
        Path(args.state_dir)
        if args.state_dir
        else Path(ytla_config.DATA_SOURCE_PATH) / 'deepseek_harness' / 'harness_board'
    )
    state_dir = state_dir.resolve()
    state_dir.mkdir(parents=True, exist_ok=True)
    setup_logging(state_dir / 'watcher.log')

    if not 0 <= args.idea_hour <= 23:
        LOGGER.error('--idea-hour 必须在 0-23 之间。')
        return 1

    try:
        dsh_cli = resolve_dsh_cli(args.dsh_cli)
    except WatcherConfigError as exc:
        LOGGER.error('%s', exc)
        return 1
    api_key, key_source = resolve_api_key()
    if not api_key and not (PROJECT_ROOT / '.env').is_file():
        LOGGER.error(
            '找不到 DEEPSEEK_API_KEY，也没有项目根目录 .env。'
            '请设置环境变量，或在 .env 中提供 key。'
        )
        return 1

    api = BoardApi(args.api_base)
    state = WatcherState(state_dir / 'watcher_state.json', dry_run=args.dry_run)
    state.load()

    LOGGER.info('Harness Board Watcher 启动')
    LOGGER.info('API=%s, DSH=%s, state=%s, key_source=%s', args.api_base, dsh_cli, state_dir, key_source)
    LOGGER.info('模式：普通人类事件=只读回应；移入 %s=批准执行', board_const.WATCHER_APPROVAL_STATUS)
    LOGGER.info('另轮询 agile/kanban 看板：只接管启用的 harness 类 AI；api 类实例留给外部调用方')
    LOGGER.info(
        '每日 idea：Asia/Shanghai %02d:00 后每日一次，最多 %s 条，失败重试间隔 %ss',
        args.idea_hour,
        MAX_DAILY_IDEAS,
        args.idea_retry_seconds,
    )

    try:
        with SingleInstanceLock(state_dir / 'watcher.lock'):
            last_audit_sync = 0.0
            while True:
                try:
                    initialize_cursor(api, state, args.process_backlog, args.dry_run)
                    has_more = process_once(
                        api,
                        state,
                        dsh_cli,
                        api_key,
                        args.max_batch,
                        args.reply_timeout,
                        args.execute_timeout,
                        args.dry_run,
                    )
                    if process_kanban_once(
                        api,
                        state,
                        dsh_cli,
                        api_key,
                        args.max_batch,
                        args.reply_timeout,
                        args.execute_timeout,
                        args.dry_run,
                    ):
                        has_more = True
                    maybe_handle_daily_ideas(
                        api,
                        state,
                        dsh_cli,
                        api_key,
                        args.idea_timeout,
                        args.idea_retry_seconds,
                        args.idea_hour,
                        args.dry_run,
                    )
                    if (
                        not args.dry_run
                        and args.audit_sync_interval > 0
                        and time.monotonic() - last_audit_sync >= args.audit_sync_interval
                    ):
                        last_audit_sync = time.monotonic()
                        _sync_audit_sessions()
                except BoardApiError as exc:
                    LOGGER.warning('看板 API 不可用：%s', exc)
                    if args.once:
                        return 2
                    time.sleep(args.interval)
                    continue
                except Exception as exc:
                    LOGGER.exception('Watcher 处理失败：%s', exc)
                    if args.once:
                        return 1
                    time.sleep(args.interval)
                    continue

                if args.once:
                    return 0
                if not has_more:
                    time.sleep(args.interval)
    except KeyboardInterrupt:
        LOGGER.info('Watcher 已停止')
        return 0
    except WatcherConfigError as exc:
        LOGGER.error('%s', exc)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
