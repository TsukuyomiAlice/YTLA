# encoding = utf-8

import json
import os
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_fund_refresh_test_logs_')

from core.classic.frame.database.process import processDatabaseSqlite
from features.investment.modules.fund_info.api import requestLsjz, requestLsjzModify
from features.investment.modules.fund_info.dao import daoFundHistory, daoFundRefreshTask
from features.investment.modules.fund_info.process import processModuleFundInfo
from features.investment.modules.fund_info.script import scriptFundHistory, scriptFundRefreshTask
from features.investment.modules.fund_info.routes import routeModuleFundInfo
from flask import Flask


class FakeResponse:
    def __init__(self, payload):
        if isinstance(payload, bytes):
            self.content = payload
        else:
            self.content = json.dumps(payload, ensure_ascii=False).encode('utf-8')

    def raise_for_status(self):
        return None


def jsonp(payload):
    return FakeResponse(
        ('jQuery123(' + json.dumps(payload, ensure_ascii=False) + ')').encode('utf-8')
    )


def lsjz_payload(items, total_count):
    return {
        'TotalCount': total_count,
        'Data': {'LSJZList': items},
    }


def make_item(date, price='1.5000', origin='1.4000', fluct='1.0', sc='0', note=''):
    return {
        'FSRQ': date,
        'DWJZ': price,
        'LJJZ': origin,
        'JZZZL': fluct,
        'FHFCZ': sc,
        'FHSP': note,
    }


