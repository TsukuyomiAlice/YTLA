# encoding = utf-8

import os
import sqlite3
import tempfile
import unittest
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_fund_transaction_source_test_logs_')

from core.classic.frame.database.process import processDatabaseSqlite
from features.investment.modules.fund_transaction.process import processModuleFundTransaction
from features.investment.modules.fund_transaction.routes import routeModuleFundTransaction
from features.investment.modules.transaction_management.process import processModuleTransactionManagement
from flask import Flask


FUND_CODE = '000001'
FUND_CODE_2 = '000002'

MODULES = [
    {
        'module_id': 10, 'belong_plan_id': 1, 'name': 'Source A',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': 'active source', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 11, 'belong_plan_id': 1, 'name': 'Inactive Source',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '0', 'delete_flag': '0',
    },
    {
        'module_id': 12, 'belong_plan_id': 1, 'name': 'Wrong Subtype',
        'module_type': 'investment', 'module_sub_type': 'fund_info',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 13, 'belong_plan_id': 2, 'name': 'Other Plan Source',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': '', 'active_flag': '1', 'delete_flag': '0',
    },
    {
        'module_id': 14, 'belong_plan_id': 1, 'name': 'Source B',
        'module_type': 'investment', 'module_sub_type': 'transaction_management',
        'description': 'empty source', 'active_flag': '1', 'delete_flag': '0',
    },
]


