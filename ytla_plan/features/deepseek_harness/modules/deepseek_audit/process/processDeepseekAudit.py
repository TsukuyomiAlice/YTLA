# coding=utf-8
"""Business logic for DeepSeek Audit.

Records every DeepSeek usage in the YTLA project:

* Watcher headless DSH runs (reply / execute / daily idea), linked directly
  through the ``--json`` session event (time-window fallback when unavailable);
* DSH GUI sessions in this project workspace, imported incrementally from
  ``~/.dsh/sessions`` and historical logs;
* Project code paths that call the DeepSeek API directly.

One run stores task/trigger metadata, user fields, full prompt/reasoning/tool
trace, per-API-call steps, token totals, and an estimated regional cost with a
price snapshot. Only API keys are redacted before writing.
"""

import hashlib
import json
import logging
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from ytla_plan import config as ytla_config

from ..const import constDeepseekAudit as const
from ..dao import daoDeepseekAudit as dao
from . import processAuditPricing as pricing
from . import processAuditRedaction as redaction
from . import processAuditSessions as sessions

LOGGER = logging.getLogger('deepseek_audit')

_last_sync_summary: dict | None = None


class AuditValidationError(ValueError):
    """A query or payload field failed validation."""


class AuditNotFoundError(LookupError):
    """A run was not found."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _new_run_id(prefix: str = 'audit') -> str:
    return f'{prefix}-{uuid.uuid4().hex}'


def _parse_iso(value) -> datetime | None:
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


def _duration_ms(started_at, ended_at) -> int:
    started = _parse_iso(started_at)
    ended = _parse_iso(ended_at)
    if started is None or ended is None:
        return 0
    return max(0, int((ended - started).total_seconds() * 1000))


def _normalize_usage(raw) -> dict:
    return sessions.normalize_usage(raw)


def _watcher_trigger_reason(action: str, item: dict | None, events: list[dict]) -> str:
    if action == 'idea':
        return '每日想法阶段 (daily idea)'
    parts = []
    if events:
        descriptions = []
        for event in events[:4]:
            if not isinstance(event, dict):
                continue
            event_id = event.get('event_id')
            event_type = event.get('event_type') or 'event'
            detail = event.get('detail') if isinstance(event.get('detail'), dict) else {}
            bits = []
            if detail.get('from_status') or detail.get('to_status'):
                bits.append(f"{detail.get('from_status') or '?'} → {detail.get('to_status') or '?'}")
            if detail.get('title'):
                bits.append(f"标题：{detail.get('title')}")
            if detail.get('comment_id'):
                bits.append(f"评论 #{detail.get('comment_id')}")
            descriptions.append(
                f"#{event_id} {event_type}" + (f"（{'，'.join(bits)}）" if bits else '')
            )
        if descriptions:
            parts.append('触发事件：' + '；'.join(descriptions))
    if isinstance(item, dict):
        item_id = item.get('item_id')
        title = item.get('title') or ''
        if item_id is not None:
            parts.append(f'看板卡片 #{item_id}' + (f'「{title}」' if title else ''))
    if not parts:
        parts.append('Watcher 自动运行')
    return '；'.join(parts)


def _redact_events(events, key_literals) -> list:
    if not isinstance(events, list):
        return []
    safe = redaction.redact_value(events, key_literals)
    return safe if isinstance(safe, list) else []


def _stream_trace_and_steps(
    stream_events: list[dict] | None,
    *,
    model: str,
    region: str | None,
    data_source_path: str | None,
    key_literals: list[str],
) -> tuple[list[dict], list[dict], str]:
    """Fallback when the session log is unavailable but --json events exist."""
    trace: list[dict] = []
    steps: list[dict] = []
    reasoning_parts: list[str] = []
    for index, event in enumerate(stream_events or []):
        if not isinstance(event, dict):
            continue
        event_type = str(event.get('type') or 'event')
        phase_map = {
            'session': 'session',
            'status': 'status',
            'thinking': 'assistant',
            'text': 'assistant',
            'tool_call': 'tool_call',
            'tool_result': 'tool_result',
            'error': 'error',
            'final': 'final',
        }
        tool_name = event.get('tool') if event_type == 'tool_call' else ''
        tool_call_id = event.get('callId') or ''
        trace.append({
            'run_id': '',
            'seq': index,
            'event_time': None,
            'event_type': event_type,
            'phase': phase_map.get(event_type, event_type),
            'payload_json': redaction.redacted_json(event, key_literals),
            'text_text': '',
            'tool_name': str(tool_name or ''),
            'tool_call_id': str(tool_call_id or ''),
        })
        if event_type == 'thinking':
            text = event.get('text')
            if isinstance(text, str) and text:
                reasoning_parts.append(text)
        elif event_type == 'status' and event.get('phase') == 'step_end':
            usage = _normalize_usage(event.get('usage'))
            cost = pricing.estimate_usage_cost(
                usage, model, region=region, data_source_path=data_source_path
            )
            steps.append({
                'run_id': '',
                'step_index': len(steps) + 1,
                'turn': event.get('turn'),
                'step_number': event.get('step'),
                'event_seq': None,
                'step_type': 'assistant_message',
                'timestamp': None,
                'provider': '',
                'model': model,
                'region': cost['region'],
                'input_tokens': usage['input_tokens'],
                'cache_read_tokens': usage['cache_read_tokens'],
                'output_tokens': usage['output_tokens'],
                'cache_write_tokens': usage['cache_write_tokens'],
                'total_tokens': usage['total_tokens'],
                'cost_original': cost['cost_original'],
                'cost_cny': cost['cost_cny'],
                'reasoning_text': redaction.redact_text(
                    '\n'.join(reasoning_parts), key_literals
                ),
                'text_content': '',
                'tool_calls_json': '[]',
                'full_message_json': '{}',
                'usage_json': redaction.redacted_json(event.get('usage') or {}, key_literals),
            })
    return trace, steps, '\n\n'.join(reasoning_parts)


def _finalize_costs(
    usage: dict,
    model: str,
    *,
    region: str | None,
    data_source_path: str | None,
) -> dict:
    return pricing.estimate_usage_cost(
        usage, model, region=region, data_source_path=data_source_path
    )


def _attach_trace_run(rows: list[dict], run_id: str) -> None:
    for row in rows:
        row['run_id'] = run_id


def record_watcher_run(
    *,
    item: dict | None,
    events: list[dict],
    action: str,
    permission_mode: str,
    prompt: str,
    final_answer: str = '',
    status: str = 'completed',
    error: str = '',
    session_id: str | None = None,
    stream_events: list[dict] | None = None,
    watcher_run_id: str = '',
    watcher_fingerprint: str = '',
    started_at: str | None = None,
    ended_at: str | None = None,
    region: str | None = None,
    data_source_path: str | None = None,
    dsh_home: str | Path | None = None,
    workspace_path: str | None = None,
    allow_time_window: bool = True,
) -> dict:
    """Record one Watcher DSH run and return a small summary."""
    key_literals = redaction.load_api_key_literals()
    now = _utc_now_iso()
    started_at = started_at or now
    ended_at = ended_at or now
    item = item if isinstance(item, dict) else {}
    events = events if isinstance(events, list) else []
    item_id = item.get('item_id')
    try:
        item_id = int(item_id) if item_id is not None else None
    except (TypeError, ValueError):
        item_id = None
    item_title = redaction.redact_text(str(item.get('title') or ''), key_literals)
    trigger_events = _redact_events(events, key_literals)
    trigger_reason = redaction.redact_text(
        _watcher_trigger_reason(action, item, events), key_literals
    )
    if action == 'execute':
        trigger_source = 'watcher_execute'
    elif action == 'idea':
        trigger_source = 'watcher_daily_idea'
    else:
        action = 'reply'
        trigger_source = 'watcher_reply'
    source = 'watcher'

    existing = dao.get_run_by_session_id(session_id) if session_id else None
    run_id = existing['RUN_ID'] if existing else _new_run_id('watch')
    unique_key = existing['UNIQUE_KEY'] if existing else (
        f'session:{session_id}' if session_id else
        f"watcher:{watcher_run_id}:{action}:{item_id}:{watcher_fingerprint}:{started_at}"
    )

    parsed_bundle = None
    session_file = None
    session_link_method = 'unmatched'
    if session_id:
        try:
            session_file = sessions.find_session_file(session_id, dsh_home=dsh_home)
        except Exception:
            session_file = None
        if session_file is not None:
            try:
                session_events = sessions.read_session_events(session_file)
                stat = session_file.stat()
                parsed_bundle = sessions.parse_session_events(
                    session_events,
                    session_file=session_file,
                    mtime_ns=stat.st_mtime_ns,
                    size=stat.st_size,
                    workspace_path=workspace_path,
                    region=region,
                    data_source_path=data_source_path,
                    run_id=run_id,
                    unique_key=unique_key,
                    force_source={
                        'source': source,
                        'trigger_source': trigger_source,
                        'action': action,
                        'trigger_reason': trigger_reason,
                        'trigger_events': trigger_events,
                        'item_id': item_id,
                        'item_title': item_title,
                        'user_name': const.DEFAULT_AGENT_USER_NAME,
                        'user_kind': 'agent',
                    },
                )
                if parsed_bundle is not None:
                    session_link_method = 'direct'
            except Exception as exc:
                LOGGER.warning('读取 DSH 会话日志失败 session=%s：%s', session_id, exc)

    if parsed_bundle is None and not session_id and allow_time_window:
        try:
            candidate = sessions.find_session_file_near_time(
                started_at,
                ended_at,
                dsh_home=dsh_home,
                workspace_path=workspace_path,
            )
        except Exception:
            candidate = None
        if candidate is not None:
            try:
                candidate_events = sessions.read_session_events(candidate['path'])
                candidate_bundle = sessions.parse_session_events(
                    candidate_events,
                    session_file=candidate['path'],
                    mtime_ns=candidate['mtime_ns'],
                    size=candidate['size'],
                    workspace_path=workspace_path,
                    region=region,
                    data_source_path=data_source_path,
                    run_id=run_id,
                    unique_key=f"session:{candidate['session_id']}",
                    force_source={
                        'source': source,
                        'trigger_source': trigger_source,
                        'action': action,
                        'trigger_reason': trigger_reason,
                        'trigger_events': trigger_events,
                        'item_id': item_id,
                        'item_title': item_title,
                        'user_name': const.DEFAULT_AGENT_USER_NAME,
                        'user_kind': 'agent',
                    },
                )
                if candidate_bundle is not None:
                    expected_prompt = redaction.redact_text(prompt or '', key_literals)
                    actual_prompt = candidate_bundle['run'].get('prompt_text') or ''
                    if expected_prompt and actual_prompt and (
                        actual_prompt == expected_prompt
                        or actual_prompt[:300] == expected_prompt[:300]
                    ):
                        session_id = candidate['session_id']
                        run_id = candidate_bundle['run']['run_id']
                        unique_key = candidate_bundle['run']['unique_key']
                        parsed_bundle = candidate_bundle
                        session_link_method = 'time_window'
                        session_file = candidate['path']
            except Exception as exc:
                LOGGER.warning('时间窗口关联 DSH 会话失败：%s', exc)

    if parsed_bundle is None:
        trace_events, steps, stream_reasoning = _stream_trace_and_steps(
            stream_events,
            model=str(item.get('model') or ''),
            region=region,
            data_source_path=data_source_path,
            key_literals=key_literals,
        )
        _attach_trace_run(trace_events, run_id)
        for step in steps:
            step['run_id'] = run_id
        usage = sessions.aggregate_usage(steps)
        cost = _finalize_costs(
            usage, '', region=region, data_source_path=data_source_path
        )
        model = cost['model'] or ''
        provider = ''
        reasoning_text = stream_reasoning
        status_value = status if status else ('completed' if not error else 'failed')
        error_message = redaction.redact_text(error or '', key_literals)
        prompt_text = redaction.redact_text(prompt or '', key_literals)
        final_text = redaction.redact_text(final_answer or '', key_literals)
        if not trace_events:
            trace_events = [
                {
                    'run_id': run_id,
                    'seq': 0,
                    'event_time': started_at,
                    'event_type': 'watcher_prompt',
                    'phase': 'prompt',
                    'payload_json': redaction.redacted_json(
                        {'prompt': prompt or '', 'trigger_events': trigger_events},
                        key_literals,
                    ),
                    'text_text': '',
                    'tool_name': '',
                    'tool_call_id': '',
                },
                {
                    'run_id': run_id,
                    'seq': 1,
                    'event_time': ended_at,
                    'event_type': 'watcher_error' if error else 'watcher_final',
                    'phase': 'error' if error else 'final',
                    'payload_json': redaction.redacted_json(
                        {'error': error or '', 'final_answer': final_answer or ''},
                        key_literals,
                    ),
                    'text_text': '',
                    'tool_name': '',
                    'tool_call_id': '',
                },
            ]
        metadata = {
            'recording_mode': 'watcher',
            'session_log_found': False,
            'stream_events_available': bool(stream_events),
        }
        created_at = now
        ended = ended_at
        run = {
            'run_id': run_id,
            'unique_key': unique_key,
            'source': source,
            'trigger_source': trigger_source,
            'trigger_reason': trigger_reason,
            'trigger_events_json': json.dumps(trigger_events, ensure_ascii=False, default=str),
            'item_id': item_id,
            'item_title': item_title,
            'board_action': action,
            'user_name': const.DEFAULT_AGENT_USER_NAME,
            'user_kind': 'agent',
            'account_id': None,
            'session_id': session_id,
            'session_link_method': session_link_method,
            'permission_mode': permission_mode or '',
            'provider': provider,
            'model': model,
            'region': cost['region'],
            'currency': cost['currency'],
            'exchange_rate': cost['exchange_rate_to_cny'],
            'status': status_value,
            'error_message': error_message,
            'prompt_text': prompt_text,
            'final_answer': final_text,
            'reasoning_text': redaction.redact_text(reasoning_text, key_literals),
            'duration_ms': _duration_ms(started_at, ended),
            'started_at': started_at,
            'ended_at': ended,
            'created_at': created_at,
            'updated_at': now,
            'api_call_count': len(steps),
            'input_tokens': usage['input_tokens'],
            'cache_read_tokens': usage['cache_read_tokens'],
            'output_tokens': usage['output_tokens'],
            'cache_write_tokens': usage['cache_write_tokens'],
            'total_tokens': usage['total_tokens'],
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
            'source_ref': str(session_file) if session_file else '',
            'watcher_run_id': watcher_run_id or '',
            'watcher_fingerprint': watcher_fingerprint or '',
            'source_file': str(session_file) if session_file else '',
            'source_mtime_ns': 0,
            'source_size': 0,
        }
    else:
        run = parsed_bundle['run']
        steps = parsed_bundle['steps']
        trace = parsed_bundle['trace']
        run['run_id'] = run_id
        run['unique_key'] = unique_key
        if existing:
            run['created_at'] = existing.get('CREATED_AT') or run['created_at']
        run['source'] = source
        run['trigger_source'] = trigger_source
        run['trigger_reason'] = trigger_reason
        run['trigger_events_json'] = json.dumps(trigger_events, ensure_ascii=False, default=str)
        run['item_id'] = item_id
        run['item_title'] = item_title
        run['board_action'] = action
        run['user_name'] = const.DEFAULT_AGENT_USER_NAME
        run['user_kind'] = 'agent'
        run['session_link_method'] = session_link_method
        run['permission_mode'] = permission_mode or ''
        run['watcher_run_id'] = watcher_run_id or ''
        run['watcher_fingerprint'] = watcher_fingerprint or ''
        if prompt:
            run['prompt_text'] = redaction.redact_text(prompt, key_literals)
        if final_answer:
            run['final_answer'] = redaction.redact_text(final_answer, key_literals)
        if status == 'failed' or error:
            run['status'] = 'failed' if status != 'running' else status
            run['error_message'] = redaction.redact_text(
                error or run.get('error_message') or '', key_literals
            )
        elif status in ('running', 'interrupted'):
            run['status'] = status
        metadata = json.loads(run.get('metadata_json') or '{}') if isinstance(run.get('metadata_json'), str) else (run.get('metadata_json') or {})
        metadata.update({
            'recording_mode': 'watcher',
            'session_link_method': session_link_method,
            'stream_events_available': bool(stream_events),
        })
        run['metadata_json'] = json.dumps(metadata, ensure_ascii=False, default=str)
        run['updated_at'] = now
        _attach_trace_run(trace, run_id)
        for step in steps:
            step['run_id'] = run_id

    if parsed_bundle is None:
        trace = trace_events
    dao.upsert_run_bundle(run, steps, trace)
    return {
        'ok': True,
        'run_id': run_id,
        'session_id': session_id,
        'session_link_method': session_link_method,
        'api_call_count': run.get('api_call_count', 0),
        'usage': {
            'input_tokens': run.get('input_tokens', 0),
            'cache_read_tokens': run.get('cache_read_tokens', 0),
            'output_tokens': run.get('output_tokens', 0),
            'cache_write_tokens': run.get('cache_write_tokens', 0),
            'total_tokens': run.get('total_tokens', 0),
        },
        'cost_cny': run.get('cost_cny', 0),
    }


def _infer_call_site() -> tuple[str, list[dict]]:
    frames = []
    try:
        frame = sys._getframe(1)
    except ValueError:
        return '直接 API 调用', []
    while frame is not None and len(frames) < 5:
        filename = frame.f_code.co_filename or ''
        normalized = filename.replace('\\', '/')
        skip = (
            'deepseek_audit' in normalized
            or normalized.endswith('/ytla_ai/deepseek/audit_bridge.py')
            or normalized.endswith('/deepseek/audit_bridge.py')
            or 'apiDeepseekHttp' in normalized
            or 'apiDeepseekOpenai' in normalized
            or normalized.endswith('/ytla_ai/deepseek/caller.py')
            or normalized.startswith('<')
            or 'site-packages' in normalized
            or '/venv/' in normalized
        )
        if not skip:
            frames.append({
                'file': filename,
                'line': frame.f_lineno,
                'function': frame.f_code.co_name,
            })
            frame = frame.f_back
            # Keep walking to collect a few caller frames once we found the first.
            continue
        frame = frame.f_back
    if not frames:
        return '项目内直接 API 调用', []
    first = frames[0]
    file_name = os.path.basename(first['file'])
    reason = f"项目内直接 API 调用：{file_name}:{first['line']} {first['function']}()"
    return reason, frames


def record_direct_api_call(
    *,
    trigger_source: str,
    model: str | None,
    messages=None,
    final_answer: str = '',
    reasoning_text: str = '',
    usage: dict | None = None,
    status: str = 'completed',
    error: str = '',
    request_payload: dict | None = None,
    response_payload: dict | None = None,
    started_at: str | None = None,
    ended_at: str | None = None,
    user_name: str | None = None,
    user_kind: str = 'human',
    trigger_reason: str | None = None,
    metadata: dict | None = None,
    region: str | None = None,
    data_source_path: str | None = None,
) -> str | None:
    """Record one direct DeepSeek API call. Never raises to the caller."""
    try:
        key_literals = redaction.load_api_key_literals()
        now = _utc_now_iso()
        started_at = started_at or now
        ended_at = ended_at or now
        call_site_reason, call_frames = _infer_call_site()
        reason = redaction.redact_text(trigger_reason or call_site_reason, key_literals)
        normalized_usage = _normalize_usage(usage)
        cost = _finalize_costs(
            normalized_usage,
            str(model or ''),
            region=region,
            data_source_path=data_source_path,
        )
        run_id = _new_run_id('api')
        unique_key = f'direct_api:{uuid.uuid4().hex}'
        prompt_text = redaction.redacted_json(messages, key_literals) if messages is not None else ''
        final_text = redaction.redact_text(final_answer or '', key_literals)
        reasoning = redaction.redact_text(reasoning_text or '', key_literals)
        error_text = redaction.redact_text(error or '', key_literals)
        status_value = status or ('failed' if error else 'completed')
        request_event = {
            'run_id': run_id,
            'seq': 0,
            'event_time': started_at,
            'event_type': 'request',
            'phase': 'request',
            'payload_json': redaction.redacted_json(
                request_payload if request_payload is not None else {
                    'model': model,
                    'messages': messages,
                },
                key_literals,
            ),
            'text_text': '',
            'tool_name': '',
            'tool_call_id': '',
        }
        response_event = {
            'run_id': run_id,
            'seq': 1,
            'event_time': ended_at,
            'event_type': 'error' if error else 'response',
            'phase': 'error' if error else 'assistant',
            'payload_json': redaction.redacted_json(
                response_payload if response_payload is not None else {
                    'content': final_answer or '',
                    'reasoning_content': reasoning_text or '',
                    'usage': usage or {},
                    'error': error or '',
                },
                key_literals,
            ),
            'text_text': '',
            'tool_name': '',
            'tool_call_id': '',
        }
        step = {
            'run_id': run_id,
            'step_index': 1,
            'turn': 1,
            'step_number': 1,
            'event_seq': None,
            'step_type': 'direct_api_call',
            'timestamp': ended_at,
            'provider': 'deepseek',
            'model': str(model or cost['model'] or ''),
            'region': cost['region'],
            'input_tokens': normalized_usage['input_tokens'],
            'cache_read_tokens': normalized_usage['cache_read_tokens'],
            'output_tokens': normalized_usage['output_tokens'],
            'cache_write_tokens': normalized_usage['cache_write_tokens'],
            'total_tokens': normalized_usage['total_tokens'],
            'cost_original': cost['cost_original'],
            'cost_cny': cost['cost_cny'],
            'reasoning_text': reasoning,
            'text_content': final_text,
            'tool_calls_json': '[]',
            'full_message_json': redaction.redacted_json(
                {
                    'role': 'assistant',
                    'content': final_answer or '',
                    'reasoning_content': reasoning_text or '',
                },
                key_literals,
            ),
            'usage_json': redaction.redacted_json(usage or normalized_usage, key_literals),
        }
        meta = dict(metadata) if isinstance(metadata, dict) else {}
        meta.update({
            'recording_mode': 'direct_api',
            'call_site': call_frames,
        })
        run = {
            'run_id': run_id,
            'unique_key': unique_key,
            'source': 'direct_api',
            'trigger_source': trigger_source,
            'trigger_reason': reason,
            'trigger_events_json': json.dumps(call_frames, ensure_ascii=False, default=str),
            'item_id': None,
            'item_title': '',
            'board_action': 'api_call',
            'user_name': user_name or const.default_user_name(),
            'user_kind': user_kind,
            'account_id': None,
            'session_id': None,
            'session_link_method': 'direct_api',
            'permission_mode': '',
            'provider': 'deepseek',
            'model': str(model or cost['model'] or ''),
            'region': cost['region'],
            'currency': cost['currency'],
            'exchange_rate': cost['exchange_rate_to_cny'],
            'status': status_value,
            'error_message': error_text,
            'prompt_text': prompt_text,
            'final_answer': final_text,
            'reasoning_text': reasoning,
            'duration_ms': _duration_ms(started_at, ended_at),
            'started_at': started_at,
            'ended_at': ended_at,
            'created_at': now,
            'updated_at': now,
            'api_call_count': 1,
            'input_tokens': normalized_usage['input_tokens'],
            'cache_read_tokens': normalized_usage['cache_read_tokens'],
            'output_tokens': normalized_usage['output_tokens'],
            'cache_write_tokens': normalized_usage['cache_write_tokens'],
            'total_tokens': normalized_usage['total_tokens'],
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
            'metadata_json': json.dumps(meta, ensure_ascii=False, default=str),
            'source_ref': f"{call_frames[0]['file']}:{call_frames[0]['line']}" if call_frames else '',
            'watcher_run_id': '',
            'watcher_fingerprint': '',
            'source_file': '',
            'source_mtime_ns': 0,
            'source_size': 0,
        }
        dao.upsert_run_bundle(run, [step], [request_event, response_event])
        return run_id
    except Exception as exc:
        LOGGER.warning('记录直接 DeepSeek API 调用审计失败（不影响调用）：%s', exc)
        return None


def sync_sessions(
    *,
    data_source_path: str | None = None,
    dsh_home: str | Path | None = None,
    workspace_path: str | None = None,
    force: bool = False,
    session_file: str | Path | None = None,
) -> dict:
    """Incrementally import project-workspace DSH sessions (also historical)."""
    global _last_sync_summary
    summary = {
        'scanned': 0,
        'imported': 0,
        'updated': 0,
        'skipped': 0,
        'skipped_other_workspace': 0,
        'errors': 0,
        'error_details': [],
        'started_at': _utc_now_iso(),
        'finished_at': None,
    }
    if session_file is not None:
        path = Path(session_file)
        stat = path.stat()
        entries = [{
            'path': path,
            'session_id': path.parent.name,
            'mtime_ns': stat.st_mtime_ns,
            'size': stat.st_size,
        }]
    else:
        entries = list(sessions.iter_session_files(
            dsh_home=dsh_home,
            workspace_path=workspace_path,
        ))

    for entry in entries:
        summary['scanned'] += 1
        session_id = entry['session_id']
        try:
            existing = dao.get_run_by_session_id(session_id)
            if existing is not None and not force:
                same_file = (
                    str(existing.get('SOURCE_FILE') or '') == str(entry['path'])
                    and int(existing.get('SOURCE_MTIME_NS') or 0) == int(entry['mtime_ns'])
                    and int(existing.get('SOURCE_SIZE') or 0) == int(entry['size'])
                )
                if same_file:
                    summary['skipped'] += 1
                    continue
            raw_events = sessions.read_session_events(entry['path'])
            if not raw_events:
                summary['errors'] += 1
                summary['error_details'].append({
                    'session_id': session_id,
                    'error': '会话日志为空或无法解析',
                })
                continue
            header_cwd = raw_events[0].get('cwd') if isinstance(raw_events[0], dict) else None
            target_workspace = sessions.normalize_path(
                workspace_path or sessions.workspace_path_default()
            )
            if target_workspace and header_cwd and sessions.normalize_path(header_cwd) != target_workspace:
                summary['skipped_other_workspace'] += 1
                continue
            run_id = existing['RUN_ID'] if existing else None
            unique_key = existing['UNIQUE_KEY'] if existing else f'session:{session_id}'
            force_source = None
            if existing and existing.get('SOURCE') == 'watcher':
                existing_events = existing.get('TRIGGER_EVENTS_JSON') or '[]'
                try:
                    parsed_events = json.loads(existing_events)
                except ValueError:
                    parsed_events = []
                force_source = {
                    'source': 'watcher',
                    'trigger_source': existing.get('TRIGGER_SOURCE'),
                    'action': existing.get('BOARD_ACTION'),
                    'trigger_reason': existing.get('TRIGGER_REASON'),
                    'trigger_events': parsed_events,
                    'item_id': existing.get('ITEM_ID'),
                    'item_title': existing.get('ITEM_TITLE'),
                    'user_name': existing.get('USER_NAME') or const.DEFAULT_AGENT_USER_NAME,
                    'user_kind': existing.get('USER_KIND') or 'agent',
                }
            bundle = sessions.parse_session_events(
                raw_events,
                session_file=entry['path'],
                mtime_ns=entry['mtime_ns'],
                size=entry['size'],
                workspace_path=workspace_path,
                data_source_path=data_source_path,
                run_id=run_id,
                unique_key=unique_key,
                force_source=force_source,
            )
            if bundle is None:
                summary['skipped_other_workspace'] += 1
                continue
            run = bundle['run']
            if existing:
                if existing.get('SOURCE') == 'watcher':
                    run['source'] = existing.get('SOURCE') or run['source']
                    run['trigger_source'] = existing.get('TRIGGER_SOURCE') or run['trigger_source']
                    run['board_action'] = existing.get('BOARD_ACTION') or run['board_action']
                    run['trigger_reason'] = existing.get('TRIGGER_REASON') or run['trigger_reason']
                    run['item_id'] = existing.get('ITEM_ID')
                    run['item_title'] = existing.get('ITEM_TITLE') or ''
                    run['permission_mode'] = existing.get('PERMISSION_MODE') or ''
                    run['watcher_run_id'] = existing.get('WATCHER_RUN_ID') or ''
                    run['watcher_fingerprint'] = existing.get('WATCHER_FINGERPRINT') or ''
                    run['session_link_method'] = existing.get('SESSION_LINK_METHOD') or run['session_link_method']
                    if existing.get('STATUS') == 'failed':
                        run['status'] = 'failed'
                        run['error_message'] = existing.get('ERROR_MESSAGE') or run.get('error_message') or ''
                    run['created_at'] = existing.get('CREATED_AT') or run['created_at']
                    try:
                        existing_meta = json.loads(existing.get('METADATA_JSON') or '{}')
                    except ValueError:
                        existing_meta = {}
                    try:
                        new_meta = json.loads(run.get('metadata_json') or '{}')
                    except ValueError:
                        new_meta = {}
                    merged = dict(new_meta)
                    merged.update(existing_meta)
                    merged['session_synced_at'] = _utc_now_iso()
                    run['metadata_json'] = json.dumps(merged, ensure_ascii=False, default=str)
                else:
                    run['created_at'] = existing.get('CREATED_AT') or run['created_at']
            else:
                run['created_at'] = run['created_at']
                try:
                    meta = json.loads(run.get('metadata_json') or '{}')
                except ValueError:
                    meta = {}
                meta['historical_backfill'] = True
                run['metadata_json'] = json.dumps(meta, ensure_ascii=False, default=str)
            dao.upsert_run_bundle(run, bundle['steps'], bundle['trace'])
            if existing:
                summary['updated'] += 1
            else:
                summary['imported'] += 1
        except Exception as exc:
            summary['errors'] += 1
            if len(summary['error_details']) < 20:
                summary['error_details'].append({
                    'session_id': session_id,
                    'error': str(exc),
                })
    summary['finished_at'] = _utc_now_iso()
    _last_sync_summary = summary
    return summary


def _positive_int(value, label: str, default=None, maximum=None) -> int | None:
    if value is None or value == '':
        return default
    if isinstance(value, bool):
        raise AuditValidationError(f'{label} 必须是整数')
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise AuditValidationError(f'{label} 必须是整数')
    if number < 0:
        raise AuditValidationError(f'{label} 不能小于 0')
    if maximum is not None and number > maximum:
        number = maximum
    return number


def _validate_filters(params: dict | None) -> dict:
    params = params if isinstance(params, dict) else {}
    filters = {}
    source = params.get('source')
    if source:
        if source not in const.SOURCES:
            raise AuditValidationError(f'source 必须是 {", ".join(const.SOURCES)} 之一')
        filters['source'] = source
    status = params.get('status')
    if status:
        if status not in const.STATUSES:
            raise AuditValidationError(f'status 必须是 {", ".join(const.STATUSES)} 之一')
        filters['status'] = status
    trigger_source = params.get('trigger_source')
    if trigger_source:
        filters['trigger_source'] = str(trigger_source)
    for key in ('model', 'user', 'session_id'):
        value = params.get(key)
        if value:
            filters[key] = str(value).strip()
    item_id = params.get('item_id')
    if item_id not in (None, ''):
        parsed = _positive_int(item_id, 'item_id')
        if parsed is None or parsed <= 0:
            raise AuditValidationError('item_id 必须是大于 0 的整数')
        filters['item_id'] = parsed
    for key in ('started_after', 'started_before'):
        value = params.get(key)
        if value:
            if _parse_iso(value) is None:
                raise AuditValidationError(f'{key} 必须是 ISO 时间')
            filters[key] = str(value).strip()
    q = params.get('q')
    if q:
        filters['q'] = str(q)[:const.MAX_TEXT_QUERY]
    filters['limit'] = _positive_int(
        params.get('limit'), 'limit', const.DEFAULT_LIST_LIMIT, const.MAX_LIST_LIMIT
    )
    filters['offset'] = _positive_int(params.get('offset'), 'offset', 0)
    return filters


def list_runs(params: dict | None = None) -> dict:
    filters = _validate_filters(params)
    result = dao.list_runs(filters)
    result['filters_applied'] = filters
    return result


def get_run(run_id: str) -> dict:
    run_id = str(run_id or '').strip()
    if not run_id:
        raise AuditValidationError('run_id 不能为空')
    bundle = dao.get_run_bundle(run_id)
    if bundle is None:
        raise AuditNotFoundError(f'审计记录不存在：{run_id}')
    return bundle


def get_overview(data_source_path: str | None = None) -> dict:
    overview = dao.get_overview()
    overview['pricing'] = pricing.public_pricing_summary(data_source_path)
    try:
        overview['db_path'] = dao.database_path()
    except Exception:
        overview['db_path'] = ''
    overview['last_sync'] = _last_sync_summary
    return overview


def sync_and_get_overview(data_source_path: str | None = None) -> dict:
    sync = sync_sessions(data_source_path=data_source_path)
    overview = get_overview(data_source_path=data_source_path)
    overview['sync'] = sync
    return overview


def handle_record_watcher_run(**kwargs) -> dict | None:
    """Watcher-safe wrapper: audit failures never break watcher processing."""
    try:
        return record_watcher_run(**kwargs)
    except Exception as exc:
        LOGGER.warning('记录 Watcher 运行审计失败（不影响看板处理）：%s', exc)
        return None
