# encoding = utf-8

import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_watcher_kanban_test_logs_')

from core.classic.frame.database.process import processDatabaseSqlite
from features.agile.modules.kanban.dao import daoKanbanBoard as dao
from features.agile.modules.kanban.process import processKanbanBoard as board_proc
from features.deepseek_harness.modules.harness_board.dao import daoHarnessBoard
from features.deepseek_harness.modules.harness_board.script import (
    scriptHarnessBoardWatcher as watcher,
)

# These tests mock DSH runs and should not write audit records to the user's
# real global audit database.
watcher.AUDIT_ENABLED = False


class _KanbanBackendApi:
    """Thin adapter that exposes the real Kanban process functions as an API."""

    def __init__(self):
        self.claim_calls: list[dict] = []
        self.respond_calls: list[dict] = []

    def kanban_boards(self) -> list[dict]:
        return board_proc.list_boards()['boards']

    def kanban_agent_events(
        self,
        plan_id: int,
        module_id: int,
        after: int,
        limit: int,
        agent_identity: str | None = None,
    ) -> dict:
        return board_proc.get_agent_events(
            plan_id, module_id, after, limit, agent_identity
        )

    def kanban_item(self, plan_id: int, module_id: int, item_id: int) -> dict:
        return board_proc.get_item(plan_id, module_id, item_id)

    def kanban_claim(
        self,
        plan_id: int,
        module_id: int,
        event_id: int,
        agent_identity: str,
    ) -> dict:
        payload = {
            'plan_id': plan_id,
            'module_id': module_id,
            'event_id': event_id,
            'agent_identity': agent_identity,
        }
        self.claim_calls.append(payload)
        return board_proc.claim_event(plan_id, module_id, payload)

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
        self.respond_calls.append(payload)
        return board_proc.agent_respond(payload)


class WatcherKanbanTestBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._data_dir = os.path.join(self._tmp.name, 'data')
        os.makedirs(self._data_dir)
        self._life_plan_path = os.path.join(
            self._data_dir, 'plans', 'plan', 'life_plan.db'
        )
        os.makedirs(os.path.dirname(self._life_plan_path))
        self._create_life_plan_db()

        self._patch_dir = mock.patch.object(
            processDatabaseSqlite, 'db_folder_path', self._data_dir
        )
        self._patch_files = mock.patch.object(
            processDatabaseSqlite,
            'get_db_files',
            return_value={
                'agile_kanban': {
                    'feature_type': 'agile',
                    'feature_subtype': 'kanban',
                    'filename': 'kanban.db',
                },
                'deepseek_harness_board': {
                    'feature_type': 'deepseek_harness',
                    'feature_subtype': 'harness_board',
                    'filename': 'harness_board.db',
                },
                'life_plan': {
                    'feature_type': 'plans',
                    'feature_subtype': 'plan',
                    'filename': 'life_plan.db',
                },
            },
        )
        self._patch_dir.start()
        self._patch_files.start()
        dao.reset_schema_cache()
        daoHarnessBoard._schema_ready = False
        self.addCleanup(self._patch_dir.stop)
        self.addCleanup(self._patch_files.stop)
        self.addCleanup(self._tmp.cleanup)

    def _create_life_plan_db(self):
        conn = sqlite3.connect(self._life_plan_path)
        try:
            with conn:
                conn.execute(
                    'CREATE TABLE PLANS ('
                    ' PLAN_ID INTEGER PRIMARY KEY,'
                    ' NAME TEXT,'
                    ' ACTIVE_FLAG TEXT,'
                    ' DELETE_FLAG TEXT)'
                )
                conn.executemany(
                    'INSERT INTO PLANS VALUES (?, ?, ?, ?)',
                    [
                        (1, '计划一', '1', '0'),
                        (2, '理财', '1', '0'),
                    ],
                )
                conn.execute(
                    'CREATE TABLE MODULES ('
                    ' MODULE_ID INTEGER PRIMARY KEY,'
                    ' BELONG_PLAN_ID INTEGER,'
                    ' NAME TEXT,'
                    ' MODULE_TYPE TEXT,'
                    ' MODULE_SUB_TYPE TEXT,'
                    ' ACTIVE_FLAG TEXT,'
                    ' DELETE_FLAG TEXT)'
                )
        finally:
            conn.close()

    def _add_kanban_module(self, module_id, plan_id=2, name=None):
        conn = sqlite3.connect(self._life_plan_path)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO MODULES VALUES (?, ?, ?, 'agile', 'kanban', '1', '0')",
                    (module_id, plan_id, name or f'看板{module_id}'),
                )
        finally:
            conn.close()

    def _agent(
        self,
        identity,
        name=None,
        provider='deepseek',
        version='harness-1',
        instance_type='harness',
        trigger_mode='all_events',
        is_default=False,
        enabled=True,
    ):
        return {
            'name': name or identity,
            'identity': identity,
            'provider': provider,
            'version': version,
            'instance_type': instance_type,
            'prompt': f'prompt for {identity}',
            'trigger_mode': trigger_mode,
            'enabled': enabled,
            'is_default_responder': is_default,
        }

    def _init_board(
        self,
        plan_id=2,
        module_id=7,
        name='看板',
        ai_agents=None,
    ):
        payload = {
            'plan_id': plan_id,
            'module_id': module_id,
            'name': name,
            'description': 'test board',
            'scope_type': 'generic',
        }
        if ai_agents is not None:
            payload['ai_agents'] = ai_agents
        return board_proc.initialize_board(plan_id, module_id, payload)

    def _state(self, tmp: str, data: dict | None = None, dry_run: bool = False):
        path = Path(tmp) / 'watcher_state.json'
        if data is not None:
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        state = watcher.WatcherState(path, dry_run=dry_run)
        state.load()
        return state


