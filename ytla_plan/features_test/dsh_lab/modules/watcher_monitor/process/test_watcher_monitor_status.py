# encoding = utf-8

import hashlib
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_test_logs_')

from flask import Flask

from features.dsh_lab.modules.watcher_monitor.process import (
    processWatcherMonitor as monitor,
)
from features.dsh_lab.modules.watcher_monitor.routes import routeWatcherMonitor

WATCHER_DIR = ('deepseek_harness', 'harness_board')
FIXED_NOW = datetime(2026, 12, 22, 1, 30, tzinfo=timezone.utc)
TODAY = '2026-12-22'


class TestWatcherMonitorStatus(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._data_dir = os.path.join(self._tmp.name, 'data')
        self._watcher_dir = os.path.join(self._data_dir, *WATCHER_DIR)
        os.makedirs(self._watcher_dir)
        self._state_path = os.path.join(self._watcher_dir, 'watcher_state.json')
        self._log_path = os.path.join(self._watcher_dir, 'watcher.log')

    def tearDown(self):
        self._tmp.cleanup()

    def _write_state(self, state):
        with open(self._state_path, 'w', encoding='utf-8') as handle:
            json.dump(state, handle, ensure_ascii=False)

    def _status(self, log_lines=None):
        return monitor.get_status(
            log_lines,
            now=FIXED_NOW,
            data_source_path=self._data_dir,
        )

    def _client(self):
        app = Flask(__name__)
        app.register_blueprint(routeWatcherMonitor.dsh_lab_watcher_monitor_bp)
        return app.test_client()

    def _snapshot(self):
        snapshot = {}
        for base, dirs, files in os.walk(self._data_dir):
            dirs.sort()
            for name in sorted(files):
                path = os.path.join(base, name)
                relative = os.path.relpath(path, self._data_dir)
                with open(path, 'rb') as handle:
                    digest = hashlib.sha256(handle.read()).hexdigest()
                stat = os.stat(path)
                snapshot[relative] = (stat.st_size, stat.st_mtime_ns, digest)
        return snapshot

    def test_missing_state_returns_exists_false_and_does_not_create_files(self):
        result = self._status(10)

        self.assertFalse(result['exists'])
        self.assertIsNone(result['parse_error'])
        self.assertIsNone(result['last_event_id'])
        self.assertIsNone(result['updated_at'])
        self.assertIsNone(result['last_poll_at'])
        self.assertIsNone(result['idea_status'])
        self.assertEqual(result['idea_count'], 0)
        self.assertEqual(result['idea_item_ids'], [])
        self.assertEqual(result['daily_idea'], {
            'today': TODAY,
            'timezone': 'Asia/Shanghai',
            'max_daily_quota': 3,
            'is_today': False,
            'today_status': 'not_started',
            'today_count': 0,
            'remaining_quota': 3,
        })
        self.assertIsNone(result['inflight_event'])
        self.assertEqual(result['processed_events'], {
            'count': 0,
            'last_processed_at': None,
        })
        self.assertFalse(result['log_tail']['exists'])
        self.assertEqual(result['log_tail']['lines'], [])

        with mock.patch.object(
            monitor.ytla_config, 'DATA_SOURCE_PATH', self._data_dir
        ):
            response = self._client().get('/dsh_lab/watcher_monitor/status')

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body['success'])
        self.assertFalse(body['data']['exists'])
        self.assertFalse(os.path.exists(self._state_path))
        self.assertFalse(os.path.exists(self._log_path))

    def test_old_state_missing_fields_uses_defaults(self):
        self._write_state({
            'last_event_id': 42,
            'last_poll_at': '2026-12-22T01:29:00Z',
        })

        result = self._status()

        self.assertTrue(result['exists'])
        self.assertEqual(result['last_event_id'], 42)
        self.assertEqual(result['last_poll_at'], '2026-12-22T01:29:00Z')
        self.assertIsNone(result['updated_at'])
        self.assertIsNone(result['last_idea_date'])
        self.assertIsNone(result['idea_status'])
        self.assertEqual(result['idea_count'], 0)
        self.assertEqual(result['idea_item_ids'], [])
        self.assertIsNone(result['idea_attempt_at'])
        self.assertIsNone(result['inflight_event'])
        self.assertEqual(result['processed_events']['count'], 0)
        self.assertEqual(result['daily_idea']['today_status'], 'not_started')
        self.assertEqual(result['daily_idea']['remaining_quota'], 3)

    def test_invalid_state_file_reports_parse_error_without_raising(self):
        with open(self._state_path, 'w', encoding='utf-8') as handle:
            handle.write('{not json')

        result = self._status()

        self.assertTrue(result['exists'])
        self.assertIsNotNone(result['parse_error'])
        self.assertIsNone(result['last_event_id'])
        self.assertEqual(result['daily_idea']['remaining_quota'], 3)

    def test_daily_idea_running_done_failed_statuses_for_today(self):
        for status in ('running', 'done', 'failed'):
            with self.subTest(status=status):
                self._write_state({
                    'last_idea_date': TODAY,
                    'idea_status': status,
                    'idea_count': 2,
                    'idea_item_ids': [101, 102],
                    'idea_attempt_at': '2026-12-22T01:20:00Z',
                })
                result = self._status()

                daily = result['daily_idea']
                self.assertTrue(daily['is_today'])
                self.assertEqual(daily['today_status'], status)
                self.assertEqual(daily['today_count'], 2)
                self.assertEqual(daily['remaining_quota'], 1)
                self.assertEqual(result['idea_item_ids'], [101, 102])

    def test_remaining_quota_is_clamped_to_zero(self):
        self._write_state({
            'last_idea_date': TODAY,
            'idea_status': 'done',
            'idea_count': 5,
        })

        daily = self._status()['daily_idea']

        self.assertEqual(daily['today_count'], 5)
        self.assertEqual(daily['remaining_quota'], 0)

    def test_cross_day_quota_resets_and_yesterday_status_is_not_today(self):
        self._write_state({
            'last_idea_date': '2026-12-21',
            'idea_status': 'done',
            'idea_count': 3,
            'idea_item_ids': [90, 91, 92],
            'idea_attempt_at': '2026-12-21T01:10:00Z',
        })

        result = self._status()
        daily = result['daily_idea']

        self.assertFalse(daily['is_today'])
        self.assertEqual(daily['today'], TODAY)
        self.assertEqual(daily['today_status'], 'not_started')
        self.assertEqual(daily['today_count'], 0)
        self.assertEqual(daily['remaining_quota'], 3)
        self.assertEqual(result['last_idea_date'], '2026-12-21')
        self.assertEqual(result['idea_status'], 'done')
        self.assertEqual(result['idea_count'], 3)

    def test_inflight_summary_and_processed_events_summary(self):
        self._write_state({
            'last_event_id': 109,
            'updated_at': '2026-12-22T01:29:30Z',
            'inflight_event': {
                'run_id': 'run-123',
                'pid': 4321,
                'event_id': 109,
                'event_ids': [109],
                'item_id': 13,
                'action': 'execute',
                'started_at': '2026-12-22T01:29:00Z',
                'fingerprint': 'abc123def456',
                'events': [{'event_id': 109, 'item_id': 13}],
            },
            'processed_events': [
                {
                    'event_id': 1,
                    'processed_at': '2026-12-20T02:45:30Z',
                    'outcome': 'completed',
                },
                {
                    'event_id': 2,
                    'processed_at': '2026-12-22T01:10:00Z',
                    'outcome': 'failed',
                },
            ],
        })

        result = self._status()

        inflight = result['inflight_event']
        self.assertEqual(inflight, {
            'run_id': 'run-123',
            'pid': 4321,
            'event_id': 109,
            'event_ids': [109],
            'item_id': 13,
            'action': 'execute',
            'started_at': '2026-12-22T01:29:00Z',
            'fingerprint': 'abc123def456',
            'age_seconds': 60,
        })
        self.assertNotIn('events', inflight)
        self.assertEqual(result['processed_events'], {
            'count': 2,
            'last_processed_at': '2026-12-22T01:10:00Z',
        })

    def test_log_tail_limits_lines_truncates_long_lines_and_redacts_secrets(self):
        lines = [f'line {index}' for index in range(1, 251)]
        lines.append('long ' + 'x' * 800)
        lines.append('DEEPSEEK_API_KEY=sk-abcdefgh12345678')
        lines.append('token sk-ZYXWVUTS987654321')
        with open(self._log_path, 'w', encoding='utf-8') as handle:
            handle.write('\n'.join(lines) + '\n')

        result = self._status(4)
        tail = result['log_tail']

        self.assertTrue(tail['exists'])
        self.assertEqual(tail['requested_lines'], 4)
        self.assertEqual(tail['returned_lines'], 4)
        self.assertEqual(tail['max_lines'], 200)
        self.assertEqual(tail['max_line_chars'], 500)
        self.assertEqual(tail['shortened_lines'], 1)
        self.assertEqual(len(tail['lines']), 4)
        self.assertEqual(tail['lines'][0], 'line 250')
        self.assertEqual(tail['lines'][1], 'long ' + 'x' * 494 + '…')
        self.assertLessEqual(len(tail['lines'][1]), 500)
        self.assertIn('DEEPSEEK_API_KEY=***', tail['lines'][2])
        self.assertNotIn('sk-abcdefgh12345678', tail['lines'][2])
        self.assertEqual(tail['lines'][3], 'token sk-***')

        default_tail = self._status()['log_tail']
        self.assertEqual(default_tail['requested_lines'], 50)
        self.assertEqual(default_tail['returned_lines'], 50)
        self.assertEqual(len(default_tail['lines']), 50)

        capped = self._status(9999)['log_tail']
        self.assertEqual(capped['requested_lines'], 200)
        self.assertEqual(capped['returned_lines'], 200)
        self.assertEqual(capped['lines'][-1], 'token sk-***')

        disabled = self._status(0)['log_tail']
        self.assertEqual(disabled['requested_lines'], 0)
        self.assertEqual(disabled['returned_lines'], 0)
        self.assertEqual(disabled['lines'], [])

    def test_log_tail_reads_bounded_tail_without_partial_first_line(self):
        total_lines = 3000
        with open(self._log_path, 'w', encoding='utf-8') as handle:
            for index in range(total_lines):
                handle.write(f'entry-{index:05d}-' + 'y' * 190 + '\n')

        tail = self._status(3)['log_tail']

        self.assertEqual(tail['returned_lines'], 3)
        self.assertTrue(tail['lines'][0].startswith('entry-02997-'))
        self.assertTrue(tail['lines'][2].startswith('entry-02999-'))
        expected_len = len('entry-00000-' + 'y' * 190)
        self.assertTrue(all(len(line) == expected_len for line in tail['lines']))

    def test_route_status_parameters_and_does_not_modify_files(self):
        self._write_state({
            'last_event_id': 108,
            'updated_at': '2026-12-22T01:28:00Z',
            'last_idea_date': TODAY,
            'idea_status': 'done',
            'idea_count': 2,
            'idea_item_ids': [12, 13],
            'idea_attempt_at': '2026-12-22T01:20:00Z',
            'inflight_event': None,
            'processed_events': [],
        })
        with open(self._log_path, 'w', encoding='utf-8') as handle:
            handle.write('one\ntwo\nthree\n')
        before = self._snapshot()

        with mock.patch.object(
            monitor.ytla_config, 'DATA_SOURCE_PATH', self._data_dir
        ):
            client = self._client()
            response = client.get('/dsh_lab/watcher_monitor/status?log_lines=2')
            invalid = client.get('/dsh_lab/watcher_monitor/status?log_lines=abc')
            negative = client.get('/dsh_lab/watcher_monitor/status?log_lines=-1')
            health = client.get('/dsh_lab/watcher_monitor/health')

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body['success'])
        data = body['data']
        self.assertEqual(data['last_event_id'], 108)
        self.assertEqual(data['log_tail']['returned_lines'], 2)
        self.assertEqual(data['log_tail']['lines'], ['two', 'three'])
        self.assertEqual(invalid.status_code, 400)
        self.assertFalse(invalid.get_json()['success'])
        self.assertEqual(negative.status_code, 400)
        self.assertEqual(health.status_code, 200)
        self.assertTrue(health.get_json()['watcher_monitor'])
        self.assertEqual(self._snapshot(), before)


if __name__ == '__main__':
    unittest.main()
