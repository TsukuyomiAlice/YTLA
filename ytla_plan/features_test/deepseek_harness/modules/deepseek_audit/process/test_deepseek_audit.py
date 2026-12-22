# encoding = utf-8

import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_audit_test_logs_')

from flask import Flask

from core.classic.frame.database.process import processDatabaseSqlite
from features.deepseek_harness.modules.deepseek_audit.const import (
    constDeepseekAudit as audit_const,
)
from features.deepseek_harness.modules.deepseek_audit.dao import daoDeepseekAudit as dao
from features.deepseek_harness.modules.deepseek_audit.process import (
    processAuditPricing as pricing,
)
from features.deepseek_harness.modules.deepseek_audit.process import (
    processAuditRedaction as redaction,
)
from features.deepseek_harness.modules.deepseek_audit.process import (
    processAuditSessions as sessions_mod,
)
from features.deepseek_harness.modules.deepseek_audit.process import (
    processDeepseekAudit as audit,
)
from features.deepseek_harness.modules.deepseek_audit.routes import (
    routeDeepseekAudit,
)
from features.deepseek_harness.modules.harness_board.script import (
    scriptHarnessBoardWatcher as watcher,
)

WORKSPACE = r'D:\YTLA'
FIXED_TIME = datetime(2026, 12, 22, 3, 0, tzinfo=timezone.utc)


def _ms(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


def _session_events(
    session_id: str,
    prompt: str,
    *,
    cwd: str = WORKSPACE,
    final_text: str = '完成',
    model: str = 'deepseek-flash',
    tool: bool = True,
    complete: bool = True,
) -> list[dict]:
    created = FIXED_TIME
    events = [
        {
            'type': 'session',
            'version': 4,
            'id': session_id,
            'createdAt': _ms(created),
            'cwd': cwd,
        },
        {'type': 'turn/start', 'seq': 1, 'time': _ms(created) + 10, 'data': {'turn': 1}},
        {'type': 'step/start', 'seq': 2, 'time': _ms(created) + 20, 'data': {'turn': 1, 'step': 1}},
    ]
    ctx = created
    if prompt:
        events.append({
            'type': 'user/message',
            'seq': 3,
            'time': _ms(ctx) + 30,
            'data': {'content': [{'type': 'text', 'text': prompt}]},
        })
    events.append({
        'type': 'request/header',
        'seq': 4,
        'time': _ms(ctx) + 40,
        'data': {'header': {'config': {'provider': 'deepseek-official', 'model': model}}},
    })
    content = [{'type': 'reasoning', 'text': '思考第一步 DEEPSEEK_API_KEY=sk-testsecret123456'}]
    if tool:
        content.append({
            'type': 'tool-call',
            'id': 'call-1',
            'name': 'read',
            'arguments': json.dumps({'file_path': 'AGENTS.md'}),
        })
    events.append({
        'type': 'assistant/message',
        'seq': 5,
        'time': _ms(ctx) + 50,
        'data': {
            'turn': 1,
            'step': 1,
            'message': {
                'role': 'assistant',
                'content': content,
                'source': {'kind': 'model', 'provider': 'deepseek-official', 'model': model},
            },
            'usage': {
                'inputTokens': 100,
                'cacheReadTokens': 40,
                'outputTokens': 20,
                'cacheWriteTokens': 0,
                'totalTokens': 160,
            },
            'stream': [{'type': 'chunk', 'data': 'x' * 20}],
        },
    })
    if tool:
        events.append({
            'type': 'tool/call',
            'seq': 6,
            'time': _ms(ctx) + 60,
            'data': {'turn': 1, 'step': 1, 'callId': 'call-1', 'name': 'read',
                     'arguments': '{"file_path":"AGENTS.md"}'},
        })
        events.append({
            'type': 'tool/result',
            'seq': 7,
            'time': _ms(ctx) + 70,
            'data': {
                'turn': 1, 'step': 1,
                'message': {
                    'role': 'tool',
                    'toolCallId': 'call-1',
                    'content': [{'type': 'text', 'text': 'file content sk-testsecret123456'}],
                    'isError': False,
                },
            },
        })
    events.append({
        'type': 'assistant/message',
        'seq': 8,
        'time': _ms(ctx) + 80,
        'data': {
            'turn': 1,
            'step': 1,
            'message': {
                'role': 'assistant',
                'content': [{'type': 'text', 'text': final_text}],
                'source': {'kind': 'model', 'provider': 'deepseek-official', 'model': model},
            },
            'usage': {
                'inputTokens': 200,
                'cacheReadTokens': 60,
                'outputTokens': 30,
                'cacheWriteTokens': 0,
                'totalTokens': 290,
            },
        },
    })
    events.append({'type': 'step/end', 'seq': 9, 'time': _ms(ctx) + 90, 'data': {'turn': 1, 'step': 1}})
    if complete:
        events.append({
            'type': 'turn/end', 'seq': 10, 'time': _ms(ctx) + 100,
            'data': {'turn': 1, 'reason': {'kind': 'completed'}},
        })
    return events


def _write_session_file(home, workspace_key, session_id, events, mtime=None):
    directory = os.path.join(home, 'sessions', workspace_key, session_id)
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, 'session.v4.jsonl.zstd')
    text = '\n'.join(json.dumps(event, ensure_ascii=False) for event in events) + '\n'
    try:
        import zstandard
        data = zstandard.ZstdCompressor().compress(text.encode('utf-8'))
    except ImportError:
        path = path[:-5]
        data = text.encode('utf-8')
    with open(path, 'wb') as handle:
        handle.write(data)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


