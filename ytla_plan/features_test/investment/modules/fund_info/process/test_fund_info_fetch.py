# encoding = utf-8

import os
import sqlite3
import tempfile
import unittest
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_fund_info_fetch_test_logs_')

from core.classic.frame.database.process import processDatabaseSqlite
from features.investment.modules.fund_info.process import processModuleFundInfo
from flask import Flask
from features.investment.modules.fund_info.routes import routeModuleFundInfo


FUND_CODE = '000001'
NEW_CODE = '123456'


class TestFundInfoFetchOnMissing(unittest.TestCase):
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
        self._patch_dir.start()
        self._patch_files.start()
        self.addCleanup(self._patch_dir.stop)
        self.addCleanup(self._patch_files.stop)
        self.addCleanup(self._tmp.cleanup)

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

    def _seed_existing_fund(self):
        conn = sqlite3.connect(self._fund_db)
        try:
            with conn:
                conn.execute(
                    'INSERT INTO FUND_INFO(CODE, NAME, FUND_TYPE, RATIO, SHARE_ACCURACY, FEE_FREE_LIMIT)'
                    " VALUES (?, 'Existing Fund', '混合型', 1, 2, 0)",
                    (FUND_CODE,),
                )
                conn.execute(
                    'INSERT INTO FUND_HISTORY(CODE, TRANSACTION_DATE, CURRENT_PRICE, ORIGIN_PRICE,'
                    ' FLUCTUATION, SHARE_CHANGE_RATIO, SHARE_CHANGE_NOTE)'
                    " VALUES (?, '2026-12-22', 1.25, 1.2, 1.0, 0, '')",
                    (FUND_CODE,),
                )
        finally:
            conn.close()

    def _fund_row(self, code):
        conn = sqlite3.connect(self._fund_db)
        try:
            return conn.execute('SELECT CODE, NAME FROM FUND_INFO WHERE CODE = ?', (code,)).fetchall()
        finally:
            conn.close()

    def _history_count(self, code):
        conn = sqlite3.connect(self._fund_db)
        try:
            return conn.execute('SELECT COUNT(*) FROM FUND_HISTORY WHERE CODE = ?', (code,)).fetchone()[0]
        finally:
            conn.close()

    def test_existing_fund_does_not_trigger_fetch(self):
        self._seed_existing_fund()
        with mock.patch.object(processModuleFundInfo.scriptFundInfo, 'get_name') as get_name, \
                mock.patch.object(processModuleFundInfo.scriptFundHistory, 'get_history') as get_history:
            res = processModuleFundInfo.get_fund_info(FUND_CODE)
            history_res = processModuleFundInfo.get_fund_history(FUND_CODE)
        self.assertTrue(res.success, res.msg)
        self.assertEqual(res.data['name'], 'Existing Fund')
        self.assertAlmostEqual(res.data['latest_price'], 1.25)
        self.assertTrue(history_res.success, history_res.msg)
        self.assertEqual(len(history_res.data), 1)
        get_name.assert_not_called()
        get_history.assert_not_called()

    def test_missing_fund_triggers_fetch_and_returns_info_and_history(self):
        def fake_get_name(code):
            processModuleFundInfo.daoFundInfo.fund_info_insert(code, 'Fetched Fund')
            return 'Fetched Fund'

        def fake_get_history(code):
            processModuleFundInfo.daoFundHistory.fund_history_insert(
                code, '2026-12-22', 1.5, 1.4, 1.0, 0, ''
            )

        with mock.patch.object(processModuleFundInfo.scriptFundInfo, 'get_name', side_effect=fake_get_name) as get_name, \
                mock.patch.object(processModuleFundInfo.scriptFundHistory, 'get_history', side_effect=fake_get_history) as get_history:
            res = processModuleFundInfo.get_fund_info(NEW_CODE)
            history_res = processModuleFundInfo.get_fund_history(NEW_CODE)

        self.assertTrue(res.success, res.msg)
        self.assertEqual(res.data['code'], NEW_CODE)
        self.assertEqual(res.data['name'], 'Fetched Fund')
        self.assertAlmostEqual(res.data['latest_price'], 1.5)
        self.assertTrue(history_res.success, history_res.msg)
        self.assertEqual(len(history_res.data), 1)
        self.assertEqual(history_res.data[0]['transaction_date'], '2026-12-22')
        get_name.assert_called_once_with(NEW_CODE)
        get_history.assert_called_once_with(NEW_CODE)

    def test_missing_fund_invalid_code_returns_clear_error_without_insert(self):
        with mock.patch.object(processModuleFundInfo.scriptFundInfo, 'get_name', return_value='error') as get_name, \
                mock.patch.object(processModuleFundInfo.scriptFundHistory, 'get_history') as get_history:
            res = processModuleFundInfo.get_fund_info('999999')

        self.assertFalse(res.success)
        self.assertEqual(res.code, 404)
        self.assertIn('基金不存在', res.msg)
        get_name.assert_called_once_with('999999')
        get_history.assert_not_called()
        self.assertEqual(self._fund_row('999999'), [])

    def test_missing_fund_fetch_exception_returns_clear_error(self):
        with mock.patch.object(
                processModuleFundInfo.scriptFundInfo, 'get_name', side_effect=RuntimeError('network down')):
            res = processModuleFundInfo.get_fund_info('999998')

        self.assertFalse(res.success)
        self.assertEqual(res.code, 404)
        self.assertIn('基金不存在或获取基金信息失败', res.msg)
        self.assertIn('network down', res.msg)
        self.assertEqual(self._fund_row('999998'), [])

    def test_history_endpoint_fetches_missing_history_for_existing_fund(self):
        self._seed_existing_fund()
        # remove existing history so history is missing for known fund
        conn = sqlite3.connect(self._fund_db)
        try:
            with conn:
                conn.execute('DELETE FROM FUND_HISTORY WHERE CODE = ?', (FUND_CODE,))
        finally:
            conn.close()

        def fake_get_history(code):
            processModuleFundInfo.daoFundHistory.fund_history_insert(
                code, '2026-12-23', 1.6, 1.5, 2.0, 0, ''
            )

        with mock.patch.object(processModuleFundInfo.scriptFundInfo, 'get_name') as get_name, \
                mock.patch.object(processModuleFundInfo.scriptFundHistory, 'get_history', side_effect=fake_get_history) as get_history:
            res = processModuleFundInfo.get_fund_history(FUND_CODE)

        self.assertTrue(res.success, res.msg)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]['current_price'], 1.6)
        get_name.assert_not_called()
        get_history.assert_called_once_with(FUND_CODE)

    def test_history_endpoint_unknown_code_fails_without_fetch_history(self):
        with mock.patch.object(processModuleFundInfo.scriptFundInfo, 'get_name', return_value='error') as get_name, \
                mock.patch.object(processModuleFundInfo.scriptFundHistory, 'get_history') as get_history:
            res = processModuleFundInfo.get_fund_history('999997')

        self.assertFalse(res.success)
        self.assertEqual(res.code, 404)
        get_name.assert_called_once_with('999997')
        get_history.assert_not_called()
        self.assertEqual(self._history_count('999997'), 0)

    def test_get_route_returns_404_for_unknown_code(self):
        app = Flask(__name__)
        app.register_blueprint(routeModuleFundInfo.investment_fund_info_bp)
        client = app.test_client()
        with mock.patch.object(processModuleFundInfo.scriptFundInfo, 'get_name', return_value='error'):
            response = client.post('/fund_info/get', json={'code': '999996'})
        self.assertEqual(response.status_code, 404)
        body = response.get_json()
        self.assertFalse(body['success'])
        self.assertIn('基金不存在', body['message'])


if __name__ == '__main__':
    unittest.main()
