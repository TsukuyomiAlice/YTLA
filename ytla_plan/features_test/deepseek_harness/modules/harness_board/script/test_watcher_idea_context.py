# encoding = utf-8

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from features.deepseek_harness.modules.harness_board.script import (
    scriptHarnessBoardWatcher as watcher,
)

# These tests mock DSH runs and should not write audit records to the user's
# real global audit database.
watcher.AUDIT_ENABLED = False


class _FailingBoardApi:
    def board(self):
        raise watcher.BoardApiError('HTTP 500: board unavailable')


def _sample_items():
    long_title = '超长标题' * 50
    return [
        {
            'item_id': 501,
            'title': '近期协作想法',
            'kind': 'idea',
            'status': 'review',
            'waiting_on': 'human',
            'tags': 'daily-idea, idea-collaboration',
            'created_at': '2026-12-19T03:00:00Z',
        },
        {
            'item_id': 502,
            'title': '近期框架想法',
            'kind': 'idea',
            'status': 'done',
            'waiting_on': 'none',
            'tags': 'daily-idea, idea-framework',
            'created_at': '2026-12-18T03:00:00Z',
        },
        {
            'item_id': 503,
            'title': '等待决定的想法',
            'kind': 'idea',
            'status': 'planned',
            'waiting_on': 'human',
            'tags': 'idea-feature',
            'created_at': '2026-12-17T03:00:00Z',
        },
        {
            'item_id': 504,
            'title': '请求不应出现',
            'kind': 'request',
            'status': 'review',
            'waiting_on': 'human',
            'tags': 'daily-idea, idea-feature',
            'created_at': '2026-12-19T03:00:00Z',
        },
        {
            'item_id': 505,
            'title': '已经交给DSH的想法',
            'kind': 'idea',
            'status': 'inbox',
            'waiting_on': 'agent',
            'tags': 'idea-feature',
            'created_at': '2026-12-19T03:00:00Z',
        },
        {
            'item_id': 506,
            'title': long_title,
            'kind': 'idea',
            'status': 'review',
            'waiting_on': 'none',
            'tags': 'daily-idea, idea-feature',
            'created_at': '2026-12-20T00:30:00Z',
        },
    ], long_title


class _DegradedBoardApi:
    def __init__(self):
        self.created = []

    def board(self):
        raise watcher.BoardApiError('HTTP 500: board unavailable')

    def idea(self, payload):
        self.created.append(payload)
        return {'item_id': 900 + len(self.created)}


