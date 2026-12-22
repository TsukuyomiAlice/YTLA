# coding=utf-8
"""Read and normalize DSH session logs for DeepSeek Audit.

DSH stores one session per directory:

    ~/.dsh/sessions/<workspace-key>/session-<uuid>/session.v4.jsonl.zstd

The logs are newline-delimited JSON events, appended as multiple zstd frames.
This module keeps the complete meaningful trace (prompts, assistant reasoning
and text, tool calls/results, usage, model headers) and derives per-run token
aggregates and per-API-call steps.
"""

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ytla_plan import config as ytla_config

from ..const import constDeepseekAudit as const
from . import processAuditPricing as pricing
from . import processAuditRedaction as redaction


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def iso_from_ms(value) -> str | None:
    try:
        ms = int(value)
    except (TypeError, ValueError):
        return None
    try:
        return datetime.fromtimestamp(ms / 1000.0, timezone.utc).isoformat(
            timespec='milliseconds'
        ).replace('+00:00', 'Z')
    except (OverflowError, OSError, ValueError):
        return None


def normalize_usage(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    input_tokens = raw.get('inputTokens', raw.get('input_tokens', raw.get('uncachedInputTokens')))
    cache_read = raw.get('cacheReadTokens', raw.get('cache_read_tokens'))
    if cache_read is None:
        cache_read = raw.get('prompt_cache_hit_tokens', 0)
    if input_tokens is None:
        if raw.get('prompt_cache_miss_tokens') is not None:
            input_tokens = raw.get('prompt_cache_miss_tokens')
        elif raw.get('prompt_tokens') is not None:
            try:
                prompt_total = int(raw.get('prompt_tokens') or 0)
                hit_total = int(cache_read or 0)
            except (TypeError, ValueError):
                prompt_total = 0
                hit_total = 0
            input_tokens = max(0, prompt_total - hit_total)
        else:
            input_tokens = raw.get('uncached_input_tokens', 0)
    output_tokens = raw.get('outputTokens', raw.get('output_tokens', raw.get('completion_tokens', 0)))
    cache_write = raw.get('cacheWriteTokens', raw.get('cache_write_tokens', 0))
    total = raw.get('totalTokens', raw.get('total_tokens'))
    try:
        input_tokens = int(input_tokens or 0)
    except (TypeError, ValueError):
        input_tokens = 0
    try:
        cache_read = int(cache_read or 0)
    except (TypeError, ValueError):
        cache_read = 0
    try:
        output_tokens = int(output_tokens or 0)
    except (TypeError, ValueError):
        output_tokens = 0
    try:
        cache_write = int(cache_write or 0)
    except (TypeError, ValueError):
        cache_write = 0
    if total is None:
        total = input_tokens + cache_read + output_tokens + cache_write
    else:
        try:
            total = int(total)
        except (TypeError, ValueError):
            total = input_tokens + cache_read + output_tokens + cache_write
    return {
        'input_tokens': input_tokens,
        'cache_read_tokens': cache_read,
        'output_tokens': output_tokens,
        'cache_write_tokens': cache_write,
        'total_tokens': total,
    }


def aggregate_usage(steps_or_usages: list[dict]) -> dict:
    total = {
        'input_tokens': 0,
        'cache_read_tokens': 0,
        'output_tokens': 0,
        'cache_write_tokens': 0,
        'total_tokens': 0,
    }
    for item in steps_or_usages:
        usage = item.get('usage') if isinstance(item, dict) and isinstance(item.get('usage'), dict) else item
        if not isinstance(usage, dict):
            continue
        normalized = normalize_usage(usage)
        for key in total:
            total[key] += normalized[key]
    return total


def normalize_path(value) -> str:
    try:
        return os.path.normcase(os.path.normpath(os.path.abspath(str(value))))
    except (TypeError, ValueError):
        return ''


def workspace_path_default() -> str:
    return normalize_path(getattr(ytla_config, 'PROJECT_FOLDER', os.getcwd()))


def dsh_home_default() -> Path:
    override = os.environ.get(const.DSH_HOME_ENV)
    if override and override.strip():
        return Path(override.strip()).expanduser()
    return Path.home() / '.dsh'


def iter_session_files(
    dsh_home: str | Path | None = None,
    workspace_path: str | None = None,
):
    """Yield metadata dicts for DSH session files (newest first)."""
    home = Path(dsh_home) if dsh_home else dsh_home_default()
    sessions_root = home / 'sessions'
    if not sessions_root.is_dir():
        return
    target_workspace = normalize_path(workspace_path or workspace_path_default())
    entries = []
    try:
        workspace_dirs = [p for p in sessions_root.iterdir() if p.is_dir()]
    except OSError:
        return
    for workspace_dir in workspace_dirs:
        try:
            session_dirs = [p for p in workspace_dir.iterdir() if p.is_dir()]
        except OSError:
            continue
        for session_dir in session_dirs:
            for filename in const.SESSION_FILE_NAMES:
                session_file = session_dir / filename
                if not session_file.is_file():
                    continue
                try:
                    stat = session_file.stat()
                except OSError:
                    continue
                entries.append({
                    'path': session_file,
                    'session_id': session_dir.name,
                    'mtime_ns': stat.st_mtime_ns,
                    'size': stat.st_size,
                    'workspace_path': target_workspace,
                })
                break
    entries.sort(key=lambda item: item['mtime_ns'], reverse=True)
    for entry in entries[:const.SESSION_SCAN_LIMIT_DIRS]:
        yield entry


def find_session_file(
    session_id: str,
    dsh_home: str | Path | None = None,
) -> Path | None:
    if not session_id:
        return None
    home = Path(dsh_home) if dsh_home else dsh_home_default()
    sessions_root = home / 'sessions'
    if not sessions_root.is_dir():
        return None
    for workspace_dir in sessions_root.iterdir():
        if not workspace_dir.is_dir():
            continue
        session_dir = workspace_dir / session_id
        if not session_dir.is_dir():
            continue
        for filename in const.SESSION_FILE_NAMES:
            path = session_dir / filename
            if path.is_file():
                return path
    return None


def read_session_events(session_file: str | Path) -> list[dict]:
    path = Path(session_file)
    if path.name.endswith('.zstd'):
        try:
            import zstandard
        except ImportError as exc:
            raise ValueError('当前环境缺少 zstandard，无法解压 DSH 会话日志') from exc
        with path.open('rb') as handle:
            data = zstandard.ZstdDecompressor().stream_reader(handle).read()
        text = data.decode('utf-8', errors='replace')
    else:
        text = path.read_text(encoding='utf-8', errors='replace')
    events = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _content_text(content) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ''
    parts = []
    for block in content:
        if isinstance(block, dict) and block.get('type') == 'text':
            text = block.get('text')
            if isinstance(text, str) and text:
                parts.append(text)
    return ''.join(parts)


def _extract_prompt(events: list[dict]) -> str:
    for event in events:
        if event.get('type') == 'user/message':
            data = event.get('data') if isinstance(event.get('data'), dict) else {}
            text = _content_text(data.get('content'))
            if text:
                return text
    parts = []
    for event in events:
        if event.get('type') != 'agent/inbox/spliced':
            continue
        data = event.get('data') if isinstance(event.get('data'), dict) else {}
        for inserted in data.get('inserted') or []:
            if not isinstance(inserted, dict):
                continue
            text = _content_text(inserted.get('content'))
            if text:
                parts.append(text)
    return '\n\n'.join(parts)


def _extract_request_info(events: list[dict]) -> dict:
    provider = ''
    model = ''
    for event in events:
        if event.get('type') != 'request/header':
            continue
        header = ((event.get('data') or {}).get('header') or {})
        config = header.get('config') if isinstance(header, dict) else {}
        if isinstance(config, dict):
            provider = str(config.get('provider') or provider or '')
            model = str(config.get('model') or model or '')
    return {'provider': provider, 'model': model}


def _decode_json_at(text: str, marker: str):
    start = text.find(marker)
    if start < 0:
        return None
    rest = text[start + len(marker):].lstrip()
    if not rest:
        return None
    try:
        value, _ = json.JSONDecoder().raw_decode(rest)
        return value
    except ValueError:
        return None


def parse_watcher_prompt(prompt: str) -> dict | None:
    """Parse a watcher prompt into trigger metadata, or None for non-watcher prompts."""
    if not isinstance(prompt, str):
        return None
    if 'automatic worker for the YTLA Harness Board' not in prompt:
        return None
    if 'automatic EXECUTION phase' in prompt:
        trigger_source = 'watcher_execute'
        action = 'execute'
        events_marker = 'The approval/triggering update(s):'
    elif 'READ-ONLY reply phase' in prompt:
        trigger_source = 'watcher_reply'
        action = 'reply'
        events_marker = 'The triggering human update(s), in event order:'
    elif 'DAILY IDEA phase' in prompt or 'Human-agreed scope for daily ideas' in prompt:
        trigger_source = 'watcher_daily_idea'
        action = 'idea'
        events_marker = None
    else:
        trigger_source = 'watcher_reply'
        action = 'reply'
        events_marker = 'The triggering human update(s), in event order:'

    events = None
    if events_marker:
        events = _decode_json_at(prompt, events_marker)
        if not isinstance(events, list):
            events = None
    card = _decode_json_at(prompt, 'Current card (including comments):')
    if not isinstance(card, dict):
        card = None

    item_id = card.get('item_id') if card else None
    try:
        item_id = int(item_id) if item_id is not None else None
    except (TypeError, ValueError):
        item_id = None
    title = str(card.get('title') or '') if card else ''

    reason_parts = []
    if action == 'idea':
        reason_parts.append('每日想法阶段 (daily idea)')
        today = None
        for line in prompt.splitlines():
            if line.startswith('Today (Asia/Shanghai):'):
                today = line.split(':', 1)[1].strip()
                break
            if line.startswith('Ideas you may propose now:'):
                reason_parts.append(line.strip())
        if today:
            reason_parts.append(f'日期 {today}')
        reason = '；'.join(reason_parts)
    else:
        if events:
            descriptions = []
            for event in events[:4]:
                if not isinstance(event, dict):
                    continue
                event_id = event.get('event_id')
                event_type = event.get('event_type') or 'event'
                detail = event.get('detail') if isinstance(event.get('detail'), dict) else {}
                detail_bits = []
                if detail.get('from_status') or detail.get('to_status'):
                    detail_bits.append(f"{detail.get('from_status') or '?'} → {detail.get('to_status') or '?'}")
                if detail.get('title'):
                    detail_bits.append(f"标题：{detail.get('title')}")
                if detail.get('comment_id'):
                    detail_bits.append(f"评论 #{detail.get('comment_id')}")
                descriptions.append(
                    f"#{event_id} {event_type}"
                    + (f"（{'，'.join(detail_bits)}）" if detail_bits else '')
                )
            if descriptions:
                reason_parts.append('触发事件：' + '；'.join(descriptions))
        if item_id is not None:
            reason_parts.append(f'看板卡片 #{item_id}' + (f'「{title}」' if title else ''))
        if not reason_parts:
            reason_parts.append('Watcher 自动运行')
        reason = '；'.join(reason_parts)

    return {
        'trigger_source': trigger_source,
        'action': action,
        'events': events or [],
        'item_id': item_id,
        'item_title': title,
        'trigger_reason': reason,
    }


def _event_phase(event_type: str) -> str:
    if event_type in ('session',):
        return 'session'
    if event_type in ('agent/inbox/spliced', 'user/message'):
        return 'prompt'
    if event_type == 'system/message':
        return 'system'
    if event_type == 'request/header':
        return 'request'
    if event_type in ('step/start', 'step/end', 'turn/start', 'turn/end'):
        return 'status'
    if event_type == 'assistant/message':
        return 'assistant'
    if event_type == 'tool/call':
        return 'tool_call'
    if event_type == 'tool/result':
        return 'tool_result'
    if event_type.startswith('compaction'):
        return 'compaction'
    if event_type.startswith('approval'):
        return 'approval'
    if event_type.startswith('error'):
        return 'error'
    return event_type


def _sanitize_trace_payload(event: dict) -> dict:
    payload = json.loads(json.dumps(event, ensure_ascii=False, default=str))
    event_type = payload.get('type')
    data = payload.get('data')
    if not isinstance(data, dict):
        return payload
    if event_type == 'assistant/message':
        # The raw stream chunks contain timing/token-delta arrays, not content.
        # Reasoning, text, tool calls, usage, and full message are all kept.
        data.pop('stream', None)
    if event_type == 'request/header':
        header = data.get('header')
        if isinstance(header, dict) and isinstance(header.get('config'), dict):
            # The full header includes the tool schema; keep it, it describes
            # exactly what was sent to the model.
            pass
    return payload


def parse_session_events(
    events: list[dict],
    *,
    session_file: str | Path | None = None,
    mtime_ns: int = 0,
    size: int = 0,
    workspace_path: str | None = None,
    region: str | None = None,
    data_source_path: str | None = None,
    run_id: str | None = None,
    unique_key: str | None = None,
    force_source: dict | None = None,
) -> dict | None:
    """Convert DSH session events into a DB-ready audit bundle.

    Returns None when the session belongs to another workspace.
    """
    if not events:
        raise ValueError('会话日志为空')
    header = events[0] if isinstance(events[0], dict) else {}
    session_id = str(header.get('id') or header.get('sessionId') or '')
    if not session_id and session_file is not None:
        session_id = Path(session_file).parent.name
    if not session_id:
        raise ValueError('会话日志缺少 session id')
    cwd = header.get('cwd')
    target_workspace = normalize_path(workspace_path or workspace_path_default())
    if target_workspace and cwd and normalize_path(cwd) != target_workspace:
        return None

    key_literals = redaction.load_api_key_literals()
    price_config = pricing.load_price_config(data_source_path)
    prompt = _extract_prompt(events)
    request_info = _extract_request_info(events)
    provider = request_info['provider']
    model = request_info['model']
    watcher_info = parse_watcher_prompt(prompt)

    if watcher_info:
        source = 'watcher'
        trigger_source = watcher_info['trigger_source']
        action = watcher_info['action']
        trigger_reason = watcher_info['trigger_reason']
        trigger_events = watcher_info['events']
        item_id = watcher_info['item_id']
        item_title = watcher_info['item_title']
        user_name = const.DEFAULT_AGENT_USER_NAME
        user_kind = 'agent'
    else:
        source = 'dsh_gui'
        trigger_source = 'dsh_gui_session'
        action = 'session'
        trigger_reason = 'DSH GUI 会话（导入自会话日志）'
        trigger_events = []
        item_id = None
        item_title = ''
        user_name = const.default_user_name()
        user_kind = 'human'

    if isinstance(force_source, dict):
        source = force_source.get('source', source)
        trigger_source = force_source.get('trigger_source', trigger_source)
        action = force_source.get('action', action)
        trigger_reason = force_source.get('trigger_reason', trigger_reason)
        trigger_events = force_source.get('trigger_events', trigger_events)
        item_id = force_source.get('item_id', item_id)
        item_title = force_source.get('item_title', item_title)
        user_name = force_source.get('user_name', user_name)
        user_kind = force_source.get('user_kind', user_kind)

    steps: list[dict] = []
    trace: list[dict] = []
    started_ms = header.get('createdAt')
    last_ms = started_ms
    reasoning_parts: list[str] = []
    final_answer = ''
    last_turn_reason = None
    for index, event in enumerate(events):
        event_type = str(event.get('type') or 'event')
        event_time_ms = event.get('time')
        if isinstance(event_time_ms, (int, float)):
            last_ms = event_time_ms
        seq = event.get('seq')
        if not isinstance(seq, int):
            seq = index
        safe_payload = _sanitize_trace_payload(event)
        payload_json = redaction.redacted_json(safe_payload, key_literals)
        tool_name = ''
        tool_call_id = ''
        data = event.get('data') if isinstance(event.get('data'), dict) else {}
        if event_type == 'tool/call':
            tool_name = str(data.get('name') or '')
            tool_call_id = str(data.get('callId') or '')
        elif event_type == 'tool/result':
            message = data.get('message') if isinstance(data.get('message'), dict) else {}
            tool_call_id = str(message.get('toolCallId') or data.get('toolCallId') or '')
        trace.append({
            'run_id': '',
            'seq': seq,
            'event_time': iso_from_ms(event_time_ms),
            'event_type': event_type,
            'phase': _event_phase(event_type),
            'payload_json': payload_json,
            'text_text': '',
            'tool_name': tool_name,
            'tool_call_id': tool_call_id,
        })
        if event_type == 'assistant/message':
            message = data.get('message') if isinstance(data.get('message'), dict) else {}
            blocks = message.get('content') if isinstance(message.get('content'), list) else []
            reasoning_blocks = []
            text_blocks = []
            tool_calls = []
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                block_type = block.get('type')
                if block_type == 'reasoning':
                    text = block.get('text')
                    if isinstance(text, str) and text:
                        reasoning_blocks.append(text)
                elif block_type == 'text':
                    text = block.get('text')
                    if isinstance(text, str) and text:
                        text_blocks.append(text)
                elif block_type == 'tool-call':
                    tool_calls.append({
                        'id': block.get('id'),
                        'name': block.get('name'),
                        'arguments': block.get('arguments'),
                    })
            reasoning_text = '\n'.join(reasoning_blocks)
            text_content = ''.join(text_blocks)
            if reasoning_text:
                reasoning_parts.append(reasoning_text)
            if text_content:
                final_answer = text_content
            usage = normalize_usage(data.get('usage'))
            timestamp = iso_from_ms(event_time_ms)
            source_meta = message.get('source') if isinstance(message.get('source'), dict) else {}
            step_provider = str(source_meta.get('provider') or provider or '')
            step_model = str(source_meta.get('model') or model or '')
            step_cost = pricing.estimate_usage_cost(
                usage,
                step_model,
                region=region,
                config=price_config,
                data_source_path=data_source_path,
            )
            steps.append({
                'run_id': '',
                'step_index': len(steps) + 1,
                'turn': data.get('turn'),
                'step_number': data.get('step'),
                'event_seq': event.get('seq'),
                'step_type': 'assistant_message',
                'timestamp': timestamp,
                'provider': step_provider,
                'model': step_model,
                'region': step_cost['region'],
                'input_tokens': usage['input_tokens'],
                'cache_read_tokens': usage['cache_read_tokens'],
                'output_tokens': usage['output_tokens'],
                'cache_write_tokens': usage['cache_write_tokens'],
                'total_tokens': usage['total_tokens'],
                'cost_original': step_cost['cost_original'],
                'cost_cny': step_cost['cost_cny'],
                'reasoning_text': redaction.redact_text(reasoning_text, key_literals),
                'text_content': redaction.redact_text(text_content, key_literals),
                'tool_calls_json': redaction.redacted_json(tool_calls, key_literals),
                'full_message_json': redaction.redacted_json(message, key_literals),
                'usage_json': redaction.redacted_json(data.get('usage') or usage, key_literals),
            })
        elif event_type == 'turn/end':
            if isinstance(data.get('reason'), dict):
                last_turn_reason = data.get('reason')
            else:
                last_turn_reason = {'kind': str(data.get('reason') or '')}

    aggregate = aggregate_usage(steps)
    api_call_count = len(steps)
    if provider == '' and steps:
        provider = steps[-1].get('provider') or ''
    if model == '' and steps:
        model = steps[-1].get('model') or ''

    for step in steps:
        step['run_id'] = ''
    cost = pricing.estimate_usage_cost(
        aggregate,
        model,
        region=region,
        config=price_config,
        data_source_path=data_source_path,
    )
    if cost['model'] and not model:
        model = cost['model']

    status = 'completed'
    error_message = ''
    if isinstance(last_turn_reason, dict):
        kind = str(last_turn_reason.get('kind') or '')
        if kind and kind != 'completed':
            status = 'interrupted' if kind in ('aborted', 'cancelled', 'interrupted') else 'failed'
            error_message = redaction.redact_text(
                json.dumps(last_turn_reason, ensure_ascii=False, default=str),
                key_literals,
            )
        elif not kind and final_answer:
            status = 'completed'
        elif not kind and not final_answer:
            status = 'interrupted'
    elif not final_answer:
        status = 'interrupted'

    started_at = iso_from_ms(started_ms) or _utc_now_iso()
    ended_at = iso_from_ms(last_ms) or started_at
    duration_ms = 0
    try:
        if isinstance(started_ms, (int, float)) and isinstance(last_ms, (int, float)):
            duration_ms = max(0, int(last_ms - started_ms))
    except (TypeError, ValueError):
        duration_ms = 0

    now = _utc_now_iso()
    path_text = str(session_file) if session_file is not None else ''
    if not run_id:
        digest = hashlib.sha1(session_id.encode('utf-8')).hexdigest()[:24]
        run_id = f'dsh-{digest}'
    if not unique_key:
        unique_key = f'session:{session_id}'
    for step in steps:
        step['run_id'] = run_id
    for trace_item in trace:
        trace_item['run_id'] = run_id

    metadata = {
        'session_file': path_text,
        'session_created_at': started_at,
        'session_ended_at': ended_at,
        'api_call_count': api_call_count,
        'watcher_prompt': bool(watcher_info),
        'source_origin': 'session_log',
        'workspace': cwd or target_workspace,
    }
    run = {
        'run_id': run_id,
        'unique_key': unique_key,
        'source': source,
        'trigger_source': trigger_source,
        'trigger_reason': redaction.redact_text(trigger_reason, key_literals),
        'trigger_events_json': redaction.redacted_json(trigger_events, key_literals),
        'item_id': item_id,
        'item_title': redaction.redact_text(item_title, key_literals),
        'board_action': action,
        'user_name': user_name,
        'user_kind': user_kind,
        'account_id': None,
        'session_id': session_id,
        'session_link_method': 'direct',
        'permission_mode': '',
        'provider': provider,
        'model': model,
        'region': cost['region'],
        'currency': cost['currency'],
        'exchange_rate': cost['exchange_rate_to_cny'],
        'status': status,
        'error_message': error_message,
        'prompt_text': redaction.redact_text(prompt, key_literals),
        'final_answer': redaction.redact_text(final_answer, key_literals),
        'reasoning_text': redaction.redact_text('\n\n'.join(reasoning_parts), key_literals),
        'duration_ms': duration_ms,
        'started_at': started_at,
        'ended_at': ended_at,
        'created_at': now,
        'updated_at': now,
        'api_call_count': api_call_count,
        'input_tokens': aggregate['input_tokens'],
        'cache_read_tokens': aggregate['cache_read_tokens'],
        'output_tokens': aggregate['output_tokens'],
        'cache_write_tokens': aggregate['cache_write_tokens'],
        'total_tokens': aggregate['total_tokens'],
        'cost_original': cost['cost_original'],
        'cost_cny': cost['cost_cny'],
        'cost_estimated': 1,
        'price_snapshot_json': json.dumps(cost['price_snapshot'], ensure_ascii=False, default=str),
        'cost_detail_json': json.dumps({
            'currency': cost['currency'],
            'exchange_rate_to_cny': cost['exchange_rate_to_cny'],
            'cost_original': cost['cost_original'],
            'cost_cny': cost['cost_cny'],
            'categories': cost['categories'],
            'estimated': True,
        }, ensure_ascii=False, default=str),
        'metadata_json': json.dumps(metadata, ensure_ascii=False, default=str),
        'source_ref': path_text,
        'watcher_run_id': '',
        'watcher_fingerprint': '',
        'source_file': path_text,
        'source_mtime_ns': int(mtime_ns or 0),
        'source_size': int(size or 0),
    }
    return {'run': run, 'steps': steps, 'trace': trace}


def prompt_from_stream_events(stream_events: list[dict] | None) -> tuple[str, str, str]:
    """Extract (prompt, final_answer, session_id) from a DSH --json event stream."""
    prompt = ''
    final_answer = ''
    session_id = ''
    for event in stream_events or []:
        if not isinstance(event, dict):
            continue
        event_type = event.get('type')
        if event_type == 'session':
            session_id = str(event.get('sessionId') or event.get('session_id') or '')
        elif event_type == 'final':
            text = event.get('text')
            if isinstance(text, str):
                final_answer = text
        elif event_type == 'thinking':
            text = event.get('text')
            if isinstance(text, str):
                prompt += text  # only used when no session log exists
    return prompt, final_answer, session_id


def find_session_file_near_time(
    started_at: str | None,
    ended_at: str | None,
    *,
    dsh_home: str | Path | None = None,
    workspace_path: str | None = None,
    exclude_session_ids: set[str] | None = None,
) -> dict | None:
    """Find a project-workspace session file written around a run window."""
    def parse_iso(value):
        if not isinstance(value, str) or not value.strip():
            return None
        text = value.strip()
        if text.endswith('Z'):
            text = text[:-1] + '+00:00'
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    started = parse_iso(started_at)
    ended = parse_iso(ended_at) or started
    if started is None:
        return None
    lower = started - timedelta(seconds=const.TIME_WINDOW_TOLERANCE_BEFORE_SECONDS)
    upper = (ended or started) + timedelta(seconds=const.TIME_WINDOW_TOLERANCE_AFTER_SECONDS)
    exclude = exclude_session_ids or set()
    for entry in iter_session_files(dsh_home=dsh_home, workspace_path=workspace_path):
        if entry['session_id'] in exclude:
            continue
        mtime = datetime.fromtimestamp(entry['mtime_ns'] / 1e9, timezone.utc)
        if lower <= mtime <= upper:
            return entry
    return None
