# encoding = utf-8

import copy
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from features.deepseek_harness.modules.harness_board.script import (
    scriptHarnessBoardWatcher as watcher,
)

# These tests mock DSH runs and should not write audit records to the user's
# real global audit database.
watcher.AUDIT_ENABLED = False


def _event(
    event_id: int,
    item_id: int,
    event_type: str = 'item_moved',
    detail: dict | None = None,
    actor: str = 'human',
    created_at: str = '2026-12-20T02:33:54Z',
) -> dict:
    if detail is None:
        detail = {
            'from_status': 'review',
            'to_status': 'doing',
            'waiting_on': 'none',
        }
    return {
        'event_id': event_id,
        'item_id': item_id,
        'event_type': event_type,
        'actor': actor,
        'detail': detail,
        'created_at': created_at,
    }


def _item(item_id: int, status: str = 'doing', waiting_on: str = 'none') -> dict:
    return {
        'item_id': item_id,
        'title': f'卡片 {item_id}',
        'body': '测试正文',
        'kind': 'request',
        'author': 'human',
        'status': status,
        'waiting_on': waiting_on,
        'priority': 'high',
        'tags': '',
        'sort_order': 1,
        'created_at': '2026-12-20T02:25:04Z',
        'updated_at': '2026-12-20T02:33:54Z',
        'completed_at': None,
        'comment_count': 0,
        'comments': [],
    }


class _FakeBoardApi:
    def __init__(self, items: list[dict], events: list[dict] | None = None):
        self.items = {int(item['item_id']): copy.deepcopy(item) for item in items}
        self._events = copy.deepcopy(events or [])
        self.respond_calls: list[dict] = []
        self.events_calls: list[tuple[int, int]] = []

    def item(self, item_id: int) -> dict:
        if item_id not in self.items:
            raise watcher.BoardApiError(f'看板条目不存在：{item_id}', 404)
        return copy.deepcopy(self.items[item_id])

    def respond(self, item_id: int, message: str, status: str) -> dict:
        if item_id not in self.items:
            raise watcher.BoardApiError(f'看板条目不存在：{item_id}', 404)
        self.respond_calls.append({
            'item_id': item_id,
            'message': message,
            'status': status,
        })
        item = self.items[item_id]
        comment = {
            'comment_id': 9000 + len(self.respond_calls),
            'item_id': item_id,
            'author': 'deepseek_harness',
            'body': message,
            'created_at': watcher.now_iso(),
        }
        item.setdefault('comments', []).append(comment)
        item['comment_count'] = len(item['comments'])
        item['status'] = status
        item['waiting_on'] = watcher.board_const.DEFAULT_WAITING_BY_STATUS[status]
        item['completed_at'] = watcher.now_iso() if status == 'done' else None
        return {'item': copy.deepcopy(item), 'comment': copy.deepcopy(comment)}

    def events(self, after: int, limit: int) -> dict:
        self.events_calls.append((after, limit))
        events = [
            event for event in self._events
            if int(event['event_id']) > after
        ]
        if limit == 0:
            events = []
        elif limit > 0:
            events = events[:limit]
        latest = max(
            (int(event['event_id']) for event in self._events),
            default=after,
        )
        cursor = int(events[-1]['event_id']) if events else after
        return {
            'events': copy.deepcopy(events),
            'cursor': cursor,
            'latest_event_id': latest,
            'has_more': latest > cursor,
        }


def _inflight_for(events: list[dict], item_id: int, action: str = 'execute') -> dict:
    record = watcher.build_inflight_record(
        run_id='old-run-id',
        item_id=item_id,
        action=action,
        events=events,
        started_at='2026-12-20T02:40:00Z',
    )
    record['pid'] = 424242
    return record