class TestWatcherIdeaContext(unittest.TestCase):
    def test_prompt_includes_recent_and_pending_summaries(self):
        items, long_title = _sample_items()
        context = watcher.collect_idea_context({'items': items})

        recent = context['recent_daily_ideas']
        self.assertEqual([entry['item_id'] for entry in recent], [506, 501, 502])
        self.assertEqual(
            [entry['item_id'] for entry in context['pending_human_ideas']],
            [501, 503],
        )
        truncated = recent[0]
        self.assertEqual(truncated['category'], 'feature')
        self.assertEqual(truncated['status'], 'review')
        self.assertEqual(truncated['date'], '2026-12-20')
        self.assertLessEqual(len(truncated['title']), watcher.IDEA_CONTEXT_TITLE_LIMIT)
        self.assertTrue(truncated['title'].endswith('…'))
        self.assertNotIn(long_title, truncated['title'])

        prompt = watcher.build_idea_prompt('2026-12-20', 0, 3, 3, context)
        self.assertIn(
            '近期已提出想法（请避免重复；如确有延续价值需说明差异或直接跳过）：',
            prompt,
        )
        self.assertIn('仍待人类确认的想法：', prompt)
        self.assertIn('#501 [collaboration] 近期协作想法（状态：review，日期：2026-12-19）', prompt)
        self.assertIn('#502 [framework] 近期框架想法（状态：done，日期：2026-12-18）', prompt)
        self.assertIn('#503 [feature] 等待决定的想法（状态：planned，日期：2026-12-17）', prompt)
        self.assertIn('超长标题', prompt)
        self.assertNotIn(long_title, prompt)
        self.assertNotIn('请求不应出现', prompt)
        self.assertNotIn('已经交给DSH的想法', prompt)

    def test_recent_daily_ideas_and_pending_are_limited(self):
        items = [
            {
                'item_id': 700 + index,
                'title': f'旧想法{index}',
                'kind': 'idea',
                'status': 'done',
                'waiting_on': 'none',
                'tags': 'daily-idea, idea-framework',
                'created_at': f'2026-11-{index + 1:02d}T03:00:00Z',
            }
            for index in range(watcher.IDEA_CONTEXT_RECENT_LIMIT + 5)
        ]
        context = watcher.collect_idea_context({'items': items})
        recent = context['recent_daily_ideas']
        self.assertEqual(len(recent), watcher.IDEA_CONTEXT_RECENT_LIMIT)
        self.assertEqual(recent[0]['item_id'], 700 + watcher.IDEA_CONTEXT_RECENT_LIMIT + 4)
        self.assertNotIn(700, [entry['item_id'] for entry in recent])
        self.assertEqual(context['pending_human_ideas'], [])

    def test_api_failure_degrades_and_does_not_block_daily_ideas(self):
        api = _DegradedBoardApi()
        with tempfile.TemporaryDirectory() as tmp:
            state = watcher.WatcherState(Path(tmp) / 'watcher_state.json')
            state.data = {
                'last_idea_date': '2026-12-20',
                'idea_status': 'failed',
                'idea_count': 2,
                'idea_item_ids': [1, 2],
                'idea_attempt_at': '2026-12-20T00:00:00Z',
            }
            answer = json.dumps({
                'ideas': [{
                    'category': 'collaboration',
                    'ready_to_implement': True,
                    'title': '降级后仍可建卡',
                    'body': '动机和具体方案。',
                    'priority': 'medium',
                    'tags': ['custom'],
                }],
            }, ensure_ascii=False)
            with mock.patch.object(watcher, 'run_dsh', return_value=answer) as run_mock:
                handled = watcher.maybe_handle_daily_ideas(
                    api,
                    state,
                    Path('dsh.cmd'),
                    'test-key',
                    10,
                    1800,
                    9,
                    False,
                    now=datetime(2026, 12, 20, 10, 0, tzinfo=watcher.IDEA_TIMEZONE),
                )

        self.assertTrue(handled)
        self.assertEqual(run_mock.call_count, 1)
        prompt = run_mock.call_args.args[1]
        self.assertEqual(
            prompt,
            watcher.build_idea_prompt('2026-12-20', 2, 1, 3, None),
        )
        self.assertNotIn('近期已提出想法', prompt)
        self.assertNotIn('仍待人类确认的想法', prompt)
        self.assertIn('Ideas already created today: 2', prompt)
        self.assertIn('Ideas you may propose now: 0-1', prompt)
        self.assertEqual(len(api.created), 1)
        self.assertEqual(state.data['idea_status'], 'done')
        self.assertEqual(state.data['idea_count'], 3)
        self.assertEqual(state.data['idea_item_ids'], [1, 2, 901])

    def test_fetch_idea_context_returns_none_on_api_failure(self):
        self.assertIsNone(watcher.fetch_idea_context(_FailingBoardApi()))

    def test_quota_and_response_parsing_unchanged(self):
        context = watcher.collect_idea_context({'items': _sample_items()[0]})
        prompt = watcher.build_idea_prompt('2026-12-20', 2, 1, 3, context)
        self.assertIn('Ideas already created today: 2', prompt)
        self.assertIn('Hard daily cap: 3 (all categories combined)', prompt)
        self.assertIn('Ideas you may propose now: 0-1', prompt)
        self.assertIn('"ideas": [', prompt)
        self.assertIn('"ready_to_implement": false', prompt)

        over_quota = json.dumps({'ideas': [
            {'category': 'collaboration', 'title': 'A', 'body': 'body'},
            {'category': 'feature', 'title': 'B', 'body': 'body'},
        ]})
        with self.assertRaises(ValueError):
            watcher.parse_ideas_response(over_quota, 1)

        valid = json.dumps({'ideas': [{
            'category': 'framework',
            'ready_to_implement': True,
            'title': 'A',
            'body': 'body',
            'priority': 'high',
            'tags': ['custom'],
        }]}, ensure_ascii=False)
        ideas = watcher.parse_ideas_response(valid, 1)
        self.assertEqual(len(ideas), 1)
        self.assertFalse(ideas[0]['ready_to_implement'])
        self.assertTrue(ideas[0]['tags'].startswith('daily-idea, idea-framework'))
        self.assertNotIn('ready-to-implement', ideas[0]['tags'])
        self.assertTrue(ideas[0]['body'].startswith('类别：改善项目框架'))


if __name__ == '__main__':
    unittest.main()