class TestWatcherKanban(WatcherKanbanTestBase):
    def test_discovery_filters_uninitialized_api_only_and_disabled_agents(self):
        # Valid board with an enabled harness agent.
        self._add_kanban_module(7)
        self._init_board(module_id=7, ai_agents=[
            self._agent('deepseek_harness', instance_type='harness'),
        ])
        # API-only board (skipped by this phase).
        self._add_kanban_module(71)
        self._init_board(module_id=71, ai_agents=[
            self._agent('claude_api', instance_type='api'),
        ])
        # Initialized board with only a disabled harness agent.
        self._add_kanban_module(72)
        self._init_board(module_id=72, ai_agents=[
            self._agent('paused_harness', instance_type='harness', enabled=False),
        ])
        # Uninitialized board record.
        self._add_kanban_module(73)
        board_proc.get_board_data(2, 73)

        api = _KanbanBackendApi()
        boards = watcher.discover_kanban_boards(api)
        self.assertEqual(
            [(b['plan_id'], b['module_id']) for b in boards],
            [(2, 7)],
        )
        self.assertEqual(
            [a['identity'] for a in boards[0]['_harness_agents']],
            ['deepseek_harness'],
        )

        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {'last_event_id': 77})
            self.assertEqual(state.data['last_event_id'], 77)
            self.assertEqual(state.data['kanban_boards'], {})
            bucket = state.kanban_board_state(2, 7)
            self.assertEqual(bucket['cursor'], 0)
            self.assertIsNone(bucket['inflight_event'])
            self.assertEqual(bucket['processed_events'], [])

    def test_first_discovery_starts_at_zero_replies_read_only_and_claims(self):
        self._add_kanban_module(15, name='功能优化')
        self._init_board(module_id=15, name='功能优化', ai_agents=[
            self._agent(
                'deepseek_harness', name='DeepSeek Harness',
                instance_type='harness', is_default=True,
            ),
        ])
        item = board_proc.create_item(2, 15, {
            'plan_id': 2,
            'module_id': 15,
            'title': '在fund_info的页面的sub区域添加一个添加最新基金净值的按钮',
            'body': '请在 fund_info 的 Sub 区域加一个按钮',
            'assigned_agent': 'deepseek_harness',
            'needs_response': True,
        })
        self.assertEqual(item['status'], 'inbox')
        self.assertEqual(item['waiting_on'], 'agent')
        created_event = item['events'][0]
        self.assertEqual(created_event['event_type'], 'item_created')
        self.assertEqual(created_event['actor'], 'human')

        api = _KanbanBackendApi()
        with tempfile.TemporaryDirectory() as tmp:
            # No kanban_boards key: first discovery must start from event 0.
            state = self._state(tmp, {'last_event_id': 5})
            with mock.patch.object(
                watcher, 'run_dsh', return_value='已收到需求，准备分析。'
            ) as run_mock:
                has_more = watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

            self.assertFalse(has_more)
            self.assertEqual(run_mock.call_count, 1)
            self.assertEqual(
                run_mock.call_args.kwargs['permission_mode'], 'read-only'
            )
            prompt = run_mock.call_args.args[1]
            self.assertIn('prompt for deepseek_harness', prompt)
            self.assertIn('在fund_info的页面的sub区域添加一个添加最新基金净值的按钮', prompt)
            self.assertIn('"identity": "deepseek_harness"', prompt)

            self.assertEqual(len(api.claim_calls), 1)
            self.assertEqual(api.claim_calls[0]['event_id'], created_event['event_id'])
            self.assertEqual(api.claim_calls[0]['agent_identity'], 'deepseek_harness')
            self.assertEqual(len(api.respond_calls), 1)
            respond = api.respond_calls[0]
            self.assertEqual(respond['agent_identity'], 'deepseek_harness')
            self.assertEqual(respond['event_id'], created_event['event_id'])
            self.assertEqual(respond['status'], 'review')
            self.assertIn('已收到需求，准备分析。', respond['message'])
            self.assertIn('event_ids=%s' % created_event['event_id'], respond['message'])

            stored = board_proc.get_item(2, 15, item['item_id'])
            self.assertEqual(stored['status'], 'review')
            self.assertEqual(stored['waiting_on'], 'human')
            self.assertEqual(len(stored['comments']), 1)
            self.assertEqual(stored['comments'][0]['author'], 'deepseek_harness')
            claim = dao.get_claim(
                dao.get_board_by_module(2, 15)['BOARD_ID'],
                created_event['event_id'],
            )
            self.assertEqual(claim['STATUS'], 'completed')
            self.assertEqual(claim['AGENT_IDENTITY'], 'deepseek_harness')

            bucket = state.kanban_board_state(2, 15)
            self.assertEqual(bucket['cursor'], created_event['event_id'])
            self.assertIsNone(bucket['inflight_event'])
            self.assertIn(
                created_event['event_id'],
                state.kanban_processed_event_ids(2, 15),
            )
            # Harness Board cursor is untouched.
            self.assertEqual(state.data['last_event_id'], 5)

    def test_default_responder_is_selected_and_preclaimed_event_is_skipped(self):
        self._add_kanban_module(7)
        self._init_board(module_id=7, ai_agents=[
            self._agent('agent_a', instance_type='harness', is_default=False),
            self._agent('agent_b', instance_type='harness', is_default=True),
        ])
        item = board_proc.create_item(2, 7, {
            'plan_id': 2,
            'module_id': 7,
            'title': '默认 AI 测试',
            'body': 'body',
        })
        api = _KanbanBackendApi()
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp)
            with mock.patch.object(
                watcher, 'run_dsh', return_value='默认 AI 回应'
            ) as run_mock:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            self.assertEqual(run_mock.call_count, 1)
            self.assertEqual(len(api.respond_calls), 1)
            self.assertEqual(api.respond_calls[0]['agent_identity'], 'agent_b')
            stored = board_proc.get_item(2, 7, item['item_id'])
            self.assertEqual(stored['comments'][0]['author'], 'agent_b')

        # A second item whose creation event is already claimed by another AI
        # must be skipped without running DSH or writing a comment.
        board_id = dao.get_board_by_module(2, 7)['BOARD_ID']
        item_two = board_proc.create_item(2, 7, {
            'plan_id': 2,
            'module_id': 7,
            'title': '已被其他 AI 领取',
            'body': 'body',
        })
        event_two = item_two['events'][0]
        now = watcher.now_iso()
        dao.create_claim(board_id, event_two['event_id'], 'other_ai', now)
        # Advance cursor past item one's creation event so item one is not rerun.
        first_cursor = state.kanban_board_state(2, 7)['cursor']
        with tempfile.TemporaryDirectory() as tmp:
            state_two = self._state(tmp, {
                'kanban_boards': {
                    '2:7': {
                        'cursor': first_cursor,
                        'inflight_event': None,
                        'processed_events': [],
                    },
                },
            })
            api_two = _KanbanBackendApi()
            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                watcher.process_kanban_once(
                    api_two, state_two, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            run_mock.assert_not_called()
            self.assertEqual(api_two.respond_calls, [])
            self.assertEqual(
                state_two.kanban_board_state(2, 7)['cursor'],
                event_two['event_id'],
            )

    def test_human_move_to_doing_executes_workspace_write_with_inflight(self):
        self._add_kanban_module(7)
        self._init_board(module_id=7, ai_agents=[
            self._agent('deepseek_harness', instance_type='harness'),
        ])
        item = board_proc.create_item(2, 7, {
            'plan_id': 2,
            'module_id': 7,
            'title': '实现一个按钮',
            'body': '执行说明',
        })
        api = _KanbanBackendApi()
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp)
            with mock.patch.object(watcher, 'run_dsh', return_value='已分析'):
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            self.assertEqual(len(api.respond_calls), 1)
            moved = board_proc.move_item(2, 7, item['item_id'], {
                'plan_id': 2,
                'module_id': 7,
                'status': 'doing',
            })
            self.assertEqual(moved['status'], 'doing')
            move_event = moved['events'][-1]
            self.assertEqual(move_event['event_type'], 'item_moved')
            self.assertEqual(move_event['detail']['to_status'], 'doing')

            inflight_seen = {}

            def fake_run_dsh(cli, prompt, permission_mode, api_key, timeout):
                on_disk = json.loads(state.path.read_text(encoding='utf-8'))
                inflight_seen.update(
                    on_disk['kanban_boards']['2:7']['inflight_event']
                )
                self.assertEqual(permission_mode, 'workspace-write')
                self.assertIn('EXECUTION phase', prompt)
                return '执行完成，已添加按钮。'

            with mock.patch.object(watcher, 'run_dsh', side_effect=fake_run_dsh) as run_mock:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

            self.assertEqual(run_mock.call_count, 1)
            self.assertEqual(inflight_seen['plan_id'], 2)
            self.assertEqual(inflight_seen['module_id'], 7)
            self.assertEqual(inflight_seen['item_id'], item['item_id'])
            self.assertEqual(inflight_seen['agent_identity'], 'deepseek_harness')
            self.assertEqual(inflight_seen['action'], 'execute')
            self.assertEqual(inflight_seen['event_id'], move_event['event_id'])
            self.assertEqual(inflight_seen['run_id'], state.run_id)

            # One reply from the first poll plus one execute response now.
            self.assertEqual(len(api.respond_calls), 2)
            respond = api.respond_calls[-1]
            self.assertEqual(respond['event_id'], move_event['event_id'])
            self.assertEqual(respond['status'], 'review')
            self.assertIn('执行完成，已添加按钮。', respond['message'])
            self.assertIn('outcome=completed', respond['message'])
            stored = board_proc.get_item(2, 7, item['item_id'])
            self.assertEqual(stored['status'], 'review')
            self.assertEqual(stored['waiting_on'], 'human')
            self.assertIsNone(state.kanban_inflight_event(2, 7))

            # A later human move to doing creates a new approval event and is
            # executed because the latest human move is to doing.
            moved_back = board_proc.move_item(2, 7, item['item_id'], {
                'plan_id': 2,
                'module_id': 7,
                'status': 'doing',
            })
            new_move = moved_back['events'][-1]
            with mock.patch.object(
                watcher, 'run_dsh', return_value='再次完成'
            ) as rerun:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            self.assertEqual(rerun.call_count, 1)
            self.assertEqual(rerun.call_args.kwargs['permission_mode'], 'workspace-write')
            self.assertEqual(api.respond_calls[-1]['event_id'], new_move['event_id'])

    def test_skip_transfer_related_non_human_and_claimed_events(self):
        self._add_kanban_module(7)
        self._init_board(module_id=7, ai_agents=[
            self._agent('deepseek_harness', instance_type='harness'),
        ])
        item = board_proc.create_item(2, 7, {
            'plan_id': 2,
            'module_id': 7,
            'title': '迁移历史条目',
            'body': 'body',
        })
        board_id = dao.get_board_by_module(2, 7)['BOARD_ID']
        base_event_id = item['events'][0]['event_id']
        # Imported historical event, transfer bookkeeping events, and an
        # AI-authored event must all be ignored by the watcher.
        board_proc._record_event(
            board_id, item['item_id'], 'item_updated', 'human',
            {'fields': ['title'], 'imported_from_transfer': True},
        )
        board_proc._record_event(
            board_id, item['item_id'], 'item_transferred', 'human',
            {'mode': 'move'},
        )
        board_proc._record_event(
            board_id, item['item_id'], 'waiting_downgraded', 'human',
            {'from': 'agent', 'to': 'none'},
        )
        board_proc.add_comment(2, 7, item['item_id'], {
            'plan_id': 2,
            'module_id': 7,
            'author': 'deepseek_harness',
            'body': 'AI 自己的事件',
            'notify_agent': False,
        })
        api = _KanbanBackendApi()
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'kanban_boards': {
                    '2:7': {
                        'cursor': base_event_id,
                        'inflight_event': None,
                        'processed_events': [],
                    },
                },
            })
            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            run_mock.assert_not_called()
            self.assertEqual(api.claim_calls, [])
            self.assertEqual(api.respond_calls, [])
            bucket = state.kanban_board_state(2, 7)
            self.assertEqual(bucket['cursor'], dao.latest_event_id(board_id))
            self.assertEqual(state.kanban_processed_event_ids(2, 7), set())

    def test_recover_execute_inflight_does_not_replay_and_reports_interruption(self):
        self._add_kanban_module(7)
        self._init_board(module_id=7, ai_agents=[
            self._agent('deepseek_harness', instance_type='harness'),
        ])
        item = board_proc.create_item(2, 7, {
            'plan_id': 2,
            'module_id': 7,
            'title': '执行中断测试',
            'body': 'body',
        })
        moved = board_proc.move_item(2, 7, item['item_id'], {
            'plan_id': 2,
            'module_id': 7,
            'status': 'doing',
        })
        created_event = item['events'][0]
        move_event = moved['events'][-1]
        inflight = watcher.build_inflight_record(
            run_id='old-run-id',
            item_id=item['item_id'],
            action='execute',
            events=[created_event, move_event],
            started_at='2026-12-25T03:10:00Z',
        )
        inflight.update({
            'plan_id': 2,
            'module_id': 7,
            'board_id': dao.get_board_by_module(2, 7)['BOARD_ID'],
            'agent_identity': 'deepseek_harness',
        })
        api = _KanbanBackendApi()
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'kanban_boards': {
                    '2:7': {
                        'cursor': 0,
                        'inflight_event': inflight,
                        'processed_events': [],
                    },
                },
            })
            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            run_mock.assert_not_called()
            self.assertEqual(len(api.respond_calls), 1)
            respond = api.respond_calls[0]
            self.assertEqual(respond['agent_identity'], 'deepseek_harness')
            self.assertEqual(respond['status'], 'review')
            self.assertIn('没有自动重跑', respond['message'])
            self.assertIn('outcome=interrupted', respond['message'])
            stored = board_proc.get_item(2, 7, item['item_id'])
            self.assertEqual(stored['status'], 'review')
            self.assertEqual(stored['waiting_on'], 'human')
            self.assertIsNone(state.kanban_inflight_event(2, 7))
            self.assertEqual(
                state.kanban_processed_event_ids(2, 7),
                {created_event['event_id'], move_event['event_id']},
            )
            # The old approval event must not execute again on the next poll.
            with mock.patch.object(watcher, 'run_dsh') as rerun:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            rerun.assert_not_called()

    def test_recover_reply_inflight_without_marker_retries_safely(self):
        self._add_kanban_module(7)
        self._init_board(module_id=7, ai_agents=[
            self._agent('deepseek_harness', instance_type='harness'),
        ])
        item = board_proc.create_item(2, 7, {
            'plan_id': 2,
            'module_id': 7,
            'title': '回复重试测试',
            'body': 'body',
        })
        created_event = item['events'][0]
        inflight = watcher.build_inflight_record(
            run_id='old-run-id',
            item_id=item['item_id'],
            action='reply',
            events=[created_event],
            started_at='2026-12-25T03:10:00Z',
        )
        inflight.update({
            'plan_id': 2,
            'module_id': 7,
            'board_id': dao.get_board_by_module(2, 7)['BOARD_ID'],
            'agent_identity': 'deepseek_harness',
        })
        api = _KanbanBackendApi()
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'kanban_boards': {
                    '2:7': {
                        'cursor': 0,
                        'inflight_event': inflight,
                        'processed_events': [],
                    },
                },
            })
            with mock.patch.object(
                watcher, 'run_dsh', return_value='重试后的回复'
            ) as run_mock:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            self.assertEqual(run_mock.call_count, 1)
            self.assertEqual(run_mock.call_args.kwargs['permission_mode'], 'read-only')
            self.assertEqual(len(api.respond_calls), 1)
            self.assertIn('重试后的回复', api.respond_calls[0]['message'])
            self.assertIsNone(state.kanban_inflight_event(2, 7))
            self.assertIn(
                created_event['event_id'],
                state.kanban_processed_event_ids(2, 7),
            )

    def test_dry_run_does_not_claim_call_dsh_write_board_or_state(self):
        self._add_kanban_module(7)
        self._init_board(module_id=7, ai_agents=[
            self._agent('deepseek_harness', instance_type='harness'),
        ])
        board_proc.create_item(2, 7, {
            'plan_id': 2,
            'module_id': 7,
            'title': 'dry-run 测试',
            'body': 'body',
        })
        api = _KanbanBackendApi()
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'last_event_id': 5,
                'kanban_boards': {
                    '2:7': {
                        'cursor': 0,
                        'inflight_event': None,
                        'processed_events': [],
                    },
                },
            }, dry_run=True)
            before = state.path.read_text(encoding='utf-8')
            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                watcher.process_kanban_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, True,
                )
            run_mock.assert_not_called()
            self.assertEqual(api.claim_calls, [])
            self.assertEqual(api.respond_calls, [])
            self.assertEqual(state.path.read_text(encoding='utf-8'), before)


if __name__ == '__main__':
    unittest.main()