class TestWatcherEventRecovery(unittest.TestCase):
    def _state(self, tmp: str, data: dict | None = None):
        path = Path(tmp) / 'watcher_state.json'
        if data is not None:
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        state = watcher.WatcherState(path)
        state.load()
        return state

    def test_old_state_file_gets_backward_compatible_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'last_event_id': 77,
                'last_idea_date': '2026-12-19',
                'idea_status': 'done',
            })
            self.assertEqual(state.data['last_event_id'], 77)
            self.assertEqual(state.data['last_idea_date'], '2026-12-19')
            self.assertIsNone(state.inflight_event())
            self.assertEqual(state.processed_events(), [])
            self.assertEqual(state.data['inflight_event'], None)
            self.assertEqual(state.data['processed_events'], [])

            state.set_inflight_event({'event_id': 78, 'item_id': 11})
            state.record_processed_events([{'event_id': 77, 'outcome': 'completed'}])
            state.save()

            reloaded = self._state(tmp)
            self.assertEqual(reloaded.inflight_event()['event_id'], 78)
            self.assertEqual(reloaded.processed_event_ids(), {77})
            self.assertEqual(reloaded.data['last_idea_date'], '2026-12-19')

    def test_execute_writes_inflight_before_dsh_and_records_completion(self):
        event = _event(98, 11)
        api = _FakeBoardApi([_item(11)], [event])
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {'last_event_id': 0})
            inflight_seen = {}

            def fake_run_dsh(cli, prompt, permission_mode, api_key, timeout):
                on_disk = json.loads(state.path.read_text(encoding='utf-8'))
                inflight_seen.update(on_disk['inflight_event'])
                self.assertEqual(permission_mode, 'workspace-write')
                return '执行完成'

            with mock.patch.object(watcher, 'run_dsh', side_effect=fake_run_dsh) as run_mock:
                has_more = watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

            self.assertFalse(has_more)
            self.assertEqual(run_mock.call_count, 1)
            self.assertEqual(inflight_seen['event_id'], 98)
            self.assertEqual(inflight_seen['event_ids'], [98])
            self.assertEqual(inflight_seen['item_id'], 11)
            self.assertEqual(inflight_seen['action'], 'execute')
            self.assertEqual(inflight_seen['run_id'], state.run_id)
            self.assertEqual(inflight_seen['pid'], watcher.os.getpid())
            self.assertTrue(inflight_seen['started_at'])
            self.assertEqual(
                inflight_seen['fingerprint'],
                watcher.events_fingerprint([event]),
            )

            self.assertIsNone(state.inflight_event())
            self.assertEqual(len(state.processed_events()), 1)
            self.assertEqual(state.processed_events()[0]['event_id'], 98)
            self.assertEqual(state.processed_events()[0]['action'], 'execute')
            self.assertEqual(state.processed_events()[0]['outcome'], 'completed')
            self.assertEqual(state.data['last_event_id'], 98)

            on_disk = json.loads(state.path.read_text(encoding='utf-8'))
            self.assertIsNone(on_disk['inflight_event'])
            self.assertEqual(on_disk['processed_events'][0]['event_id'], 98)

            self.assertEqual(len(api.respond_calls), 1)
            call = api.respond_calls[0]
            self.assertEqual(call['item_id'], 11)
            self.assertEqual(call['status'], 'review')
            self.assertIn('执行完成', call['message'])
            self.assertIn('event_ids=98', call['message'])
            self.assertIn('outcome=completed', call['message'])
            self.assertEqual(api.items[11]['status'], 'review')
            self.assertEqual(api.items[11]['waiting_on'], 'human')

    def test_interrupted_execute_recovery_requires_new_human_approval(self):
        event = _event(98, 11)
        api = _FakeBoardApi([_item(11)], [event])
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'last_event_id': 0,
                'inflight_event': _inflight_for([event], 11, 'execute'),
            })
            self.assertNotEqual(
                state.inflight_event()['run_id'],
                state.run_id,
            )

            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                with self.assertLogs(watcher.LOGGER, level='WARNING') as logs:
                    watcher.process_once(
                        api, state, Path('dsh.cmd'), 'test-key',
                        100, 300, 1800, False,
                    )

            run_mock.assert_not_called()
            log_text = '\n'.join(logs.output)
            self.assertIn('未清理的 inflight', log_text)
            self.assertIn('stale(旧进程)', log_text)
            self.assertIn('event_ids=[98]', log_text)

            self.assertEqual(len(api.respond_calls), 1)
            call = api.respond_calls[0]
            self.assertEqual(call['status'], 'review')
            self.assertIn('没有自动重跑', call['message'])
            self.assertIn('触发事件：98', call['message'])
            self.assertIn('doing', call['message'])
            self.assertIn('event_ids=98', call['message'])
            self.assertIn('outcome=interrupted', call['message'])
            self.assertEqual(api.items[11]['status'], 'review')
            self.assertEqual(api.items[11]['waiting_on'], 'human')

            self.assertIsNone(state.inflight_event())
            self.assertEqual(len(state.processed_events()), 1)
            self.assertEqual(state.processed_events()[0]['event_id'], 98)
            self.assertEqual(state.processed_events()[0]['outcome'], 'interrupted')
            self.assertEqual(state.data['last_event_id'], 98)

            # The old approval event is not replayed. A new human move to doing
            # creates a new event id and is allowed to execute.
            api._events.append(_event(99, 11, created_at='2026-12-20T03:00:00Z'))
            api.items[11]['status'] = 'review'
            api.items[11]['waiting_on'] = 'human'
            with mock.patch.object(
                watcher, 'run_dsh', return_value='重新执行完成'
            ) as rerun_mock:
                watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )
            self.assertEqual(rerun_mock.call_count, 1)
            self.assertEqual(len(api.respond_calls), 2)
            self.assertIn('重新执行完成', api.respond_calls[1]['message'])
            self.assertIn('event_ids=99', api.respond_calls[1]['message'])
            self.assertEqual(state.processed_event_ids(), {98, 99})

    def test_current_process_leftover_and_aged_inflight_are_logged(self):
        event = _event(98, 11)
        api = _FakeBoardApi([_item(11)])
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {'last_event_id': 0})
            inflight = watcher.build_inflight_record(
                run_id=state.run_id,
                item_id=11,
                action='execute',
                events=[event],
                started_at='2020-01-01T00:00:00Z',
            )
            state.set_inflight_event(inflight)
            with self.assertLogs(watcher.LOGGER, level='WARNING') as logs:
                handled = watcher.recover_inflight(
                    api,
                    state,
                    now=datetime(2026, 12, 20, 3, 0, tzinfo=timezone.utc),
                )

        self.assertTrue(handled)
        log_text = '\n'.join(logs.output)
        self.assertIn('current_process_leftover(当前进程残留)', log_text)
        self.assertIn('（已过期）', log_text)
        self.assertEqual(len(api.respond_calls), 1)
        self.assertIn('当前进程残留标记', api.respond_calls[0]['message'])
        self.assertIsNone(state.inflight_event())

    def test_recovery_with_existing_completed_marker_skips_duplicate_write(self):
        event = _event(98, 11)
        item = _item(11)
        fingerprint = watcher.events_fingerprint([event])
        marker = watcher.build_watcher_marker([98], fingerprint, 'completed')
        item['comments'] = [{
            'comment_id': 1,
            'item_id': 11,
            'author': 'deepseek_harness',
            'body': f'已经完成\n\n---\n{marker}',
            'created_at': '2026-12-20T02:45:00Z',
        }]
        item['comment_count'] = 1
        api = _FakeBoardApi([item])
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'last_event_id': 0,
                'inflight_event': _inflight_for([event], 11, 'execute'),
            })
            handled = watcher.recover_inflight(api, state)

        self.assertTrue(handled)
        self.assertEqual(api.respond_calls, [])
        self.assertIsNone(state.inflight_event())
        self.assertEqual(state.processed_events()[0]['event_id'], 98)
        self.assertEqual(state.processed_events()[0]['outcome'], 'completed')

    def test_interrupted_reply_without_marker_clears_inflight_and_retries(self):
        event = _event(
            98,
            11,
            event_type='comment_added',
            detail={'comment_id': 5, 'notify_agent': True, 'status': 'inbox'},
            created_at='2026-12-20T02:33:54Z',
        )
        api = _FakeBoardApi(
            [_item(11, status='inbox', waiting_on='agent')],
            [event],
        )
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'last_event_id': 0,
                'inflight_event': _inflight_for([event], 11, 'reply'),
            })
            with mock.patch.object(
                watcher, 'run_dsh', return_value='回复内容'
            ) as run_mock:
                watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

            self.assertEqual(run_mock.call_count, 1)
            self.assertEqual(run_mock.call_args.kwargs['permission_mode'], 'read-only')
            self.assertEqual(len(api.respond_calls), 1)
            self.assertIn('回复内容', api.respond_calls[0]['message'])
            self.assertEqual(state.processed_events()[0]['outcome'], 'completed')
            self.assertIsNone(state.inflight_event())
            self.assertEqual(state.data['last_event_id'], 98)

    def test_interrupted_reply_with_marker_is_not_posted_twice(self):
        event = _event(
            98,
            11,
            event_type='comment_added',
            detail={'comment_id': 5, 'notify_agent': True, 'status': 'inbox'},
        )
        item = _item(11, status='review', waiting_on='human')
        fingerprint = watcher.events_fingerprint([event])
        marker = watcher.build_watcher_marker([98], fingerprint, 'completed')
        item['comments'] = [{
            'comment_id': 1,
            'item_id': 11,
            'author': 'deepseek_harness',
            'body': f'旧回复\n\n---\n{marker}',
            'created_at': '2026-12-20T02:45:00Z',
        }]
        item['comment_count'] = 1
        api = _FakeBoardApi([item], [event])
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'last_event_id': 0,
                'inflight_event': _inflight_for([event], 11, 'reply'),
            })
            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

            run_mock.assert_not_called()
            self.assertEqual(api.respond_calls, [])
            self.assertIsNone(state.inflight_event())
            self.assertEqual(state.processed_event_ids(), {98})
            self.assertEqual(state.processed_events()[0]['outcome'], 'completed')
            self.assertEqual(state.data['last_event_id'], 98)

    def test_board_marker_dedupes_reply_even_without_processed_state(self):
        event = _event(
            99,
            12,
            event_type='comment_added',
            detail={'comment_id': 6, 'notify_agent': True, 'status': 'inbox'},
        )
        item = _item(12, status='review', waiting_on='human')
        fingerprint = watcher.events_fingerprint([event])
        marker = watcher.build_watcher_marker([99], fingerprint, 'completed')
        item['comments'] = [{
            'comment_id': 1,
            'item_id': 12,
            'author': 'deepseek_harness',
            'body': f'已经回复过\n\n---\n{marker}',
            'created_at': '2026-12-20T02:45:00Z',
        }]
        api = _FakeBoardApi([item], [event])
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {'last_event_id': 0})
            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

        run_mock.assert_not_called()
        self.assertEqual(api.respond_calls, [])
        self.assertEqual(state.processed_event_ids(), {99})
        self.assertEqual(state.processed_events()[0]['outcome'], 'completed')
        self.assertEqual(state.data['last_event_id'], 99)

    def test_batch_replay_skips_completed_item_and_processes_other(self):
        first = _event(
            98,
            11,
            event_type='comment_added',
            detail={'comment_id': 5, 'notify_agent': True, 'status': 'inbox'},
        )
        second = _event(
            99,
            12,
            event_type='comment_added',
            detail={'comment_id': 6, 'notify_agent': True, 'status': 'inbox'},
        )
        api = _FakeBoardApi(
            [
                _item(11, status='review', waiting_on='human'),
                _item(12, status='inbox', waiting_on='agent'),
            ],
            [first, second],
        )
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {
                'last_event_id': 0,
                'processed_events': [{
                    'event_id': 98,
                    'item_id': 11,
                    'action': 'reply',
                    'outcome': 'completed',
                    'fingerprint': watcher.event_fingerprint(first),
                }],
            })
            with mock.patch.object(
                watcher, 'run_dsh', return_value='第二条回复'
            ) as run_mock:
                watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

            self.assertEqual(run_mock.call_count, 1)
            prompt = run_mock.call_args.args[1]
            self.assertIn('卡片 12', prompt)
            self.assertNotIn('卡片 11', prompt)
            self.assertEqual(len(api.respond_calls), 1)
            self.assertEqual(api.respond_calls[0]['item_id'], 12)
            self.assertEqual(state.data['last_event_id'], 99)
            self.assertEqual(state.processed_event_ids(), {98, 99})

    def test_dsh_failure_records_failed_event_and_clears_inflight(self):
        event = _event(98, 11)
        api = _FakeBoardApi([_item(11)], [event])
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp, {'last_event_id': 0})
            with mock.patch.object(
                watcher,
                'run_dsh',
                side_effect=watcher.DshError('boom'),
            ):
                watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, False,
                )

            self.assertIsNone(state.inflight_event())
            self.assertEqual(state.processed_events()[0]['outcome'], 'failed')
            self.assertEqual(len(api.respond_calls), 1)
            self.assertIn('自动执行失败', api.respond_calls[0]['message'])
            self.assertIn('outcome=failed', api.respond_calls[0]['message'])

    def test_dry_run_inflight_recovery_does_not_write_board_or_state(self):
        event = _event(98, 11)
        api = _FakeBoardApi([_item(11)], [event])
        initial = {
            'last_event_id': 0,
            'inflight_event': _inflight_for([event], 11, 'execute'),
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'watcher_state.json'
            path.write_text(json.dumps(initial, ensure_ascii=False), encoding='utf-8')
            before = path.read_text(encoding='utf-8')
            state = watcher.WatcherState(path, dry_run=True)
            state.load()
            with mock.patch.object(watcher, 'run_dsh') as run_mock:
                watcher.process_once(
                    api, state, Path('dsh.cmd'), 'test-key',
                    100, 300, 1800, True,
                )

            run_mock.assert_not_called()
            self.assertEqual(api.respond_calls, [])
            self.assertEqual(path.read_text(encoding='utf-8'), before)

    def test_marker_truncation_keeps_marker_and_limit(self):
        message = watcher.compose_watcher_message(
            'x' * (watcher.MAX_BOARD_MESSAGE + 500),
            [98, 99],
            'ab12cd34ef56',
            'completed',
        )
        self.assertLessEqual(len(message), watcher.MAX_BOARD_MESSAGE)
        self.assertIn('[内容已截断]', message)
        self.assertTrue(
            message.endswith(
                '[harness-watcher event_ids=98,99 '
                'fingerprint=ab12cd34ef56 outcome=completed]'
            )
        )
        self.assertIsNotNone(watcher._parse_watcher_marker(message))


if __name__ == '__main__':
    unittest.main()