MODULES = [
    {
        'module_id': 10, 'belong_plan_id': 1, 'name': 'Source A',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 11, 'belong_plan_id': 1, 'name': 'Inactive',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '0', 'delete_flag': '0',
    },
    {
        'module_id': 12, 'belong_plan_id': 1, 'name': 'Wrong Subtype',
        'module_type': 'investment', 'module_sub_type': 'fund_info',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 13, 'belong_plan_id': 2, 'name': 'Other Plan',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 14, 'belong_plan_id': 1, 'name': 'Source B',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 15, 'belong_plan_id': 1, 'name': 'Missing DB',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 16, 'belong_plan_id': 1, 'name': 'Empty DB',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
]


class FundRefreshTestBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._data_dir = self._tmp.name
        self._fund_dir = os.path.join(self._data_dir, 'investment', 'fund_info')
        os.makedirs(self._fund_dir)
        self._fund_db = os.path.join(self._fund_dir, 'fund.db')
        self._create_fund_tables()

        self._patch_dir = mock.patch.object(processDatabaseSqlite, 'db_folder_path', self._data_dir)
        self._patch_files = mock.patch.object(
            processDatabaseSqlite,
            'get_db_files',
            return_value={
                'fund': {
                    'feature_type': 'investment',
                    'feature_subtype': 'fund_info',
                    'filename': 'fund.db',
                }
            },
        )
        self._patch_modules = mock.patch.object(
            processModuleFundInfo.scriptFundRefreshTask.daoModules,
            'get_modules',
            return_value=MODULES,
        )
        self._patch_dir.start()
        self._patch_files.start()
        self._patch_modules.start()
        self.addCleanup(self._patch_dir.stop)
        self.addCleanup(self._patch_files.stop)
        self.addCleanup(self._patch_modules.stop)
        self.addCleanup(self._tmp.cleanup)
        # 确保测试之间没有遗留的活跃任务标记
        with scriptFundRefreshTask._task_lock:
            scriptFundRefreshTask._active_task_id = None
        self.addCleanup(self._reset_active_task)

    def _reset_active_task(self):
        with scriptFundRefreshTask._task_lock:
            scriptFundRefreshTask._active_task_id = None

    def _create_fund_tables(self):
        conn = sqlite3.connect(self._fund_db)
        try:
            with conn:
                conn.execute(
                    'CREATE TABLE FUND_INFO('
                    ' CODE varchar(6), NAME varchar(255), FUND_TYPE varchar(12),'
                    ' RATIO double, SHARE_ACCURACY int, FEE_FREE_LIMIT int,'
                    ' primary key (CODE))'
                )
                conn.execute(
                    'CREATE TABLE FUND_HISTORY('
                    ' CODE varchar(6) not null, TRANSACTION_DATE date not null,'
                    ' CURRENT_PRICE double, ORIGIN_PRICE double, FLUCTUATION double,'
                    ' SHARE_CHANGE_RATIO double, SHARE_CHANGE_NOTE varchar(99),'
                    ' constraint CODE_DATE primary key (CODE, TRANSACTION_DATE))'
                )
                conn.execute(
                    'CREATE TABLE CURRENCY_FUND_LIST(CODE varchar, NAME varchar, primary key (CODE))'
                )
        finally:
            conn.close()

    def _seed_fund_info(self, code='000001', name='Test Fund'):
        conn = sqlite3.connect(self._fund_db)
        try:
            with conn:
                conn.execute(
                    'INSERT OR REPLACE INTO FUND_INFO(CODE, NAME, FUND_TYPE, RATIO, SHARE_ACCURACY, FEE_FREE_LIMIT)'
                    " VALUES (?, ?, '混合型', 1, 2, 0)",
                    (code, name),
                )
        finally:
            conn.close()

    def _seed_history(self, code, rows):
        conn = sqlite3.connect(self._fund_db)
        try:
            with conn:
                for date, price, origin, fluct in rows:
                    conn.execute(
                        'INSERT OR REPLACE INTO FUND_HISTORY(CODE, TRANSACTION_DATE, CURRENT_PRICE,'
                        ' ORIGIN_PRICE, FLUCTUATION, SHARE_CHANGE_RATIO, SHARE_CHANGE_NOTE)'
                        " VALUES (?, ?, ?, ?, ?, 0, '')",
                        (code, date, price, origin, fluct),
                    )
        finally:
            conn.close()

    def _history(self, code):
        conn = sqlite3.connect(self._fund_db)
        try:
            rows = conn.execute(
                'SELECT TRANSACTION_DATE, CURRENT_PRICE, ORIGIN_PRICE FROM FUND_HISTORY '
                'WHERE CODE = ? ORDER BY TRANSACTION_DATE ASC',
                (code,),
            ).fetchall()
            return rows
        finally:
            conn.close()

    def _transaction_db_path(self, module_id):
        return os.path.join(self._data_dir, 'plan_1', f'module_{module_id}', 'transaction.db')

    def _create_transaction_db(self, module_id, codes):
        if module_id == 16:
            # 空库：存在数据库和交易表，但没有基金记录
            codes = []
        path = self._transaction_db_path(module_id)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        conn = sqlite3.connect(path)
        try:
            with conn:
                conn.execute(
                    'CREATE TABLE TRANSACTION_HISTORY('
                    ' TRANSACTION_ID integer, CODE varchar(6) not null,'
                    ' TRANSACTION_DATE date not null, TRANSACTION_TYPE varchar(2) not null,'
                    ' TOTAL_PRICE double, SHARE double, UNIT_PRICE double, TRANSACTION_FEE double,'
                    ' FUND_NAME varchar, primary key (TRANSACTION_ID))'
                )
                for idx, code in enumerate(codes, start=1):
                    conn.execute(
                        'INSERT INTO TRANSACTION_HISTORY(TRANSACTION_ID, CODE, TRANSACTION_DATE,'
                        " TRANSACTION_TYPE) VALUES (?, ?, '2026-12-20', '01')",
                        (idx, code),
                    )
        finally:
            conn.close()


class TestRequestAndHistory(FundRefreshTestBase):
    def test_request_passes_timeout_and_raises_for_status(self):
        fake = mock.Mock()
        fake.raise_for_status = mock.Mock()
        with mock.patch.object(requestLsjz.requests, 'get', return_value=fake) as get:
            res = requestLsjz.request('000001', 1, 20, '', '')
        self.assertIs(res, fake)
        _, kwargs = get.call_args
        self.assertEqual(kwargs.get('timeout'), requestLsjz.REQUEST_TIMEOUT)
        fake.raise_for_status.assert_called_once()

    def test_request_modify_raises_on_bad_payload(self):
        bad_res = FakeResponse(b'not-jsonp')
        with self.assertRaises(ValueError):
            requestLsjzModify.parse_page(bad_res)
        missing_data = jsonp({'TotalCount': 1})
        with self.assertRaises(ValueError):
            requestLsjzModify.parse_page(missing_data)
        missing_list = jsonp({'TotalCount': 1, 'Data': {}})
        with self.assertRaises(ValueError):
            requestLsjzModify.parse_page(missing_list)

    def test_fund_history_insert_duplicate_is_upsert(self):
        daoFundHistory.fund_history_insert('000001', '2026-12-20', 1.0, 1.0, 0, 0, '')
        daoFundHistory.fund_history_insert('000001', '2026-12-20', 2.0, 2.0, 0, 0, 'note')
        rows = self._history('000001')
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0][1], 2.0)

    def test_incremental_long_gap_uses_date_range_not_full_history(self):
        code = '000001'
        self._seed_history(code, [('2026-01-01', 1.0, 1.0, 0)])
        responses = [jsonp(lsjz_payload([make_item('2026-02-10', '1.5000')], 1))]
        calls = []

        def fake_request(code_arg, page, size, start_date, end_date):
            calls.append((code_arg, page, size, start_date, end_date))
            return responses.pop(0)

        with mock.patch.object(scriptFundHistory, '_today_string', return_value='2026-02-20'), \
                mock.patch.object(scriptFundHistory.requestLsjz, 'request', side_effect=fake_request), \
                mock.patch.object(scriptFundHistory.time, 'sleep') as sleep:
            result = scriptFundHistory.get_history(code)

        self.assertEqual(result, 1)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0], (code, 1, 20, '2026-01-02', '2026-02-20'))
        sleep.assert_not_called()
        rows = self._history(code)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[1][1], 1.5)

    def test_incremental_range_pagination_three_pages_sleeps_between_pages(self):
        code = '000002'
        self._seed_history(code, [('2026-01-01', 1.0, 1.0, 0)])
        page1_items = [make_item('2026-01-02', '1.1')] * 20
        page2_items = [make_item('2026-01-03', '1.2')] * 20
        page3_items = [make_item('2026-01-04', '1.3')] * 5
        responses = [
            jsonp(lsjz_payload(page1_items, 45)),
            jsonp(lsjz_payload(page2_items, 45)),
            jsonp(lsjz_payload(page3_items, 45)),
        ]
        calls = []

        def fake_request(code_arg, page, size, start_date, end_date):
            calls.append((page, size, start_date, end_date))
            return responses.pop(0)

        with mock.patch.object(scriptFundHistory, '_today_string', return_value='2026-02-01'), \
                mock.patch.object(scriptFundHistory.requestLsjz, 'request', side_effect=fake_request), \
                mock.patch.object(scriptFundHistory.time, 'sleep') as sleep:
            result = scriptFundHistory.get_history(code)

        self.assertEqual(result, 45)
        self.assertEqual([c[0] for c in calls], [1, 2, 3])
        self.assertEqual([c[2] for c in calls], ['2026-01-02'] * 3)
        self.assertEqual([c[3] for c in calls], ['2026-02-01'] * 3)
        self.assertEqual(sleep.call_count, 2)
        # 重复日期幂等：20+20+5 条记录覆盖到 3 个不同日期（重复值），总行数 1(旧) + 3 = 4
        self.assertEqual(len(self._history(code)), 4)

    def test_incremental_up_to_date_returns_zero_without_request(self):
        code = '000003'
        self._seed_history(code, [('2026-02-01', 1.0, 1.0, 0)])
        with mock.patch.object(scriptFundHistory, '_today_string', return_value='2026-02-01'), \
                mock.patch.object(scriptFundHistory.requestLsjz, 'request') as request:
            result = scriptFundHistory.get_history(code)
        self.assertEqual(result, 0)
        request.assert_not_called()

    def test_incremental_no_new_rows_returns_zero(self):
        code = '000004'
        self._seed_history(code, [('2026-01-01', 1.0, 1.0, 0)])
        with mock.patch.object(scriptFundHistory, '_today_string', return_value='2026-02-01'), \
                mock.patch.object(
                    scriptFundHistory.requestLsjz, 'request',
                    return_value=jsonp(lsjz_payload([], 0)),
                ) as request:
            result = scriptFundHistory.get_history(code)
        self.assertEqual(result, 0)
        request.assert_called_once()
        self.assertEqual(len(self._history(code)), 1)

    def test_full_refresh_success_replaces_old_history(self):
        code = '000005'
        self._seed_history(code, [('2025-01-01', 0.9, 0.9, 0), ('2025-01-02', 0.95, 0.95, 0)])
        page1_items = [
            make_item(f'2026-12-{day:02d}', str(1.5 + day / 100)) for day in range(1, 21)
        ]
        responses = [
            jsonp(lsjz_payload(page1_items, 21)),
            jsonp(lsjz_payload([make_item('2026-12-25', '1.7')], 21)),
        ]
        with mock.patch.object(scriptFundHistory.requestLsjz, 'request', side_effect=responses), \
                mock.patch.object(scriptFundHistory.time, 'sleep') as sleep:
            result = scriptFundHistory.refresh_full_history(code)
        self.assertEqual(result, 21)
        sleep.assert_called_once_with(2)
        rows = self._history(code)
        self.assertEqual(len(rows), 21)
        self.assertEqual(rows[0][0], '2026-12-01')
        self.assertNotIn('2025-01-01', [r[0] for r in rows])
        self.assertEqual(rows[-1][0], '2026-12-25')
        self.assertAlmostEqual(rows[-1][1], 1.7)

    def test_full_refresh_failure_preserves_old_history(self):
        code = '000006'
        self._seed_history(code, [('2025-01-01', 0.9, 0.9, 0)])
        first = jsonp(lsjz_payload([make_item('2026-12-23', '1.5')], 21))

        def fake_request(code_arg, page, size, start_date, end_date):
            if page == 1:
                return first
            raise RuntimeError('page 2 failed')

        with mock.patch.object(scriptFundHistory.requestLsjz, 'request', side_effect=fake_request), \
                mock.patch.object(scriptFundHistory.time, 'sleep'):
            with self.assertRaises(RuntimeError):
                scriptFundHistory.refresh_full_history(code)
        rows = self._history(code)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], '2025-01-01')

    def test_full_refresh_empty_response_preserves_old_history(self):
        code = '000007'
        self._seed_history(code, [('2025-01-01', 0.9, 0.9, 0)])
        with mock.patch.object(
                scriptFundHistory.requestLsjz, 'request',
                return_value=jsonp(lsjz_payload([], 0))):
            result = scriptFundHistory.refresh_full_history(code)
        self.assertEqual(result, 0)
        self.assertEqual(len(self._history(code)), 1)

    def test_refresh_fund_incremental_returns_summary(self):
        code = '000001'
        self._seed_fund_info(code)
        self._seed_history(code, [('2026-12-24', 1.55, 1.5, 0.5)])
        with mock.patch.object(
                processModuleFundInfo.scriptFundHistory, 'get_history', return_value=2
        ) as get_history:
            res = processModuleFundInfo.refresh_fund(code, 'incremental')
        self.assertTrue(res.success, res.msg)
        get_history.assert_called_once_with(code)
        self.assertEqual(res.data['mode'], 'incremental')
        self.assertEqual(res.data['updated_count'], 2)
        self.assertEqual(res.data['latest_date'], '2026-12-24')
        self.assertAlmostEqual(res.data['latest_price'], 1.55)

    def test_refresh_fund_incremental_fetches_missing_fund_info(self):
        code = '123456'

        def fake_get_name(code_arg):
            processModuleFundInfo.daoFundInfo.fund_info_insert(code_arg, 'New Fund')
            return 'New Fund'

        with mock.patch.object(
                processModuleFundInfo.scriptFundInfo, 'get_name', side_effect=fake_get_name
        ) as get_name, mock.patch.object(
                processModuleFundInfo.scriptFundHistory, 'get_history', return_value=1
        ) as get_history:
            res = processModuleFundInfo.refresh_fund(code, 'incremental')
        self.assertTrue(res.success, res.msg)
        get_name.assert_called_once_with(code)
        get_history.assert_called_once_with(code)
        self.assertEqual(res.data['updated_count'], 1)

    def test_refresh_fund_invalid_inputs_and_errors(self):
        self.assertFalse(processModuleFundInfo.refresh_fund('', 'incremental').success)
        bad_mode = processModuleFundInfo.refresh_fund('000001', 'other')
        self.assertFalse(bad_mode.success)
        self.assertEqual(bad_mode.code, 400)
        with mock.patch.object(
                processModuleFundInfo.scriptFundHistory, 'refresh_full_history',
                side_effect=RuntimeError('page 2 failed')):
            res = processModuleFundInfo.refresh_fund('000001', 'full')
        self.assertFalse(res.success)
        self.assertEqual(res.code, 502)
        self.assertIn('page 2 failed', res.msg)

    def test_refresh_route(self):
        app = Flask(__name__)
        app.register_blueprint(routeModuleFundInfo.investment_fund_info_bp)
        client = app.test_client()
        missing = client.post('/fund_info/refresh', json={})
        self.assertEqual(missing.status_code, 400)
        self._seed_fund_info('000001')
        self._seed_history('000001', [('2026-12-24', 1.55, 1.5, 0.5)])
        with mock.patch.object(
                processModuleFundInfo.scriptFundHistory, 'get_history', return_value=3):
            response = client.post('/fund_info/refresh', json={'code': '000001', 'mode': 'incremental'})
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body['success'])
        self.assertEqual(body['data']['updated_count'], 3)
        self.assertEqual(body['data']['latest_date'], '2026-12-24')