def _watcher_prompt(action: str = 'execute', item_id: int = 14) -> str:
    card = {
        'item_id': item_id,
        'title': '测试审计卡片',
        'status': 'doing',
        'body': '实现审计',
        'comments': [],
    }
    events = [{
        'event_id': 130,
        'item_id': item_id,
        'event_type': 'item_moved',
        'actor': 'human',
        'detail': {'from_status': 'review', 'to_status': 'doing', 'waiting_on': 'none'},
        'created_at': '2026-12-22T02:10:50Z',
    }]
    if action == 'execute':
        return (
            'You are DeepSeek Harness, the automatic worker for the YTLA Harness Board.\n\n'
            'This is an automatic EXECUTION phase.\n\n'
            'The approval/triggering update(s):\n'
            + json.dumps(events, ensure_ascii=False, indent=2)
            + '\n\nCurrent card (including comments):\n'
            + json.dumps(card, ensure_ascii=False, indent=2)
            + '\n\nRules for this phase:\n- test'
        )
    return (
        'You are DeepSeek Harness, the automatic worker for the YTLA Harness Board.\n\n'
        'This is an automatic READ-ONLY reply phase.\n\n'
        'The triggering human update(s), in event order:\n'
        + json.dumps(events, ensure_ascii=False, indent=2)
        + '\n\nCurrent card (including comments):\n'
        + json.dumps(card, ensure_ascii=False, indent=2)
        + '\n\nRules for this phase:\n- test'
    )


