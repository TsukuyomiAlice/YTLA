# encoding = utf-8

import json
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_kanban_test_logs_')

from flask import Flask

from core.classic.frame.database.process import processDatabaseSqlite
from features.agile.modules.kanban.dao import daoKanbanBoard as dao
from features.agile.modules.kanban.process import processKanbanBoard as board_proc
from features.agile.modules.kanban.process import processKanbanDiscovery as discovery
from features.agile.modules.kanban.process import processKanbanTransfer as transfer
from features.agile.modules.kanban.routes import routeKanban
from features.deepseek_harness.modules.harness_board.dao import daoHarnessBoard
from features.deepseek_harness.modules.harness_board.process import (
    processHarnessBoard as harness_proc,
)
from features.deepseek_harness.modules.harness_board.script import (
    scriptHarnessBoardWatcher as watcher,
)


class KanbanTestBase(unittest.TestCase):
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
                        (3, 'DSH Lab', '1', '0'),
                        (4, '已删除计划', '1', '1'),
                        (5, 'kanban', '1', '1'),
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
                conn.execute(
                    "INSERT INTO MODULES VALUES (7, 2, '我的看板', 'agile', 'kanban', '1', '0')"
                )
                conn.execute(
                    "INSERT INTO MODULES VALUES (8, 2, '基金信息', 'investment', 'fund_info', '1', '0')"
                )
                conn.execute(
                    "INSERT INTO MODULES VALUES (9, 2, '已删除看板', 'agile', 'kanban', '1', '1')"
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

    def _set_plan_flags(self, plan_id, active='1', delete='0'):
        conn = sqlite3.connect(self._life_plan_path)
        try:
            with conn:
                conn.execute(
                    'UPDATE PLANS SET ACTIVE_FLAG = ?, DELETE_FLAG = ? WHERE PLAN_ID = ?',
                    (active, delete, plan_id),
                )
        finally:
            conn.close()

    def _set_module_flags(self, module_id, active='1', delete='0'):
        conn = sqlite3.connect(self._life_plan_path)
        try:
            with conn:
                conn.execute(
                    'UPDATE MODULES SET ACTIVE_FLAG = ?, DELETE_FLAG = ? WHERE MODULE_ID = ?',
                    (active, delete, module_id),
                )
        finally:
            conn.close()

    def _init_board(self, plan_id=2, module_id=7, name='看板',
                    scope_type='generic', scope_feature='', scope_subtype='',
                    ai_agents=None, ai_providers=None):
        payload = {
            'plan_id': plan_id,
            'module_id': module_id,
            'name': name,
            'description': 'test board',
            'scope_type': scope_type,
            'scope_feature': scope_feature,
            'scope_subtype': scope_subtype,
        }
        if ai_agents is not None:
            payload['ai_agents'] = ai_agents
        if ai_providers is not None:
            payload['ai_providers'] = ai_providers
        return board_proc.initialize_board(plan_id, module_id, payload)

    def _agent(self, identity, name=None, provider='deepseek', version='harness-1',
               instance_type='harness', trigger_mode='all_events',
               is_default=False, enabled=True, permissions=None, credential_ref=''):
        payload = {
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
        if permissions is not None:
            payload['permissions'] = permissions
        if credential_ref:
            payload['credential_ref'] = credential_ref
        return payload

    def _create_item(self, plan_id=2, module_id=7, **overrides):
        payload = {
            'plan_id': plan_id,
            'module_id': module_id,
            'title': 'Test item',
            'body': 'body text',
            'kind': 'request',
            'priority': 'medium',
            'tags': 'a, b',
        }
        payload.update(overrides)
        return board_proc.create_item(plan_id, module_id, payload)


class TestBoardInitialization(KanbanTestBase):
    def test_board_is_created_uninitialized_with_seeded_providers(self):
        data = board_proc.get_board_data(2, 7)

        self.assertFalse(data['initialized'])
        self.assertEqual(data['items'], [])
        self.assertEqual(data['board']['name'], '我的看板')
        self.assertEqual(data['scope']['type'], '')
        self.assertEqual(
            [p['name'] for p in data['ai_providers']], ['deepseek', 'custom']
        )
        self.assertEqual(data['lanes'][0]['key'], 'inbox')

    def test_initialize_generic_once_and_scope_immutable(self):
        data = self._init_board(name='通用看板', scope_type='generic')
        self.assertTrue(data['initialized'])
        self.assertEqual(data['board']['name'], '通用看板')
        self.assertEqual(data['scope']['type'], 'generic')
        self.assertEqual(data['scope']['display'], '通用')

        with self.assertRaises(board_proc.KanbanConflictError):
            self._init_board(name='again', scope_type='generic')

        data = board_proc.update_board_settings(2, 7, {
            'plan_id': 2, 'module_id': 7, 'name': '改名', 'description': 'new desc',
        })
        self.assertEqual(data['board']['name'], '改名')
        self.assertEqual(data['board']['description'], 'new desc')

        with self.assertRaises(board_proc.KanbanConflictError):
            board_proc.update_board_settings(2, 7, {
                'plan_id': 2, 'module_id': 7, 'scope_type': 'feature',
                'scope_feature': 'investment',
            })
        self.assertEqual(board_proc.get_board_data(2, 7)['scope']['type'], 'generic')

    def test_invalid_modules_rejected(self):
        with self.assertRaises(board_proc.KanbanNotFoundError):
            board_proc.get_board_data(2, 9999)
        with self.assertRaises(board_proc.KanbanValidationError):
            board_proc.get_board_data(1, 7)
        with self.assertRaises(board_proc.KanbanValidationError):
            board_proc.get_board_data(2, 8)
        with self.assertRaises(board_proc.KanbanNotFoundError):
            board_proc.get_board_data(2, 9)

    def test_all_five_scope_types_validate_and_persist(self):
        cases = [
            (101, 'generic', '', '', '通用'),
            (102, 'feature', 'investment', '', 'feature: investment'),
            (103, 'module_subtype', 'investment', 'fund_info', 'module: investment/fund_info'),
            (104, 'card_type', 'timer', '', 'card_type: timer'),
            (105, 'card_subtype', 'timer', 'count', 'card: timer/count'),
        ]
        for module_id, scope_type, feature, subtype, display in cases:
            with self.subTest(scope_type=scope_type):
                self._add_kanban_module(module_id)
                data = self._init_board(
                    module_id=module_id, name=f'board-{module_id}',
                    scope_type=scope_type, scope_feature=feature,
                    scope_subtype=subtype,
                )
                self.assertEqual(data['scope']['type'], scope_type)
                self.assertEqual(data['scope']['feature'], feature)
                self.assertEqual(data['scope']['subtype'], subtype)
                self.assertEqual(data['scope']['display'], display)

    def test_invalid_scope_targets_rejected(self):
        bad_cases = [
            ('feature', 'not_a_feature', ''),
            ('module_subtype', 'investment', 'missing_subtype'),
            ('card_type', 'investment', ''),
            ('card_subtype', 'timer', 'missing'),
            ('unknown', '', ''),
        ]
        for scope_type, feature, subtype in bad_cases:
            with self.subTest(scope_type=scope_type):
                with self.assertRaises(board_proc.KanbanValidationError):
                    self._init_board(
                        scope_type=scope_type, scope_feature=feature,
                        scope_subtype=subtype,
                    )
        self.assertFalse(board_proc.get_board_data(2, 7)['initialized'])

    def test_card_discovery_scans_temp_roots_and_availability(self):
        root = os.path.join(self._tmp.name, 'features')
        layout = {
            'alpha': {
                'modules': {
                    'work': 'TRUE',
                    'hidden_work': 'FALSE',
                    '_type': 'TRUE',
                },
                'cards': {
                    'ticker': 'TRUE',
                    'old': 'FALSE',
                },
            },
            'beta': {
                'cards': {
                    'other': 'TRUE',
                },
            },
        }
        for feature, groups in layout.items():
            for group, subtypes in groups.items():
                for subtype, availability in subtypes.items():
                    path = os.path.join(root, feature, group, subtype)
                    os.makedirs(os.path.join(path, 'utils'))
                    open(os.path.join(path, '__init__.py'), 'w', encoding='utf-8').close()
                    with open(
                        os.path.join(path, 'utils', 'settings.ini'), 'w', encoding='utf-8'
                    ) as handle:
                        handle.write(f'[settings]\nAVAILABILITY={availability}\n')

        options = discovery.get_kanban_options(features_roots=root, refresh=True)
        self.assertEqual([f['key'] for f in options['features']], ['alpha'])
        self.assertEqual(
            [s['label'] for s in options['module_subtypes']], ['alpha/work']
        )
        self.assertEqual(
            [c['key'] for c in options['card_types']], ['alpha', 'beta']
        )
        self.assertEqual(
            sorted(s['label'] for s in options['card_subtypes']),
            ['alpha/ticker', 'beta/other'],
        )
        scope = discovery.validate_scope(
            'card_subtype', 'alpha', 'ticker', features_roots=root
        )
        self.assertEqual(scope['scope_display'], 'card: alpha/ticker')
        with self.assertRaises(discovery.KanbanDiscoveryError):
            discovery.validate_scope(
                'card_subtype', 'alpha', 'old', features_roots=root
            )


class TestAiSettings(KanbanTestBase):
    def test_agents_permissions_providers_and_default_responder(self):
        data = self._init_board(ai_agents=[
            self._agent(
                'deepseek_harness', name='DSH', provider='deepseek',
                version='harness-1', instance_type='harness', is_default=True,
            ),
            self._agent(
                'claude_api', name='Claude', provider='anthropic',
                version='claude-3.5', instance_type='api',
                permissions={'collaboration': ['read_board', 'comment'],
                             'workspace_execute': True},
            ),
        ])
        agents = {a['identity']: a for a in data['ai_agents']}
        self.assertEqual(set(agents), {'deepseek_harness', 'claude_api'})
        self.assertTrue(agents['deepseek_harness']['can_execute_workspace'])
        self.assertTrue(agents['deepseek_harness']['requires_doing_approval'])
        self.assertFalse(agents['claude_api']['can_execute_workspace'])
        self.assertFalse(agents['claude_api']['requires_doing_approval'])
        self.assertEqual(
            agents['claude_api']['permissions']['collaboration'],
            ['read_board', 'comment'],
        )
        provider_names = {p['name'] for p in data['ai_providers']}
        self.assertIn('anthropic', provider_names)
        anthropic = next(p for p in data['ai_providers'] if p['name'] == 'anthropic')
        self.assertEqual(anthropic['versions'], ['claude-3.5'])

        # Update: make API agent default -> old default cleared.
        updated = board_proc.update_agent(2, 7, agents['claude_api']['agent_id'], {
            'plan_id': 2, 'module_id': 7,
            'is_default_responder': True, 'trigger_mode': 'mention_or_assign',
        })
        self.assertTrue(updated['is_default_responder'])
        self.assertEqual(updated['trigger_mode'], 'mention_or_assign')
        all_agents = board_proc.list_agents(2, 7)['agents']
        defaults = [a['identity'] for a in all_agents if a['is_default_responder']]
        self.assertEqual(defaults, ['claude_api'])

        # Validation: secret-like credential ref, duplicate identity, disabled default.
        with self.assertRaises(board_proc.KanbanValidationError):
            board_proc.create_agent(2, 7, self._agent('bad_cred', credential_ref='sk-123456'))
        with self.assertRaises(board_proc.KanbanConflictError):
            board_proc.create_agent(2, 7, self._agent('claude_api'))
        with self.assertRaises(board_proc.KanbanValidationError):
            board_proc.create_agent(2, 7, self._agent(
                'disabled_default', is_default=True, enabled=False
            ))
        with self.assertRaises(board_proc.KanbanValidationError):
            board_proc.create_agent(2, 7, self._agent('human'))

        # Providers: update versions, reject deleting in-use provider.
        provs = board_proc.list_providers(2, 7)['providers']
        anthropic_row = next(p for p in provs if p['name'] == 'anthropic')
        updated_provider = board_proc.update_provider(
            2, 7, anthropic_row['provider_id'],
            {'plan_id': 2, 'module_id': 7, 'versions': ['claude-3.5', 'claude-4']},
        )
        self.assertEqual(updated_provider['versions'], ['claude-3.5', 'claude-4'])
        with self.assertRaises(board_proc.KanbanConflictError):
            board_proc.delete_provider(2, 7, anthropic_row['provider_id'])
        custom = next(p for p in provs if p['name'] == 'custom')
        board_proc.delete_provider(2, 7, custom['provider_id'])
        self.assertEqual(
            [p['name'] for p in board_proc.list_providers(2, 7)['providers']],
            ['deepseek', 'anthropic'],
        )
        created_provider = board_proc.create_provider(2, 7, {
            'plan_id': 2, 'module_id': 7, 'name': 'openai',
            'display_name': 'OpenAI', 'versions': ['gpt-a', 'gpt-b'],
        })
        self.assertEqual(created_provider['versions'], ['gpt-a', 'gpt-b'])
        with self.assertRaises(board_proc.KanbanConflictError):
            board_proc.create_provider(2, 7, {
                'plan_id': 2, 'module_id': 7, 'name': 'openai', 'versions': [],
            })

        # Delete agent.
        board_proc.delete_agent(2, 7, updated['agent_id'])
        self.assertEqual(
            [a['identity'] for a in board_proc.list_agents(2, 7)['agents']],
            ['deepseek_harness'],
        )


class TestItemsAndAgents(KanbanTestBase):
    def test_items_without_ai_are_human_only(self):
        self._init_board()
        item = self._create_item(title='no ai item')
        self.assertEqual(item['status'], 'inbox')
        self.assertEqual(item['waiting_on'], 'none')
        self.assertEqual(item['source_board_kind'], '')

        result = board_proc.add_comment(2, 7, item['item_id'], {
            'plan_id': 2, 'module_id': 7, 'body': 'just a note', 'notify_agent': True,
        })
        self.assertEqual(result['item']['waiting_on'], 'none')
        self.assertEqual(len(result['item']['comments']), 1)
        moved = board_proc.move_item(2, 7, item['item_id'], {
            'plan_id': 2, 'module_id': 7, 'status': 'review',
        })
        self.assertEqual(moved['waiting_on'], 'human')
        self.assertEqual(
            [e['event_type'] for e in moved['events']],
            ['item_created', 'comment_added', 'item_moved'],
        )
        done = board_proc.move_item(2, 7, item['item_id'], {
            'plan_id': 2, 'module_id': 7, 'status': 'done',
        })
        self.assertEqual(done['waiting_on'], 'none')
        self.assertIsNotNone(done['completed_at'])

    def test_ai_item_mentions_assign_and_events(self):
        self._init_board(ai_agents=[
            self._agent('deepseek_harness', instance_type='harness'),
        ])
        item = self._create_item(title='ai item', needs_response=True)
        self.assertEqual(item['waiting_on'], 'agent')

        result = board_proc.add_comment(2, 7, item['item_id'], {
            'plan_id': 2, 'module_id': 7,
            'body': '@deepseek_harness please check', 'notify_agent': True,
        })
        self.assertEqual(result['item']['waiting_on'], 'agent')
        comment_event = [
            e for e in result['item']['events'] if e['event_type'] == 'comment_added'
        ][-1]
        self.assertEqual(comment_event['detail']['mentions'], ['deepseek_harness'])

        updated = board_proc.update_item(2, 7, item['item_id'], {
            'plan_id': 2, 'module_id': 7,
            'title': 'updated title', 'assigned_agent': 'deepseek_harness',
        })
        self.assertEqual(updated['title'], 'updated title')
        self.assertEqual(updated['assigned_agent'], 'deepseek_harness')
        self.assertEqual(
            [e['event_type'] for e in updated['events'][-2:]],
            ['item_updated', 'item_assigned'],
        )
        with self.assertRaises(board_proc.KanbanValidationError):
            board_proc.update_item(2, 7, item['item_id'], {
                'plan_id': 2, 'module_id': 7, 'assigned_agent': 'missing_ai',
            })

    def test_agent_brief_events_triggers_and_claim_single_responder(self):
        self._init_board(ai_agents=[
            self._agent('agent_one', instance_type='api', trigger_mode='all_events'),
            self._agent('agent_two', instance_type='api', trigger_mode='all_events'),
            self._agent('mention_ai', instance_type='api', trigger_mode='mention_or_assign'),
        ])
        item = self._create_item(title='needs two agents')
        item_id = item['item_id']
        feed = board_proc.get_agent_events(2, 7, agent_identity='agent_one')
        created_event = feed['events'][0]
        self.assertEqual(created_event['event_type'], 'item_created')
        self.assertEqual(
            sorted(created_event['eligible_agents']), ['agent_one', 'agent_two']
        )
        self.assertTrue(created_event['eligible_for_agent'])

        claim_one = board_proc.claim_event(2, 7, {
            'plan_id': 2, 'module_id': 7,
            'agent_identity': 'agent_one', 'event_id': created_event['event_id'],
        })
        self.assertTrue(claim_one['claimed'])
        self.assertEqual(claim_one['claimed_by'], 'agent_one')
        claim_two = board_proc.claim_event(2, 7, {
            'plan_id': 2, 'module_id': 7,
            'agent_identity': 'agent_two', 'event_id': created_event['event_id'],
        })
        self.assertFalse(claim_two['claimed'])
        self.assertEqual(claim_two['claimed_by'], 'agent_one')

        # Responding with a conflicting event claim is rejected.
        with self.assertRaises(board_proc.KanbanConflictError):
            board_proc.agent_respond({
                'plan_id': 2, 'module_id': 7,
                'agent_identity': 'agent_two', 'item_id': item_id,
                'message': 'too late', 'status': 'review',
                'event_id': created_event['event_id'],
            })
        responded = board_proc.agent_respond({
            'plan_id': 2, 'module_id': 7,
            'agent_identity': 'agent_one', 'item_id': item_id,
            'message': 'agent one handled it', 'status': 'review',
            'event_id': created_event['event_id'],
        })
        self.assertEqual(responded['comment']['author'], 'agent_one')
        self.assertEqual(responded['item']['status'], 'review')
        self.assertEqual(responded['item']['waiting_on'], 'human')
        claim = dao.get_claim(dao.get_board_by_module(2, 7)['BOARD_ID'],
                              created_event['event_id'])
        self.assertEqual(claim['STATUS'], 'completed')

        # Mention trigger: agent_two is all_events so @mention_ai gets both;
        # set agent_one/two disabled to isolate mention_ai? Instead check
        # eligible_agents includes mention_ai when mentioned.
        board_proc.add_comment(2, 7, item_id, {
            'plan_id': 2, 'module_id': 7,
            'body': 'hey @mention_ai look', 'notify_agent': False,
        })
        feed = board_proc.get_agent_events(2, 7, after_event_id=created_event['event_id'])
        mention_event = next(
            e for e in feed['events']
            if e['event_type'] == 'comment_added'
            and e['detail'].get('mentions') == ['mention_ai']
        )
        self.assertIn('mention_ai', mention_event['eligible_agents'])
        self.assertIn('agent_one', mention_event['eligible_agents'])

        # Idea author identity + permissions.
        idea = board_proc.agent_idea({
            'plan_id': 2, 'module_id': 7, 'agent_identity': 'agent_two',
            'title': 'AI idea', 'body': 'try this', 'priority': 'high',
        })
        self.assertEqual(idea['author'], 'agent_two')
        self.assertEqual(idea['kind'], 'idea')
        self.assertEqual(idea['status'], 'review')
        self.assertEqual(idea['waiting_on'], 'human')
        brief = board_proc.get_agent_brief(2, 7, agent_identity='agent_two')
        self.assertEqual(brief['agent_identity'], 'agent_two')
        self.assertIn(idea['item_id'], [e['item_id'] for e in brief['my_ideas']])

        # Pure API agent with move permission revoked cannot move.
        agent_two = dao.get_agent_by_identity(dao.get_board_by_module(2, 7)['BOARD_ID'],
                                              'agent_two')
        shared_agent = next(
            a for a in board_proc.list_agents(2, 7)['agents']
            if a['identity'] == 'agent_two'
        )
        self.assertTrue(shared_agent['permissions']['collaboration'])
        board_proc.update_agent(2, 7, shared_agent['agent_id'], {
            'plan_id': 2, 'module_id': 7,
            'permissions': {'collaboration': ['read_board'], 'workspace_execute': True},
        })
        with self.assertRaises(board_proc.KanbanConflictError):
            board_proc.agent_move({
                'plan_id': 2, 'module_id': 7, 'agent_identity': 'agent_two',
                'item_id': item_id, 'status': 'planned',
            })
        board_proc.delete_agent(2, 7, agent_two['AGENT_ID'])

    def test_default_responder_narrows_eligible_agents(self):
        self._init_board(ai_agents=[
            self._agent('default_ai', is_default=True),
            self._agent('other_ai'),
            self._agent('mention_ai', trigger_mode='mention_or_assign'),
        ])
        item = self._create_item(title='default responder')
        feed = board_proc.get_agent_events(2, 7)
        created_event = feed['events'][0]
        self.assertEqual(created_event['eligible_agents'], ['default_ai'])
        with self.assertRaises(board_proc.KanbanConflictError):
            board_proc.claim_event(2, 7, {
                'plan_id': 2, 'module_id': 7, 'agent_identity': 'other_ai',
                'event_id': created_event['event_id'],
            })
        claim = board_proc.claim_event(2, 7, {
            'plan_id': 2, 'module_id': 7, 'agent_identity': 'default_ai',
            'event_id': created_event['event_id'],
        })
        self.assertTrue(claim['claimed'])
        brief = board_proc.get_agent_brief(2, 7, agent_identity='default_ai')
        self.assertIn(item['item_id'], [i['item_id'] for i in brief['needs_response']])


class TestTransfers(KanbanTestBase):
    def test_kanban_to_kanban_copy_move_and_waiting_downgrade(self):
        # Source board with an AI agent.
        self._init_board(module_id=7, name='源看板', ai_agents=[
            self._agent('agent_a', instance_type='harness', version='harness-1'),
        ])
        source_item = self._create_item(
            title='Source item', body='full body', kind='idea',
            priority='high', tags='x, y', assigned_agent='agent_a',
        )
        item_id = source_item['item_id']
        board_proc.add_comment(2, 7, item_id, {
            'plan_id': 2, 'module_id': 7, 'body': 'a comment', 'notify_agent': True,
        })
        board_proc.move_item(2, 7, item_id, {
            'plan_id': 2, 'module_id': 7, 'status': 'review',
        })
        source_detail = board_proc.get_item(2, 7, item_id)
        original_created = source_detail['created_at']

        # Target board without AI.
        self._add_kanban_module(101)
        self._init_board(module_id=101, name='目标无AI', scope_type='card_type',
                         scope_feature='timer')

        result = transfer.transfer_items({
            'source': {'kind': 'kanban', 'plan_id': 2, 'module_id': 7},
            'target': {'kind': 'kanban', 'board_id': board_proc.get_board_data(2, 101)['board']['board_id']},
            'item_ids': [item_id],
            'mode': 'copy',
        })
        self.assertEqual(result['mode'], 'copy')
        self.assertEqual(result['count'], 1)
        self.assertEqual(result['downgraded_count'], 0)
        copied = result['items'][0]
        self.assertEqual(copied['waiting_on_before'], 'human')  # status review
        self.assertEqual(copied['waiting_on_after'], 'human')
        # Source item still active.
        self.assertEqual(board_proc.get_item(2, 7, item_id)['item_id'], item_id)

        target_data = board_proc.get_board_data(2, 101)
        self.assertEqual(len(target_data['items']), 1)
        target_item_id = target_data['items'][0]['item_id']
        target_detail = board_proc.get_item(2, 101, target_item_id)
        self.assertEqual(target_detail['title'], 'Source item')
        self.assertEqual(target_detail['kind'], 'idea')
        self.assertEqual(target_detail['priority'], 'high')
        self.assertEqual(target_detail['tags'], 'x, y')
        self.assertEqual(target_detail['author'], 'human')
        self.assertEqual(target_detail['created_at'], original_created)
        self.assertEqual(target_detail['source_board_kind'], 'kanban')
        self.assertEqual(target_detail['source_board_id'],
                         board_proc.get_board_data(2, 7)['board']['board_id'])
        self.assertEqual(target_detail['source_item_id'], item_id)
        self.assertEqual(target_detail['comments'][0]['body'], 'a comment')
        self.assertEqual(
            target_detail['comments'][0]['created_at'],
            source_detail['comments'][0]['created_at'],
        )
        event_types = [e['event_type'] for e in target_detail['events']]
        self.assertIn('item_created', event_types)
        self.assertIn('item_transferred', event_types)
        self.assertIn('comment_added', event_types)
        imported_events = [
            e for e in target_detail['events']
            if e['detail'].get('imported_from_transfer')
        ]
        self.assertTrue(imported_events)

        # Move an item that waits on an AI to a board without that AI.
        item2 = self._create_item(title='Waiting item', assigned_agent='agent_a')
        # Put it into inbox waiting on agent explicitly via move to inbox.
        item2 = board_proc.move_item(2, 7, item2['item_id'], {
            'plan_id': 2, 'module_id': 7, 'status': 'inbox',
        })
        self.assertEqual(item2['waiting_on'], 'agent')
        moved_result = transfer.transfer_items({
            'source': {'kind': 'kanban', 'plan_id': 2, 'module_id': 7},
            'target': {'kind': 'kanban', 'board_id': target_data['board']['board_id']},
            'item_ids': [item2['item_id']],
            'mode': 'move',
        })
        moved_item = moved_result['items'][0]
        self.assertEqual(moved_item['waiting_on_before'], 'agent')
        self.assertEqual(moved_item['waiting_on_after'], 'none')
        self.assertTrue(moved_item['downgraded'])
        moved_detail = board_proc.get_item(2, 101, moved_item['target_item_id'])
        self.assertEqual(moved_detail['waiting_on'], 'none')
        self.assertIn(
            'waiting_downgraded',
            [e['event_type'] for e in moved_detail['events']],
        )
        # Source item hidden after move.
        source_ids = [i['item_id'] for i in board_proc.get_board_data(2, 7)['items']]
        self.assertNotIn(item2['item_id'], source_ids)
        with self.assertRaises(board_proc.KanbanNotFoundError):
            board_proc.get_item(2, 7, item2['item_id'])

        # Copy to a board with a matching AI keeps waiting_on=agent.
        self._add_kanban_module(102)
        self._init_board(module_id=102, name='目标有AI', ai_agents=[
            self._agent('agent_a', instance_type='harness', version='harness-1'),
        ])
        item3 = self._create_item(title='Keep agent', assigned_agent='agent_a')
        item3 = board_proc.move_item(2, 7, item3['item_id'], {
            'plan_id': 2, 'module_id': 7, 'status': 'inbox',
        })
        copy3 = transfer.transfer_items({
            'source': {'kind': 'kanban', 'plan_id': 2, 'module_id': 7},
            'target': {'kind': 'kanban',
                       'board_id': board_proc.get_board_data(2, 102)['board']['board_id']},
            'item_ids': [item3['item_id']],
            'mode': 'copy',
        })
        self.assertFalse(copy3['items'][0]['downgraded'])
        self.assertEqual(copy3['items'][0]['waiting_on_after'], 'agent')

        # Audit records exist for source and target.
        source_board_id = board_proc.get_board_data(2, 7)['board']['board_id']
        audits = transfer.list_transfers(board_kind='kanban', board_id=source_board_id)
        self.assertGreaterEqual(audits['count'], 3)
        self.assertEqual(audits['transfers'][0]['mode'], 'copy')

    def test_list_boards_filters_orphans_and_shows_plan_module_location(self):
        self._init_board(module_id=7, name='当前看板', scope_type='generic')
        self._add_kanban_module(106, name='同计划看板')
        self._init_board(module_id=106, name='同计划看板', scope_type='generic')

        # Board created while its Plan was active, then the Plan is deleted.
        self._set_plan_flags(5, active='1', delete='0')
        self._add_kanban_module(107, plan_id=5, name='旧看板')
        self._init_board(plan_id=5, module_id=107, name='旧看板', scope_type='generic')
        self._set_plan_flags(5, active='1', delete='1')

        # Board whose module was disabled after initialization.
        self._add_kanban_module(108, name='停用看板')
        self._init_board(module_id=108, name='停用看板', scope_type='generic')
        self._set_module_flags(108, active='0', delete='0')

        listing = board_proc.list_boards(
            plan_id=2, module_id=7, source_kind='kanban',
            source_board_id=board_proc.get_board_data(2, 7)['board']['board_id'],
        )
        boards = listing['boards']
        kanban_boards = [b for b in boards if b['kind'] == 'kanban']
        names = {b['name'] for b in kanban_boards}
        self.assertIn('当前看板', names)
        self.assertIn('同计划看板', names)
        self.assertNotIn('旧看板', names)
        self.assertNotIn('停用看板', names)
        self.assertTrue(any(b['kind'] == 'harness_board' for b in boards))

        location = next(b for b in kanban_boards if b['name'] == '当前看板')
        self.assertEqual(location['plan_name'], '理财')
        self.assertEqual(location['module_name'], '我的看板')
        self.assertEqual(location['module_type'], 'agile')
        self.assertEqual(location['module_sub_type'], 'kanban')

        # Direct API access / transfer target to an invalid board is rejected.
        with self.assertRaises(board_proc.KanbanNotFoundError):
            board_proc.get_board_data(2, 108)
        with self.assertRaises(board_proc.KanbanNotFoundError):
            board_proc.get_board_data(5, 107)
        invalid_board_id = next(
            row['BOARD_ID'] for row in dao.list_boards() if row['MODULE_ID'] == 108
        )
        with self.assertRaises(board_proc.KanbanNotFoundError):
            transfer.transfer_items({
                'source': {'kind': 'kanban', 'plan_id': 2, 'module_id': 106},
                'target': {'kind': 'kanban', 'board_id': invalid_board_id},
                'item_ids': [1],
                'mode': 'copy',
            })

    def test_transfer_with_harness_board_both_directions_and_batch(self):
        # Seed harness board item.
        harness_item = harness_proc.create_item({
            'title': 'Harness card', 'body': 'harness body', 'kind': 'task',
            'priority': 'urgent', 'tags': 'h1, h2',
        })
        harness_item_id = harness_item['item_id']
        harness_proc.add_comment(harness_item_id, {
            'body': 'harness comment', 'notify_agent': True,
        })
        harness_proc.move_item(harness_item_id, {'status': 'review'})
        harness_detail = harness_proc.get_item(harness_item_id)

        # Kanban board with a matching AI.
        self._add_kanban_module(103)
        self._init_board(module_id=103, name='带AI看板', ai_agents=[
            self._agent('deepseek_harness', instance_type='harness', version='harness-1'),
        ])
        board_id = board_proc.get_board_data(2, 103)['board']['board_id']

        # Harness -> kanban (copy).
        result = transfer.transfer_items({
            'source': {'kind': 'harness_board'},
            'target': {'kind': 'kanban', 'board_id': board_id},
            'item_ids': [harness_item_id],
            'mode': 'copy',
        })
        self.assertEqual(result['count'], 1)
        target_id = result['items'][0]['target_item_id']
        target_detail = board_proc.get_item(2, 103, target_id)
        self.assertEqual(target_detail['title'], 'Harness card')
        self.assertEqual(target_detail['priority'], 'urgent')
        self.assertEqual(target_detail['author'], 'human')
        self.assertEqual(target_detail['source_board_kind'], 'harness_board')
        self.assertEqual(target_detail['source_item_id'], harness_item_id)
        self.assertEqual(target_detail['waiting_on'], 'human')
        self.assertEqual(target_detail['created_at'], harness_detail['created_at'])
        self.assertEqual(target_detail['comments'][0]['body'], 'harness comment')
        self.assertEqual(
            target_detail['comments'][0]['created_at'],
            harness_detail['comments'][0]['created_at'],
        )
        self.assertIn('item_created',
                      [e['event_type'] for e in target_detail['events']])
        # Original harness item untouched.
        self.assertEqual(harness_proc.get_item(harness_item_id)['item_id'], harness_item_id)

        # Kanban -> harness (copy): assigned to missing AI downgrades waiting.
        missing_ai_item = self._create_item(
            module_id=103, title='For missing AI', assigned_agent='deepseek_harness'
        )
        missing_ai_item = board_proc.move_item(2, 103, missing_ai_item['item_id'], {
            'plan_id': 2, 'module_id': 103, 'status': 'inbox',
        })
        self.assertEqual(missing_ai_item['waiting_on'], 'agent')
        # Reassign to an unknown-to-harness AI isn't allowed on this board;
        # create another API agent and use it.
        board_proc.create_agent(2, 103, self._agent(
            'other_api', instance_type='api', provider='deepseek', version='deepseek-chat'
        ))
        other_ai_item = self._create_item(
            module_id=103, title='For other AI', assigned_agent='other_api'
        )
        other_ai_item = board_proc.move_item(2, 103, other_ai_item['item_id'], {
            'plan_id': 2, 'module_id': 103, 'status': 'inbox',
        })
        self.assertEqual(other_ai_item['waiting_on'], 'agent')

        to_harness = transfer.transfer_items({
            'source': {'kind': 'kanban', 'plan_id': 2, 'module_id': 103},
            'target': {'kind': 'harness_board'},
            'item_ids': [missing_ai_item['item_id'], other_ai_item['item_id']],
            'mode': 'move',
        })
        self.assertEqual(to_harness['count'], 2)
        # deepseek_harness matches the built-in watcher AI, other_api does not.
        by_source = {item['source_item_id']: item for item in to_harness['items']}
        self.assertFalse(by_source[missing_ai_item['item_id']]['downgraded'])
        self.assertEqual(
            by_source[missing_ai_item['item_id']]['waiting_on_after'], 'agent'
        )
        self.assertTrue(by_source[other_ai_item['item_id']]['downgraded'])
        self.assertEqual(
            by_source[other_ai_item['item_id']]['waiting_on_after'], 'none'
        )
        harness_target = harness_proc.get_item(
            by_source[missing_ai_item['item_id']]['target_item_id']
        )
        self.assertEqual(harness_target['source_board_kind'], 'kanban')
        self.assertEqual(harness_target['source_board_id'], board_id)
        self.assertEqual(harness_target['source_item_id'], missing_ai_item['item_id'])
        self.assertTrue(any(
            e['event_type'] == 'item_transferred' for e in harness_target['events']
            if isinstance(e['detail'], dict) and e['detail'].get('imported_from_transfer') is None
        ))
        # Moved-out source items are hidden in kanban.
        source_ids = [i['item_id'] for i in board_proc.get_board_data(2, 103)['items']]
        self.assertNotIn(missing_ai_item['item_id'], source_ids)
        self.assertNotIn(other_ai_item['item_id'], source_ids)

        # Harness -> kanban (move): source harness item deleted.
        move_result = transfer.transfer_items({
            'source': {'kind': 'harness_board'},
            'target': {'kind': 'kanban', 'board_id': board_id},
            'item_ids': [harness_item_id],
            'mode': 'move',
        })
        self.assertEqual(move_result['mode'], 'move')
        with self.assertRaises(harness_proc.BoardNotFoundError):
            harness_proc.get_item(harness_item_id)

        # Watcher ignores transfer-related events.
        self.assertTrue(watcher.is_transfer_related_event({
            'event_type': 'item_transferred', 'detail': {},
        }))
        self.assertTrue(watcher.is_transfer_related_event({
            'event_type': 'item_created',
            'detail': {'imported_from_transfer': True},
        }))
        self.assertFalse(watcher.is_transfer_related_event({
            'event_type': 'item_created', 'detail': {},
        }))

    def test_transfer_validation_errors(self):
        self._init_board(module_id=7, name='源')
        source_board_id = board_proc.get_board_data(2, 7)['board']['board_id']
        item = self._create_item(title='A')
        self._add_kanban_module(104)
        # Uninitialized target board.
        self.assertFalse(board_proc.get_board_data(2, 104)['initialized'])
        with self.assertRaises(board_proc.KanbanConflictError):
            transfer.transfer_items({
                'source': {'kind': 'kanban', 'plan_id': 2, 'module_id': 7},
                'target': {'kind': 'kanban',
                           'board_id': board_proc.get_board_data(2, 104)['board']['board_id']},
                'item_ids': [item['item_id']],
                'mode': 'copy',
            })
        # Same board rejected.
        with self.assertRaises(transfer.KanbanTransferError):
            transfer.transfer_items({
                'source': {'kind': 'kanban', 'board_id': source_board_id},
                'target': {'kind': 'kanban', 'board_id': source_board_id},
                'item_ids': [item['item_id']],
                'mode': 'copy',
            })
        # Bad mode / missing item / target shape.
        with self.assertRaises(transfer.KanbanTransferError):
            transfer.transfer_items({
                'source': {'kind': 'kanban', 'board_id': source_board_id},
                'target': {'kind': 'harness_board'},
                'item_ids': [item['item_id']], 'mode': 'teleport',
            })
        with self.assertRaises(board_proc.KanbanNotFoundError):
            transfer.transfer_items({
                'source': {'kind': 'kanban', 'board_id': source_board_id},
                'target': {'kind': 'harness_board'},
                'item_ids': [9999], 'mode': 'copy',
            })
        with self.assertRaises(transfer.KanbanTransferError):
            transfer.transfer_items({
                'source': {'kind': 'kanban', 'board_id': source_board_id},
                'item_ids': [item['item_id']], 'mode': 'copy',
            })
        with self.assertRaises(transfer.KanbanTransferError):
            transfer.list_transfers(board_kind='bad')
        with self.assertRaises(transfer.KanbanTransferError):
            transfer.list_transfers(board_kind='kanban', board_id=source_board_id, limit=0)


class TestRoutes(KanbanTestBase):
    def _client(self):
        app = Flask(__name__)
        app.register_blueprint(routeKanban.agile_kanban_bp)
        return app.test_client()

    def test_route_lifecycle_and_errors(self):
        client = self._client()
        self.assertEqual(client.get('/agile/kanban/health').status_code, 200)
        options = client.get('/agile/kanban/options')
        self.assertEqual(options.status_code, 200)
        self.assertIn('scope_types', options.get_json()['data'])

        board_resp = client.post('/agile/kanban/board', json={'plan_id': 2, 'module_id': 7})
        self.assertEqual(board_resp.status_code, 200)
        self.assertFalse(board_resp.get_json()['data']['initialized'])

        init_resp = client.post('/agile/kanban/init', json={
            'plan_id': 2, 'module_id': 7, 'name': 'Route Board',
            'description': 'desc', 'scope_type': 'feature',
            'scope_feature': 'investment',
            'ai_agents': [self._agent(
                'route_ai', provider='deepseek', version='deepseek-chat',
                instance_type='api', trigger_mode='all_events',
            )],
        })
        self.assertEqual(init_resp.status_code, 200)
        init_data = init_resp.get_json()['data']
        self.assertTrue(init_data['initialized'])
        self.assertEqual(init_data['scope']['display'], 'feature: investment')
        self.assertEqual(len(init_data['ai_agents']), 1)

        # Re-init conflict.
        conflict = client.post('/agile/kanban/init', json={
            'plan_id': 2, 'module_id': 7, 'name': 'again', 'scope_type': 'generic',
        })
        self.assertEqual(conflict.status_code, 409)

        # Create item and comment/move.
        item_resp = client.post('/agile/kanban/items', json={
            'plan_id': 2, 'module_id': 7, 'title': 'Route item',
            'body': 'hello', 'priority': 'high', 'kind': 'request',
        })
        self.assertEqual(item_resp.status_code, 200)
        item = item_resp.get_json()['data']['item']
        self.assertEqual(item['waiting_on'], 'agent')

        detail = client.get(
            f"/agile/kanban/items/{item['item_id']}?plan_id=2&module_id=7"
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.get_json()['data']['item']['item_id'], item['item_id'])

        patch_resp = client.patch(f"/agile/kanban/items/{item['item_id']}", json={
            'plan_id': 2, 'module_id': 7, 'title': 'Renamed',
        })
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.get_json()['data']['item']['title'], 'Renamed')

        comment_resp = client.post(
            f"/agile/kanban/items/{item['item_id']}/comments",
            json={'plan_id': 2, 'module_id': 7, 'body': '@route_ai hi'},
        )
        self.assertEqual(comment_resp.status_code, 200)
        self.assertEqual(comment_resp.get_json()['data']['comment']['author'], 'human')

        move_resp = client.post(
            f"/agile/kanban/items/{item['item_id']}/move",
            json={'plan_id': 2, 'module_id': 7, 'status': 'planned'},
        )
        self.assertEqual(move_resp.status_code, 200)
        self.assertEqual(move_resp.get_json()['data']['item']['status'], 'planned')

        events_resp = client.get('/agile/kanban/events?plan_id=2&module_id=7')
        self.assertEqual(events_resp.status_code, 200)
        self.assertGreaterEqual(len(events_resp.get_json()['data']['events']), 4)

        # Settings: rename ok, scope change conflict.
        settings_ok = client.patch('/agile/kanban/settings', json={
            'plan_id': 2, 'module_id': 7, 'name': 'Renamed Board',
        })
        self.assertEqual(settings_ok.status_code, 200)
        settings_bad = client.patch('/agile/kanban/settings', json={
            'plan_id': 2, 'module_id': 7, 'scope_type': 'generic',
        })
        self.assertEqual(settings_bad.status_code, 409)

        # Providers / agents routes.
        providers = client.get('/agile/kanban/ai_providers?plan_id=2&module_id=7')
        self.assertEqual(providers.status_code, 200)
        new_provider = client.post('/agile/kanban/ai_providers', json={
            'plan_id': 2, 'module_id': 7, 'name': 'local',
            'display_name': 'Local', 'versions': ['v1'],
        })
        self.assertEqual(new_provider.status_code, 200)
        provider_id = new_provider.get_json()['data']['provider']['provider_id']
        patched = client.patch(f'/agile/kanban/ai_providers/{provider_id}', json={
            'plan_id': 2, 'module_id': 7, 'versions': ['v1', 'v2'],
        })
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(
            patched.get_json()['data']['provider']['versions'], ['v1', 'v2']
        )
        deleted = client.delete(f'/agile/kanban/ai_providers/{provider_id}', json={
            'plan_id': 2, 'module_id': 7,
        })
        self.assertEqual(deleted.status_code, 200)

        agents = client.get('/agile/kanban/ai_agents?plan_id=2&module_id=7')
        self.assertEqual(agents.status_code, 200)
        new_agent = client.post('/agile/kanban/ai_agents', json={
            'plan_id': 2, 'module_id': 7,
            **self._agent('added_ai', provider='local', version='v1',
                          instance_type='api'),
        })
        self.assertEqual(new_agent.status_code, 200)
        agent_id = new_agent.get_json()['data']['agent']['agent_id']
        patched_agent = client.patch(f'/agile/kanban/ai_agents/{agent_id}', json={
            'plan_id': 2, 'module_id': 7, 'prompt': 'new prompt',
        })
        self.assertEqual(patched_agent.status_code, 200)
        self.assertEqual(
            patched_agent.get_json()['data']['agent']['prompt'], 'new prompt'
        )

        # Agent brief/events/claim/respond/idea.
        brief = client.get(
            '/agile/kanban/agent/brief?plan_id=2&module_id=7&agent_identity=route_ai'
        )
        self.assertEqual(brief.status_code, 200)
        self.assertEqual(brief.get_json()['data']['agent_identity'], 'route_ai')
        agent_events = client.get(
            '/agile/kanban/agent/events?plan_id=2&module_id=7&agent_identity=route_ai'
        )
        self.assertEqual(agent_events.status_code, 200)
        event_list = agent_events.get_json()['data']['events']
        created_evt = next(e for e in event_list if e['event_type'] == 'item_created')
        claim = client.post('/agile/kanban/agent/claim', json={
            'plan_id': 2, 'module_id': 7,
            'agent_identity': 'route_ai', 'event_id': created_evt['event_id'],
        })
        self.assertEqual(claim.status_code, 200)
        self.assertTrue(claim.get_json()['data']['claimed'])

        respond = client.post('/agile/kanban/agent/respond', json={
            'plan_id': 2, 'module_id': 7, 'agent_identity': 'route_ai',
            'item_id': item['item_id'], 'message': 'route reply', 'status': 'review',
            'event_id': created_evt['event_id'],
        })
        self.assertEqual(respond.status_code, 200)
        self.assertEqual(respond.get_json()['data']['comment']['author'], 'route_ai')

        idea = client.post('/agile/kanban/agent/idea', json={
            'plan_id': 2, 'module_id': 7, 'agent_identity': 'route_ai',
            'title': 'route idea', 'body': 'body',
        })
        self.assertEqual(idea.status_code, 200)
        self.assertEqual(idea.get_json()['data']['item']['author'], 'route_ai')

        comment = client.post('/agile/kanban/agent/comment', json={
            'plan_id': 2, 'module_id': 7, 'agent_identity': 'route_ai',
            'item_id': item['item_id'], 'body': 'agent comment',
        })
        self.assertEqual(comment.status_code, 200)
        move = client.post('/agile/kanban/agent/move', json={
            'plan_id': 2, 'module_id': 7, 'agent_identity': 'route_ai',
            'item_id': item['item_id'], 'status': 'done',
        })
        self.assertEqual(move.status_code, 200)
        self.assertEqual(move.get_json()['data']['item']['status'], 'done')

        delete_agent = client.delete(f'/agile/kanban/ai_agents/{agent_id}', json={
            'plan_id': 2, 'module_id': 7,
        })
        self.assertEqual(delete_agent.status_code, 200)

        # Transfer routes.
        self._add_kanban_module(105)
        client.post('/agile/kanban/init', json={
            'plan_id': 2, 'module_id': 105, 'name': 'Target', 'scope_type': 'generic',
        })
        boards = client.get(
            '/agile/kanban/boards?plan_id=2&module_id=7&source_kind=kanban'
        )
        self.assertEqual(boards.status_code, 200)
        board_list = boards.get_json()['data']['boards']
        self.assertTrue(any(b['kind'] == 'harness_board' for b in board_list))
        target_board = next(
            b for b in board_list
            if b['kind'] == 'kanban' and b['module_id'] == 105
        )
        transfer_resp = client.post('/agile/kanban/transfer', json={
            'source': {'kind': 'kanban', 'plan_id': 2, 'module_id': 7},
            'target': {'kind': 'kanban', 'board_id': target_board['board_id']},
            'item_ids': [item['item_id']],
            'mode': 'copy',
        })
        self.assertEqual(transfer_resp.status_code, 200)
        self.assertEqual(transfer_resp.get_json()['data']['count'], 1)
        audit = client.get('/agile/kanban/transfers?plan_id=2&module_id=7')
        self.assertEqual(audit.status_code, 200)
        self.assertGreaterEqual(audit.get_json()['data']['count'], 1)

        # Error mappings.
        self.assertEqual(
            client.get('/agile/kanban/items/9999?plan_id=2&module_id=7').status_code,
            404,
        )
        self.assertEqual(
            client.post('/agile/kanban/items', json={
                'plan_id': 2, 'module_id': 7, 'title': '',
            }).status_code,
            400,
        )


if __name__ == '__main__':
    unittest.main()