class TestBatchRefresh(FundRefreshTestBase):
    def _wait_finished(self, plan_id, timeout=5.0):
        start = time.time()
        last = None
        while time.time() - start < timeout:
            res = processModuleFundInfo.get_batch_refresh_status(plan_id)
            self.assertTrue(res.success, res.msg)
            last = res.data
            if last and last['status'] != 'running':
                return last
            time.sleep(0.02)
        self.fail(f'batch task did not finish: {last}')

    def test_collect_codes_from_all_active_modules_dedup_and_skip_others(self):
        self._create_transaction_db(10, ['000001', '000002'])
        self._create_transaction_db(11, ['999999'])
        self._create_transaction_db(14, ['000002', '000003'])
        self._create_transaction_db(16, [])
        codes, skipped = scriptFundRefreshTask.collect_plan_fund_codes(1)
        self.assertEqual(codes, ['000001', '000002', '000003'])
        skipped_modules = {item['module_id']: item['reason'] for item in skipped}
        self.assertIn(15, skipped_modules)
        self.assertIn(16, skipped_modules)
        self.assertNotIn(11, skipped_modules)
        self.assertNotIn(13, skipped_modules)

    def test_start_batch_task_progress_failures_and_ack(self):
        self._create_transaction_db(10, ['000001', '000002'])
        self._create_transaction_db(14, ['000002', '000003'])

        def fake_get_history(code):
            if code == '000002':
                raise RuntimeError('network down')
            return 1

        patcher = mock.patch.object(
            scriptFundRefreshTask.scriptFundHistory, 'get_history', side_effect=fake_get_history
        )
        get_history = patcher.start()
        self.addCleanup(patcher.stop)
        start_res = processModuleFundInfo.start_batch_refresh(1)
        self.assertTrue(start_res.success, start_res.msg)
        task_id = start_res.data['task_id']
        final = self._wait_finished(1)

        self.assertEqual(final['task_id'], task_id)
        self.assertEqual(final['status'], 'completed')
        self.assertEqual(final['total'], 3)
        self.assertEqual(final['processed'], 3)
        self.assertEqual(final['failed_count'], 1)
        self.assertEqual(final['failures'], [{'code': '000002', 'message': 'network down'}])
        self.assertEqual(final['current_code'], '')
        self.assertFalse(final['acknowledged'])
        self.assertEqual(
            sorted(call.args[0] for call in get_history.call_args_list),
            ['000001', '000002', '000003'],
        )

        # 已完成后仍未确认：状态接口仍能恢复结果
        status_res = processModuleFundInfo.get_batch_refresh_status(1)
        self.assertTrue(status_res.success)
        self.assertEqual(status_res.data['task_id'], task_id)

        # 启动重复任务应被拒绝
        duplicate = processModuleFundInfo.start_batch_refresh(1)
        self.assertTrue(duplicate.success)
        self.assertNotEqual(duplicate.data['task_id'], task_id)
        self._wait_finished(1)
        # 确认新任务结果后，旧任务不应再“复活”显示
        ack_new = processModuleFundInfo.ack_batch_refresh(duplicate.data['task_id'])
        self.assertTrue(ack_new.success)
        status_after_new = processModuleFundInfo.get_batch_refresh_status(1)
        self.assertTrue(status_after_new.success)
        self.assertIsNone(status_after_new.data)
        # 旧任务仍可单独确认
        ack_res = processModuleFundInfo.ack_batch_refresh(task_id)
        self.assertTrue(ack_res.success)
        self.assertTrue(ack_res.data['acknowledged'])
        status_after = processModuleFundInfo.get_batch_refresh_status(1)
        self.assertTrue(status_after.success)
        self.assertIsNone(status_after.data)

        missing_ack = processModuleFundInfo.ack_batch_refresh(999999)
        self.assertFalse(missing_ack.success)
        self.assertEqual(missing_ack.code, 404)

    def test_start_rejected_while_running_and_ack_running_rejected(self):
        self._create_transaction_db(10, ['000001'])
        started_event = threading.Event()
        release_event = threading.Event()

        def blocking_get_history(code):
            started_event.set()
            release_event.wait(timeout=5)
            return 1

        with mock.patch.object(
                scriptFundRefreshTask.scriptFundHistory, 'get_history', side_effect=blocking_get_history):
            start_res = processModuleFundInfo.start_batch_refresh(1)
            self.assertTrue(start_res.success, start_res.msg)
            task_id = start_res.data['task_id']
            self.assertTrue(started_event.wait(timeout=2))

            # 运行中重复启动被拒绝
            duplicate = processModuleFundInfo.start_batch_refresh(1)
            self.assertFalse(duplicate.success)
            self.assertEqual(duplicate.code, 409)
            self.assertIn('已有任务正在运行', duplicate.msg)

            running_status = processModuleFundInfo.get_batch_refresh_status(1)
            self.assertTrue(running_status.success)
            self.assertEqual(running_status.data['status'], 'running')
            self.assertEqual(running_status.data['current_code'], '000001')

            # 运行中不能确认隐藏
            ack_running = processModuleFundInfo.ack_batch_refresh(task_id)
            self.assertFalse(ack_running.success)
            self.assertEqual(ack_running.code, 400)

            release_event.set()
            final = self._wait_finished(1)
            self.assertEqual(final['status'], 'completed')

    def test_start_with_no_codes_returns_prompt_and_does_not_create_fund_db(self):
        with tempfile.TemporaryDirectory() as empty_dir:
            with mock.patch.object(processDatabaseSqlite, 'db_folder_path', empty_dir):
                res = processModuleFundInfo.start_batch_refresh(1)
            self.assertFalse(res.success)
            self.assertEqual(res.code, 400)
            self.assertIn('没有可更新的基金代码', res.msg)
            self.assertFalse(
                os.path.exists(os.path.join(empty_dir, 'investment', 'fund_info', 'fund.db'))
            )

    def test_stale_running_task_marked_interrupted_on_startup_and_status(self):
        self._create_transaction_db(10, ['000001'])
        stale_id = daoFundRefreshTask.create_task(1, 2, '2026-12-25 01:00:00')
        # 模拟后端重启：进程内没有活跃任务；状态查询应自动恢复为 interrupted
        status_res = processModuleFundInfo.get_batch_refresh_status(1)
        self.assertTrue(status_res.success, status_res.msg)
        self.assertEqual(status_res.data['task_id'], stale_id)
        self.assertEqual(status_res.data['status'], 'interrupted')
        self.assertIn('中断', status_res.data['message'])
        self.assertEqual(status_res.data['processed'], 0)
        # 中断后允许确认隐藏
        ack = processModuleFundInfo.ack_batch_refresh(stale_id)
        self.assertTrue(ack.success, ack.msg)
        self.assertTrue(ack.data['acknowledged'])

    def test_blueprint_registration_recovers_stale_running_task(self):
        stale_id = daoFundRefreshTask.create_task(1, 2, '2026-12-25 01:00:00')
        app = Flask(__name__)
        app.register_blueprint(routeModuleFundInfo.investment_fund_info_bp)
        row = daoFundRefreshTask.get_task(stale_id)
        self.assertEqual(row['STATUS'], 'interrupted')

    def test_batch_routes(self):
        self._create_transaction_db(10, ['000001'])
        app = Flask(__name__)
        app.register_blueprint(routeModuleFundInfo.investment_fund_info_bp)
        client = app.test_client()
        missing_start = client.post('/fund_info/batch_refresh/start', json={})
        self.assertEqual(missing_start.status_code, 400)
        missing_status = client.post('/fund_info/batch_refresh/status', json={})
        self.assertEqual(missing_status.status_code, 400)
        missing_ack = client.post('/fund_info/batch_refresh/ack', json={})
        self.assertEqual(missing_ack.status_code, 400)

        with mock.patch.object(
                scriptFundRefreshTask.scriptFundHistory, 'get_history', return_value=1):
            start = client.post('/fund_info/batch_refresh/start', json={'plan_id': 1})
            self.assertEqual(start.status_code, 200)
            task_id = start.get_json()['data']['task_id']
            final = self._wait_finished(1)
            status = client.post('/fund_info/batch_refresh/status', json={'plan_id': 1})
            self.assertEqual(status.status_code, 200)
            self.assertEqual(status.get_json()['data']['task_id'], task_id)
            ack = client.post('/fund_info/batch_refresh/ack', json={'task_id': task_id})
            self.assertEqual(ack.status_code, 200)
            self.assertTrue(ack.get_json()['data']['acknowledged'])
        self.assertEqual(final['status'], 'completed')


if __name__ == '__main__':
    unittest.main()
