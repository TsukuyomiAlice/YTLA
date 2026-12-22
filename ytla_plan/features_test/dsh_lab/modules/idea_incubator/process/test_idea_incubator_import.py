# encoding = utf-8

import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_test_logs_')

from core.classic.frame.database.process import processDatabaseSqlite
from features.dsh_lab.modules.idea_incubator.process import processIdeaIncubator as process
from features.dsh_lab.modules.idea_incubator.dao import daoIdeaIncubator as dao


class _FakeResponse:
    def __init__(self, payload):
        self._data = json.dumps(payload, ensure_ascii=False).encode('utf-8')

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _board_payload(items):
    return {'success': True, 'data': {'items': items}}


DAILY_IDEA_ITEMS = [
    {
        'item_id': 101,
        'title': 'Framework idea',
        'body': 'Improve the framework.',
        'kind': 'idea',
        'tags': 'daily-idea, idea-framework, ready-to-implement',
    },
    {
        'item_id': 102,
        'title': 'Collaboration idea',
        'body': 'Improve collaboration.',
        'kind': 'idea',
        'tags': 'daily-idea, idea-collaboration',
    },
    {
        'item_id': 103,
        'title': 'Feature idea',
        'body': 'Try a new feature.',
        'kind': 'idea',
        'tags': 'idea-feature, daily-idea',
    },
    {
        'item_id': 104,
        'title': 'Untagged category idea',
        'body': 'x' * 1500,
        'kind': 'idea',
        'tags': 'daily-idea',
    },
    {
        'item_id': 105,
        'title': 'A request, not an idea',
        'body': 'Ignore me.',
        'kind': 'request',
        'tags': 'daily-idea, idea-feature',
    },
    {
        'item_id': 106,
        'title': 'An idea without daily tag',
        'body': 'Ignore me too.',
        'kind': 'idea',
        'tags': 'self-idea, idea-feature',
    },
]


class TestIdeaIncubatorImport(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._original_db_folder = processDatabaseSqlite.db_folder_path
        processDatabaseSqlite.db_folder_path = os.path.join(self._tmp.name, 'data')
        dao._schema_ready = False
        os.environ.pop(process.const.BOARD_API_ENV, None)

    def tearDown(self):
        processDatabaseSqlite.db_folder_path = self._original_db_folder
        dao._schema_ready = False
        os.environ.pop(process.const.BOARD_API_ENV, None)
        self._tmp.cleanup()

    def _import_with_items(self, items, payload=None):
        response = _FakeResponse(_board_payload(items))
        with mock.patch(
            'features.dsh_lab.modules.idea_incubator.process.'
            'processIdeaIncubator.urllib.request.urlopen',
            return_value=response,
        ):
            return process.import_board_ideas(payload if payload is not None else {})

    def test_import_maps_categories_filters_daily_ideas_and_uses_defaults(self):
        result = self._import_with_items(DAILY_IDEA_ITEMS)

        self.assertEqual(result['imported_count'], 4)
        self.assertEqual(result['skipped_count'], 0)
        self.assertEqual(result['scanned_count'], 4)
        self.assertEqual(result['board_api_base'], 'http://127.0.0.1:5000')

        ideas = {idea['board_card_id']: idea for idea in result['imported']}
        self.assertEqual(set(ideas), {101, 102, 103, 104})
        self.assertEqual(ideas[101]['category'], 'framework')
        self.assertEqual(ideas[102]['category'], 'collaboration')
        self.assertEqual(ideas[103]['category'], 'feature')
        self.assertEqual(ideas[104]['category'], 'feature')
        for idea in ideas.values():
            self.assertEqual(idea['status'], 'proposed')
            self.assertEqual(idea['target_feature'], '')
        self.assertEqual(ideas[101]['title'], 'Framework idea')
        self.assertEqual(ideas[101]['notes'], 'Improve the framework.')
        self.assertLessEqual(len(ideas[104]['notes']), process.const.MAX_IMPORT_NOTES_CHARS)
        self.assertTrue(ideas[104]['notes'].endswith('…'))

    def test_reimport_dedupes_by_board_card_id(self):
        first = self._import_with_items(DAILY_IDEA_ITEMS)
        second = self._import_with_items(DAILY_IDEA_ITEMS)

        self.assertEqual(first['imported_count'], 4)
        self.assertEqual(second['imported_count'], 0)
        self.assertEqual(second['skipped_count'], 4)
        self.assertEqual(second['imported'], [])
        listed = process.list_ideas()
        self.assertEqual(listed['count'], 4)

    def test_import_skips_card_already_linked_manually(self):
        manual = process.create_idea(
            {
                'title': 'Manual idea',
                'category': 'collaboration',
                'status': 'incubating',
                'board_card_id': 102,
                'target_feature': 'dsh_lab',
                'notes': 'Keep me.',
            }
        )['idea']
        result = self._import_with_items(DAILY_IDEA_ITEMS[:2])

        self.assertEqual(result['imported_count'], 1)
        self.assertEqual(result['skipped_count'], 1)
        self.assertEqual(result['imported'][0]['board_card_id'], 101)
        unchanged = process.get_idea(manual['idea_id'])
        self.assertEqual(unchanged['title'], 'Manual idea')
        self.assertEqual(unchanged['status'], 'incubating')
        self.assertEqual(unchanged['target_feature'], 'dsh_lab')
        self.assertEqual(unchanged['notes'], 'Keep me.')

    def test_configured_board_api_base_is_used(self):
        response = _FakeResponse(_board_payload([]))
        with mock.patch.dict(
            os.environ, {process.const.BOARD_API_ENV: 'http://127.0.0.1:5999/'}
        ), mock.patch(
            'features.dsh_lab.modules.idea_incubator.process.'
            'processIdeaIncubator.urllib.request.urlopen',
            return_value=response,
        ) as urlopen:
            result = process.import_board_ideas({})

        self.assertEqual(result['imported_count'], 0)
        request = urlopen.call_args[0][0]
        self.assertEqual(request.full_url, 'http://127.0.0.1:5999/harness_board/board')

    def test_board_fetch_failure_raises_clear_error(self):
        with mock.patch(
            'features.dsh_lab.modules.idea_incubator.process.'
            'processIdeaIncubator.urllib.request.urlopen',
            side_effect=urllib.error.URLError('connection refused'),
        ):
            with self.assertRaises(process.IdeaIncubatorBoardError) as ctx:
                process.import_board_ideas({})

        self.assertIn('Harness Board', str(ctx.exception))
        self.assertIn('connection refused', str(ctx.exception))

    def test_route_returns_502_when_board_is_unavailable(self):
        from flask import Flask
        from features.dsh_lab.modules.idea_incubator.routes import routeIdeaIncubator

        app = Flask(__name__)
        app.register_blueprint(routeIdeaIncubator.dsh_lab_idea_incubator_bp)
        with mock.patch.object(
            routeIdeaIncubator.ideas,
            'import_board_ideas',
            side_effect=routeIdeaIncubator.ideas.IdeaIncubatorBoardError(
                '无法连接 Harness Board'
            ),
        ):
            response = app.test_client().post(
                '/dsh_lab/idea_incubator/ideas/import_board',
                json={},
            )

        self.assertEqual(response.status_code, 502)
        body = response.get_json()
        self.assertFalse(body['success'])
        self.assertIn('Harness Board', body['message'])


if __name__ == '__main__':
    unittest.main()