class TestDeepseekAudit(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = os.path.join(self._tmp.name, 'data')
        self.dsh_home = os.path.join(self._tmp.name, 'dsh_home')
        self._original_db_folder = processDatabaseSqlite.db_folder_path
        self._original_initialized = processDatabaseSqlite._initialized
        processDatabaseSqlite.db_folder_path = self.data_dir
        processDatabaseSqlite._initialized = False
        dao.reset_schema_cache()

    def tearDown(self):
        processDatabaseSqlite.db_folder_path = self._original_db_folder
        processDatabaseSqlite._initialized = self._original_initialized
        dao.reset_schema_cache()
        self._tmp.cleanup()

    def test_pricing_breakdown_snapshot_and_override(self):
        result = pricing.estimate_usage_cost(
            {
                'input_tokens': 1_000_000,
                'cache_read_tokens': 1_000_000,
                'output_tokens': 1_000_000,
                'cache_write_tokens': 0,
            },
            'deepseek-chat',
            region='cn',
            data_source_path=self.data_dir,
        )
        self.assertEqual(result['currency'], 'CNY')
        self.assertAlmostEqual(result['cost_cny'], 10.5, places=6)
        self.assertEqual(result['price_snapshot']['unit_prices_per_million']['cache_hit'], 0.5)
        self.assertEqual(result['categories']['cache_hit']['tokens'], 1_000_000)
        self.assertTrue(result['price_snapshot']['estimated'])

        global_cost = pricing.estimate_usage_cost(
            {'input_tokens': 1_000_000, 'cache_read_tokens': 0, 'output_tokens': 0},
            'deepseek-chat',
            region='global',
            data_source_path=self.data_dir,
        )
        self.assertEqual(global_cost['currency'], 'USD')
        self.assertAlmostEqual(global_cost['cost_original'], 0.27, places=6)
        self.assertAlmostEqual(global_cost['cost_cny'], 0.27 * 7.2, places=6)

        override_dir = os.path.join(self.data_dir, 'deepseek_harness', 'deepseek_audit')
        os.makedirs(override_dir, exist_ok=True)
        with open(os.path.join(override_dir, 'prices.json'), 'w', encoding='utf-8') as handle:
            json.dump({
                'regions': {
                    'cn': {
                        'currency': 'CNY',
                        'models': {
                            'deepseek-chat': {
                                'cache_hit': 1.0,
                                'cache_miss': 3.0,
                                'output': 9.0,
                                'cache_write': 0.0,
                            },
                        },
                    },
                },
            }, handle)
        overridden = pricing.estimate_usage_cost(
            {'input_tokens': 1_000_000, 'output_tokens': 0},
            'deepseek-chat',
            region='cn',
            data_source_path=self.data_dir,
        )
        self.assertEqual(overridden['price_snapshot']['prices_source'], 'config_override')
        self.assertAlmostEqual(overridden['cost_cny'], 3.0, places=6)

    def test_redaction_removes_all_api_key_forms(self):
        literals = redaction.load_api_key_literals()
        text = (
            'prefix DEEPSEEK_API_KEY=supersecret123 sk-abcdef123456 '
            'Authorization: Bearer abcdtoken123 normal content'
        )
        for literal in literals:
            text += f' {literal}'
        redacted = redaction.redact_text(text, literals + ['supersecret123'])
        self.assertIn('normal content', redacted)
        self.assertNotIn('supersecret123', redacted)
        self.assertNotIn('sk-abcdef123456', redacted)
        self.assertNotIn('abcdtoken123', redacted)
        for literal in literals:
            self.assertNotIn(literal, redacted)

    def test_record_direct_api_call_persists_full_data_and_cost(self):
        run_id = audit.record_direct_api_call(
            trigger_source='direct_api_http',
            model='deepseek-chat',
            messages=[{'role': 'user', 'content': 'hello DEEPSEEK_API_KEY=sk-testsecret123456'}],
            final_answer='answer sk-testsecret123456',
            reasoning_text='reasoning block',
            usage={
                'prompt_tokens': 100,
                'prompt_cache_hit_tokens': 40,
                'completion_tokens': 20,
                'total_tokens': 120,
            },
            request_payload={'model': 'deepseek-chat', 'messages': [{'role': 'user', 'content': 'hello'}]},
            response_payload={'content': 'answer', 'usage': {'prompt_tokens': 100}},
            started_at='2026-12-22T03:00:00Z',
            ended_at='2026-12-22T03:00:02Z',
            data_source_path=self.data_dir,
        )
        self.assertTrue(run_id)
        detail = audit.get_run(run_id)
        run = detail['run']
        self.assertEqual(run['source'], 'direct_api')
        self.assertEqual(run['trigger_source'], 'direct_api_http')
        self.assertEqual(run['user_name'], const_human_name())
        self.assertEqual(run['user_kind'], 'human')
        self.assertEqual(run['session_link_method'], 'direct_api')
        self.assertEqual(run['input_tokens'], 60)
        self.assertEqual(run['cache_read_tokens'], 40)
        self.assertEqual(run['output_tokens'], 20)
        self.assertEqual(run['api_call_count'], 1)
        self.assertAlmostEqual(run['cost_cny'], 0.0003, places=8)
        self.assertTrue(run['is_estimated'])
        self.assertTrue(run['trigger_reason'])
        self.assertEqual(len(detail['steps']), 1)
        self.assertEqual(len(detail['trace']), 2)
        self.assertEqual(run['duration_ms'], 2000)
        dumped = json.dumps(detail, ensure_ascii=False)
        self.assertNotIn('sk-testsecret123456', dumped)
        self.assertIn('reasoning block', dumped)

    def test_record_watcher_run_with_direct_session_and_full_trace(self):
        session_id = 'session-audit-watcher-1'
        prompt = _watcher_prompt('execute', 14)
        events = _session_events(session_id, prompt, final_text='执行完成')
        session_file = _write_session_file(
            self.dsh_home, '--D-YTLA--', session_id, events, mtime=FIXED_TIME.timestamp()
        )
        item = {'item_id': 14, 'title': '测试审计卡片', 'status': 'doing'}
        trigger_events = json.loads(prompt.split('The approval/triggering update(s):')[1].split('Current card')[0])
        summary = audit.record_watcher_run(
            item=item,
            events=trigger_events,
            action='execute',
            permission_mode='workspace-write',
            prompt=prompt,
            final_answer='执行完成',
            status='completed',
            session_id=session_id,
            stream_events=[],
            watcher_run_id='watcher-process-run',
            watcher_fingerprint='abc123def456',
            started_at='2026-12-22T03:00:00Z',
            ended_at='2026-12-22T03:00:10Z',
            data_source_path=self.data_dir,
            dsh_home=self.dsh_home,
            workspace_path=WORKSPACE,
        )
        self.assertTrue(summary['ok'])
        self.assertEqual(summary['session_link_method'], 'direct')
        detail = audit.get_run(summary['run_id'])
        run = detail['run']
        self.assertEqual(run['source'], 'watcher')
        self.assertEqual(run['trigger_source'], 'watcher_execute')
        self.assertEqual(run['item_id'], 14)
        self.assertEqual(run['item_title'], '测试审计卡片')
        self.assertEqual(run['user_name'], 'deepseek_harness')
        self.assertEqual(run['user_kind'], 'agent')
        self.assertEqual(run['session_id'], session_id)
        self.assertEqual(run['session_link_method'], 'direct')
        self.assertEqual(run['permission_mode'], 'workspace-write')
        self.assertEqual(run['model'], 'deepseek-flash')
        self.assertEqual(run['api_call_count'], 2)
        self.assertEqual(run['input_tokens'], 300)
        self.assertEqual(run['cache_read_tokens'], 100)
        self.assertEqual(run['output_tokens'], 50)
        self.assertEqual(run['final_answer'], '执行完成')
        self.assertIn('思考第一步', run['reasoning_text'])
        self.assertEqual(len(detail['steps']), 2)
        self.assertEqual(detail['steps'][0]['reasoning_text'].count('***'), 1)
        self.assertEqual(len(detail['trace']), len([e for e in events if e.get('type') != 'session' or True]))
        types = [e['event_type'] for e in detail['trace']]
        self.assertIn('tool/call', types)
        self.assertIn('tool/result', types)
        self.assertIn('assistant/message', types)
        assistant_payload = next(
            e['payload'] for e in detail['trace'] if e['event_type'] == 'assistant/message'
        )
        self.assertNotIn('stream', assistant_payload['data'])
        self.assertTrue(run['price_snapshot']['estimated'])
        dumped = json.dumps(detail, ensure_ascii=False)
        self.assertNotIn('sk-testsecret123456', dumped)
        self.assertIn('***', dumped)

    def test_sync_sessions_imports_gui_and_watcher_and_skips_other_workspace(self):
        gui_id = 'session-gui-1'
        watcher_id = 'session-watcher-2'
        other_id = 'session-other-1'
        prompt = _watcher_prompt('reply', 21)
        _write_session_file(
            self.dsh_home, '--D-YTLA--', gui_id,
            _session_events(gui_id, '普通 GUI 会话提示', final_text='GUI 回答', model='deepseek-chat'),
            mtime=FIXED_TIME.timestamp(),
        )
        _write_session_file(
            self.dsh_home, '--D-YTLA--', watcher_id,
            _session_events(watcher_id, prompt, final_text='自动回复', model='deepseek-flash'),
            mtime=FIXED_TIME.timestamp() + 1,
        )
        _write_session_file(
            self.dsh_home, '--C-Temp--', other_id,
            _session_events(other_id, '其他工作区', cwd=r'C:\Temp'),
            mtime=FIXED_TIME.timestamp() + 2,
        )
        summary = audit.sync_sessions(
            data_source_path=self.data_dir,
            dsh_home=self.dsh_home,
            workspace_path=WORKSPACE,
        )
        self.assertEqual(summary['scanned'], 3)
        self.assertEqual(summary['imported'], 2)
        self.assertEqual(summary['skipped_other_workspace'], 1)
        self.assertEqual(summary['errors'], 0)

        runs = audit.list_runs({'limit': 20})['items']
        by_session = {run['session_id']: run for run in runs}
        self.assertEqual(by_session[gui_id]['source'], 'dsh_gui')
        self.assertEqual(by_session[gui_id]['user_kind'], 'human')
        self.assertEqual(by_session[gui_id]['user_name'], const_human_name())
        self.assertEqual(by_session[gui_id]['trigger_source'], 'dsh_gui_session')
        self.assertEqual(by_session[watcher_id]['source'], 'watcher')
        self.assertEqual(by_session[watcher_id]['trigger_source'], 'watcher_reply')
        self.assertEqual(by_session[watcher_id]['item_id'], 21)
        self.assertEqual(by_session[watcher_id]['user_name'], 'deepseek_harness')
        self.assertNotIn(other_id, by_session)

        second = audit.sync_sessions(
            data_source_path=self.data_dir,
            dsh_home=self.dsh_home,
            workspace_path=WORKSPACE,
        )
        self.assertEqual(second['imported'], 0)
        self.assertEqual(second['updated'], 0)
        self.assertEqual(second['skipped'], 2)

        # Content + mtime change should update the existing GUI run.
        changed_events = _session_events(gui_id, '普通 GUI 会话提示', final_text='更新后的回答')
        _write_session_file(
            self.dsh_home, '--D-YTLA--', gui_id, changed_events, mtime=FIXED_TIME.timestamp() + 50
        )
        third = audit.sync_sessions(
            data_source_path=self.data_dir,
            dsh_home=self.dsh_home,
            workspace_path=WORKSPACE,
        )
        self.assertEqual(third['updated'], 1)
        gui_detail = audit.get_run(by_session[gui_id]['run_id'])
        self.assertEqual(gui_detail['run']['final_answer'], '更新后的回答')

    def test_time_window_fallback_and_unmatched_run(self):
        session_id = 'session-window-1'
        prompt = _watcher_prompt('execute', 30)
        _write_session_file(
            self.dsh_home, '--D-YTLA--', session_id,
            _session_events(session_id, prompt, final_text='窗口关联'),
            mtime=FIXED_TIME.timestamp() + 1,
        )
        started = datetime.fromtimestamp(FIXED_TIME.timestamp(), timezone.utc).isoformat(
            timespec='seconds'
        ).replace('+00:00', 'Z')
        ended = datetime.fromtimestamp(FIXED_TIME.timestamp() + 2, timezone.utc).isoformat(
            timespec='seconds'
        ).replace('+00:00', 'Z')
        summary = audit.record_watcher_run(
            item={'item_id': 30, 'title': '窗口测试'},
            events=[{'event_id': 1, 'event_type': 'item_moved', 'detail': {}}],
            action='execute',
            permission_mode='workspace-write',
            prompt=prompt,
            final_answer='窗口关联',
            session_id=None,
            watcher_run_id='w1',
            watcher_fingerprint='fp1',
            started_at=started,
            ended_at=ended,
            data_source_path=self.data_dir,
            dsh_home=self.dsh_home,
            workspace_path=WORKSPACE,
        )
        self.assertEqual(summary['session_link_method'], 'time_window')
        self.assertEqual(summary['session_id'], session_id)

        unmatched = audit.record_watcher_run(
            item={'item_id': 31, 'title': '失败测试'},
            events=[{'event_id': 2, 'event_type': 'comment_added', 'detail': {}}],
            action='reply',
            permission_mode='read-only',
            prompt='unique unmatched prompt',
            final_answer='',
            status='failed',
            error='DSH boom',
            session_id=None,
            watcher_run_id='w2',
            watcher_fingerprint='fp2',
            started_at='2026-12-22T05:00:00Z',
            ended_at='2026-12-22T05:00:02Z',
            data_source_path=self.data_dir,
            dsh_home=self.dsh_home,
            workspace_path=WORKSPACE,
            allow_time_window=False,
        )
        detail = audit.get_run(unmatched['run_id'])
        self.assertEqual(detail['run']['session_link_method'], 'unmatched')
        self.assertEqual(detail['run']['status'], 'failed')
        self.assertEqual(detail['run']['error_message'], 'DSH boom')
        self.assertEqual(detail['trace'][0]['event_type'], 'watcher_prompt')
        self.assertEqual(detail['trace'][1]['event_type'], 'watcher_error')

    def test_list_filters_overview_detail_and_routes(self):
        direct_id = audit.record_direct_api_call(
            trigger_source='direct_api_http',
            model='deepseek-chat',
            messages=[{'role': 'user', 'content': 'one'}],
            final_answer='one answer',
            usage={'prompt_tokens': 10, 'completion_tokens': 5},
            started_at='2026-12-22T03:00:00Z',
            ended_at='2026-12-22T03:00:01Z',
            data_source_path=self.data_dir,
        )
        other_id = audit.record_direct_api_call(
            trigger_source='direct_api_ytla_ai',
            model='deepseek-reasoner',
            messages=[{'role': 'user', 'content': 'two'}],
            final_answer='two answer',
            usage={'prompt_tokens': 20, 'completion_tokens': 10},
            started_at='2026-12-22T04:00:00Z',
            ended_at='2026-12-22T04:00:01Z',
            data_source_path=self.data_dir,
        )
        listed = audit.list_runs({'source': 'direct_api', 'model': 'deepseek-chat'})
        self.assertEqual(listed['total'], 1)
        self.assertEqual(listed['items'][0]['run_id'], direct_id)

        overview = audit.get_overview(data_source_path=self.data_dir)
        self.assertEqual(overview['run_count'], 2)
        self.assertEqual(overview['api_call_count'], 2)
        self.assertEqual(overview['total_tokens'], 45)
        self.assertTrue(overview['pricing']['estimated'])
        self.assertGreaterEqual(len(overview['by_model']), 2)

        app = Flask(__name__)
        app.register_blueprint(routeDeepseekAudit.deepseek_harness_deepseek_audit_bp)
        client = app.test_client()
        self.assertEqual(client.get('/deepseek_audit/health').status_code, 200)
        overview_resp = client.get('/deepseek_audit/overview')
        self.assertEqual(overview_resp.status_code, 200)
        self.assertTrue(overview_resp.get_json()['data']['pricing']['estimated'])
        runs_resp = client.get('/deepseek_audit/runs?source=direct_api&limit=1')
        self.assertEqual(runs_resp.status_code, 200)
        self.assertEqual(len(runs_resp.get_json()['data']['items']), 1)
        detail_resp = client.get(f'/deepseek_audit/runs/{other_id}')
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.get_json()['data']['run']['model'], 'deepseek-reasoner')
        self.assertEqual(client.get('/deepseek_audit/runs/missing').status_code, 404)
        self.assertEqual(client.get('/deepseek_audit/runs?source=bad').status_code, 400)
        self.assertEqual(client.get('/deepseek_audit/runs?limit=abc').status_code, 400)
        pricing_resp = client.get('/deepseek_audit/pricing')
        self.assertEqual(pricing_resp.status_code, 200)
        with mock.patch.object(audit, 'sync_sessions', return_value={
            'scanned': 1, 'imported': 1, 'updated': 0, 'skipped': 0,
            'skipped_other_workspace': 0, 'errors': 0, 'error_details': [],
            'started_at': 'a', 'finished_at': 'b',
        }) as sync_mock:
            sync_resp = client.post('/deepseek_audit/sessions/sync', json={'force': False})
            self.assertEqual(sync_resp.status_code, 200)
            sync_mock.assert_called_once_with(force=False)
        self.assertEqual(
            client.post('/deepseek_audit/sessions/sync', json={'force': 'yes'}).status_code,
            400,
        )

    def test_watcher_json_stream_parse_and_run_dsh_command(self):
        parsed = watcher.parse_dsh_json_stream('\n'.join([
            json.dumps({'type': 'session', 'sessionId': 'session-xyz', 'cwd': WORKSPACE}),
            json.dumps({'type': 'thinking', 'text': 'think'}),
            json.dumps({'type': 'status', 'phase': 'step_end', 'usage': {
                'inputTokens': 11, 'cacheReadTokens': 2, 'outputTokens': 3,
            }}),
            json.dumps({'type': 'text', 'text': 'partial'}),
            json.dumps({'type': 'final', 'text': 'final answer'}),
        ]))
        self.assertEqual(parsed['session_id'], 'session-xyz')
        self.assertEqual(parsed['final_text'], 'final answer')
        self.assertEqual(len(parsed['events']), 5)
        self.assertEqual(parsed['errors'], [])

        stream = '\n'.join([
            json.dumps({'type': 'session', 'sessionId': 'session-abc'}),
            json.dumps({'type': 'final', 'text': 'ok'}),
        ]) + '\n'
        completed = mock.Mock(returncode=0, stdout=stream, stderr='')
        with mock.patch.object(watcher.subprocess, 'run', return_value=completed) as run_mock:
            result = watcher.run_dsh(
                watcher.Path('dsh.cmd'), 'prompt', 'read-only', 'key', 30
            )
        self.assertIsInstance(result, watcher.DshRunResult)
        self.assertEqual(str(result), 'ok')
        self.assertEqual(result.session_id, 'session-abc')
        command = run_mock.call_args[0][0]
        self.assertEqual(command[-1], '--json')

        failed = mock.Mock(returncode=1, stdout=json.dumps({
            'type': 'session', 'sessionId': 'session-fail'
        }) + '\n', stderr='boom')
        with mock.patch.object(watcher.subprocess, 'run', return_value=failed):
            with self.assertRaises(watcher.DshError) as ctx:
                watcher.run_dsh(watcher.Path('dsh.cmd'), 'prompt', 'read-only', 'key', 30)
        self.assertEqual(ctx.exception.session_id, 'session-fail')
        self.assertEqual(len(ctx.exception.stream_events), 1)

    def test_direct_http_api_layer_records_call_with_usage(self):
        from features.llm_caller.modules.deepseek.api import apiDeepseekHttp
        response = mock.Mock()
        response.raise_for_status = mock.Mock()
        response.json.return_value = {
            'choices': [{'message': {'content': 'http answer'}}],
            'usage': {
                'prompt_tokens': 10,
                'prompt_cache_hit_tokens': 4,
                'completion_tokens': 2,
                'total_tokens': 12,
            },
        }
        with mock.patch.object(apiDeepseekHttp.requests, 'post', return_value=response):
            result = apiDeepseekHttp.chat_http(
                [{'role': 'user', 'content': 'hello'}], model='deepseek-chat'
            )
        self.assertEqual(result, 'http answer')
        listed = audit.list_runs({'source': 'direct_api'})
        self.assertEqual(listed['total'], 1)
        run = listed['items'][0]
        self.assertEqual(run['trigger_source'], 'direct_api_http')
        self.assertEqual(run['api_call_count'], 1)
        self.assertEqual(run['input_tokens'], 6)
        self.assertEqual(run['cache_read_tokens'], 4)
        self.assertEqual(run['output_tokens'], 2)
        self.assertNotIn('audit_bridge', run['trigger_reason'])

    def test_redacted_database_has_no_raw_secret_anywhere(self):
        secret = '****'
        run_id = audit.record_direct_api_call(
            trigger_source='direct_api_openai',
            model='deepseek-chat',
            messages=[{'role': 'user', 'content': f'key={secret}'}],
            final_answer=f'echo {secret}',
            reasoning_text=f'think {secret}',
            usage={'prompt_tokens': 1, 'completion_tokens': 1},
            started_at='2026-12-22T03:00:00Z',
            ended_at='2026-12-22T03:00:01Z',
            data_source_path=self.data_dir,
        )
        self.assertTrue(run_id)
        db_path = dao.database_path()
        with open(db_path, 'rb') as handle:
            raw = handle.read()
        self.assertNotIn(secret.encode('utf-8'), raw)


def const_human_name():
    return audit_const.default_user_name()


if __name__ == '__main__':
    unittest.main()