class TestFundTransactionDataSource(unittest.TestCase):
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
            processModuleFundTransaction.daoModules, 'get_modules', return_value=MODULES
        )
        self._patch_dir.start()
        self._patch_files.start()
        self._patch_modules.start()
        self.addCleanup(self._patch_dir.stop)
        self.addCleanup(self._patch_files.stop)
        self.addCleanup(self._patch_modules.stop)
        self.addCleanup(self._tmp.cleanup)

    def _transaction_db_path(self, module_id):
        return os.path.join(self._data_dir, 'plan_1', f'module_{module_id}', 'transaction.db')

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
                conn.execute(
                    'INSERT INTO FUND_INFO(CODE, NAME, FUND_TYPE, RATIO, SHARE_ACCURACY, FEE_FREE_LIMIT)'
                    " VALUES (?, 'Test Fund', '混合型', 1, 2, 0)",
                    (FUND_CODE,),
                )
                conn.execute(
                    'INSERT INTO FUND_INFO(CODE, NAME, FUND_TYPE, RATIO, SHARE_ACCURACY, FEE_FREE_LIMIT)'
                    " VALUES (?, 'Second Fund', '股票型', 1, 2, 0)",
                    (FUND_CODE_2,),
                )
                for date, price, origin, fluctuation in [
                    ('2026-12-18', 1.2, 1.1, 0.5),
                    ('2026-12-19', 1.22, 1.2, 1.0),
                    ('2026-12-22', 1.25, 1.22, 2.0),
                ]:
                    conn.execute(
                        'INSERT INTO FUND_HISTORY(CODE, TRANSACTION_DATE, CURRENT_PRICE, ORIGIN_PRICE,'
                        ' FLUCTUATION, SHARE_CHANGE_RATIO, SHARE_CHANGE_NOTE)'
                        " VALUES (?, ?, ?, ?, ?, 0, '')",
                        (FUND_CODE, date, price, origin, fluctuation),
                    )
                conn.execute(
                    'INSERT INTO FUND_HISTORY(CODE, TRANSACTION_DATE, CURRENT_PRICE, ORIGIN_PRICE,'
                    ' FLUCTUATION, SHARE_CHANGE_RATIO, SHARE_CHANGE_NOTE)'
                    " VALUES (?, '2026-12-22', 2.0, 1.9, 1.0, 0, '')",
                    (FUND_CODE_2,),
                )
        finally:
            conn.close()

    def _add_transaction(self, module_id=10, code=FUND_CODE, date='2026-12-22',
                         tx_type='01', amount=1000, share=800, price=1.25):
        res = processModuleTransactionManagement.add_transaction(
            1, module_id, code, date, tx_type, amount, share, price, 0
        )
        self.assertTrue(res.success, res.msg)
        return res.data['transaction_id']

    def _client(self):
        app = Flask(__name__)
        app.register_blueprint(routeModuleFundTransaction.investment_fund_transaction_bp)
        return app.test_client()

    def test_data_sources_filters_and_does_not_create_missing_db(self):
        res = processModuleFundTransaction.get_data_sources(1)
        self.assertTrue(res.success, res.msg)
        self.assertEqual([item['module_id'] for item in res.data], [10, 14])
        for item in res.data:
            self.assertEqual(item['fund_count'], 0)
            self.assertFalse(item['db_exists'])
            self.assertFalse(os.path.exists(self._transaction_db_path(item['module_id'])))

        client = self._client()
        missing_plan = client.post('/fund_transaction/data_sources', json={})
        self.assertEqual(missing_plan.status_code, 400)

    def test_data_sources_and_source_funds_read_existing_db_without_creation(self):
        self._add_transaction(code=FUND_CODE, date='2026-12-20')
        self._add_transaction(code=FUND_CODE, date='2026-12-22')
        self._add_transaction(code=FUND_CODE_2, date='2026-12-21', amount=200, share=100, price=2.0)

        res = processModuleFundTransaction.get_data_sources(1)
        self.assertTrue(res.success, res.msg)
        by_id = {item['module_id']: item for item in res.data}
        self.assertEqual(by_id[10]['fund_count'], 2)
        self.assertEqual(by_id[10]['latest_transaction_date'], '2026-12-22')
        self.assertTrue(by_id[10]['db_exists'])
        self.assertEqual(by_id[14]['fund_count'], 0)
        self.assertFalse(by_id[14]['db_exists'])
        self.assertFalse(os.path.exists(self._transaction_db_path(14)))

        funds = processModuleFundTransaction.get_source_funds(1, 10)
        self.assertTrue(funds.success, funds.msg)
        self.assertEqual([f['code'] for f in funds.data], [FUND_CODE, FUND_CODE_2])
        self.assertEqual(funds.data[0]['fund_name'], 'Test Fund')
        self.assertEqual(funds.data[0]['latest_transaction_date'], '2026-12-22')

        empty_funds = processModuleFundTransaction.get_source_funds(1, 14)
        self.assertTrue(empty_funds.success, empty_funds.msg)
        self.assertEqual(empty_funds.data, [])
        self.assertFalse(os.path.exists(self._transaction_db_path(14)))

        inactive = processModuleFundTransaction.get_source_funds(1, 11)
        self.assertFalse(inactive.success)
        self.assertEqual(inactive.code, 400)
        self.assertIn('停用', inactive.msg)

        other_plan = processModuleFundTransaction.get_source_funds(1, 13)
        self.assertFalse(other_plan.success)
        self.assertEqual(other_plan.code, 400)
        self.assertIn('不属于当前 Plan', other_plan.msg)

    def test_analysis_validates_source_module(self):
        missing = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 999)
        self.assertFalse(missing.success)
        self.assertEqual(missing.code, 400)
        self.assertIn('不存在', missing.msg)

        inactive = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 11)
        self.assertFalse(inactive.success)
        self.assertEqual(inactive.code, 400)
        self.assertIn('停用', inactive.msg)

        wrong_type = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 12)
        self.assertFalse(wrong_type.success)
        self.assertEqual(wrong_type.code, 400)
        self.assertIn('不是 transaction_management', wrong_type.msg)

        other_plan = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 13)
        self.assertFalse(other_plan.success)
        self.assertEqual(other_plan.code, 400)
        self.assertIn('不属于当前 Plan', other_plan.msg)

        client = self._client()
        missing_source = client.post('/fund_transaction/analysis', json={
            'plan_id': 1, 'module_id': 5, 'code': FUND_CODE,
        })
        self.assertEqual(missing_source.status_code, 400)

    def test_analysis_missing_db_returns_empty_state_without_creating(self):
        res = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 10)
        self.assertTrue(res.success, res.msg)
        self.assertEqual(res.data['source_status'], 'missing')
        self.assertEqual(res.data['match_list'], [])
        self.assertEqual(res.data['profit_list'], [])
        self.assertEqual(res.data['transactions'], [])
        self.assertEqual(res.data['brief']['code'], FUND_CODE)
        self.assertEqual(res.data['brief']['fund_name'], 'Test Fund')
        self.assertAlmostEqual(res.data['brief']['latest_price'], 1.25)
        self.assertFalse(os.path.exists(self._transaction_db_path(10)))

        client = self._client()
        route_res = client.post('/fund_transaction/analysis', json={
            'plan_id': 1, 'module_id': 5, 'code': FUND_CODE, 'source_module_id': 10,
        })
        self.assertEqual(route_res.status_code, 200)
        body = route_res.get_json()
        self.assertTrue(body['success'])
        self.assertEqual(body['data']['source_status'], 'missing')
        self.assertFalse(os.path.exists(self._transaction_db_path(10)))

    def test_analysis_missing_table_and_empty_db_return_empty_state_without_create(self):
        db_path = self._transaction_db_path(10)
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        sqlite3.connect(db_path).close()

        no_table = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 10)
        self.assertTrue(no_table.success, no_table.msg)
        self.assertEqual(no_table.data['source_status'], 'missing')
        conn = sqlite3.connect(db_path)
        try:
            table_count = conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='TRANSACTION_HISTORY'"
            ).fetchone()[0]
            self.assertEqual(table_count, 0)
            conn.execute(
                'CREATE TABLE TRANSACTION_HISTORY(TRANSACTION_ID integer, CODE varchar(6) not null,'
                ' TRANSACTION_DATE date not null, TRANSACTION_TYPE varchar(2) not null,'
                ' TOTAL_PRICE double, SHARE double, UNIT_PRICE double, TRANSACTION_FEE double,'
                ' FUND_NAME varchar, primary key (TRANSACTION_ID))'
            )
            conn.commit()
        finally:
            conn.close()

        empty_db = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 10)
        self.assertTrue(empty_db.success, empty_db.msg)
        self.assertEqual(empty_db.data['source_status'], 'empty')
        self.assertEqual(empty_db.data['match_list'], [])
        self.assertEqual(empty_db.data['transactions'], [])
        conn = sqlite3.connect(db_path)
        try:
            row_count = conn.execute('SELECT COUNT(*) FROM TRANSACTION_HISTORY').fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(row_count, 0)

    def test_analysis_with_transactions_and_empty_fund_transactions(self):
        self._add_transaction(module_id=10, code=FUND_CODE, date='2026-12-22',
                              tx_type='01', amount=1000, share=800, price=1.25)
        res = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 10)
        self.assertTrue(res.success, res.msg)
        self.assertEqual(res.data['source_status'], 'ok')
        self.assertEqual(len(res.data['match_list']), 1)
        self.assertEqual(res.data['brief']['code'], FUND_CODE)
        self.assertEqual(res.data['brief']['fund_name'], 'Test Fund')
        self.assertEqual(res.data['brief']['last_transaction_date'], '2026-12-22')

        # 源库存在且有数据，但该基金没有交易记录：应返回空分析而不是报错
        empty_fund = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE_2, 10)
        self.assertTrue(empty_fund.success, empty_fund.msg)
        self.assertEqual(empty_fund.data['source_status'], 'ok')
        self.assertEqual(empty_fund.data['match_list'], [])
        self.assertEqual(empty_fund.data['transactions'], [])
        self.assertEqual(empty_fund.data['brief']['code'], FUND_CODE_2)
        self.assertEqual(empty_fund.data['brief']['last_transaction_date'], '')
        self.assertAlmostEqual(empty_fund.data['brief']['latest_price'], 2.0)

    def test_analysis_returns_raw_transactions_for_requested_code(self):
        buy_id = self._add_transaction(module_id=10, code=FUND_CODE, date='2026-12-22',
                                       tx_type='01', amount=1000, share=800, price=1.25)
        share_change_res = processModuleTransactionManagement.add_transaction(
            1, 10, FUND_CODE, '2026-12-18', '21', 0, 50, 0, 0
        )
        self.assertTrue(share_change_res.success, share_change_res.msg)
        share_change_id = share_change_res.data['transaction_id']
        self._add_transaction(module_id=10, code=FUND_CODE_2, date='2026-12-21',
                              tx_type='11', amount=200, share=100, price=2.0)

        res = processModuleFundTransaction.get_transaction_analysis(1, 5, FUND_CODE, 10)
        self.assertTrue(res.success, res.msg)
        self.assertEqual(res.data['source_status'], 'ok')
        transactions = res.data['transactions']
        self.assertEqual(len(transactions), 2)
        self.assertEqual([item['transaction_date'] for item in transactions],
                         ['2026-12-18', '2026-12-22'])
        self.assertEqual([item['transaction_type'] for item in transactions], ['21', '01'])
        self.assertEqual(transactions[0]['transaction_id'], share_change_id)
        self.assertEqual(transactions[0]['code'], FUND_CODE)
        self.assertEqual(transactions[0]['share'], 50)
        self.assertEqual(transactions[1]['transaction_id'], buy_id)
        self.assertEqual(transactions[1]['amount'], 1000)
        self.assertEqual(transactions[1]['price'], 1.25)
        self.assertEqual(transactions[1]['transaction_fee'], 0)
        self.assertEqual(transactions[1]['fund_name'], 'Test Fund')


if __name__ == '__main__':
    unittest.main()
