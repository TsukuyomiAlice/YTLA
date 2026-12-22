# encoding = utf-8

import os
import sqlite3
import tempfile
import unittest
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_transaction_management_test_logs_')

from core.classic.frame.database.process import processDatabaseSqlite
from features.investment.modules.transaction_management.dao import daoTransactionHistory
from features.investment.modules.transaction_management.process import processModuleTransactionManagement
from features.investment.modules.transaction_management.routes import routeModuleTransactionManagement
from flask import Flask


FUND_CODE = '000001'
FUND_CODE_2 = '000002'


class TestTransactionManagement(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._data_dir = self._tmp.name
        self._fund_dir = os.path.join(self._data_dir, 'investment', 'fund_info')
        os.makedirs(self._fund_dir)
        self._fund_db = os.path.join(self._fund_dir, 'fund.db')
        self._create_fund_tables()

        self._patch_dir = mock.patch.object(
            processDatabaseSqlite, 'db_folder_path', self._data_dir
        )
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
                conn.execute(
                    'INSERT INTO FUND_HISTORY(CODE, TRANSACTION_DATE, CURRENT_PRICE, ORIGIN_PRICE,'
                    ' FLUCTUATION, SHARE_CHANGE_RATIO, SHARE_CHANGE_NOTE)'
                    " VALUES (?, '2026-12-22', 1.25, 1.2, 1.0, 0, '')",
                    (FUND_CODE,),
                )
        finally:
            conn.close()

    def _add(self, transaction_type='01', amount=1000, share=800, price=1.25,
             fee=0, date='2026-12-22', code=FUND_CODE):
        return processModuleTransactionManagement.add_transaction(
            1, 2, code, date, transaction_type, amount, share, price, fee
        )

    def _update(self, transaction_id, transaction_type='08', amount=1200, share=900,
                price=1.3, fee=1.5, date='2026-12-22', code=FUND_CODE):
        return processModuleTransactionManagement.update_transaction(
            1, 2, transaction_id, code, date, transaction_type, amount, share, price, fee
        )

    def _delete(self, transaction_id):
        return processModuleTransactionManagement.delete_transaction(1, 2, transaction_id)

    def _row(self, transaction_id):
        rows = daoTransactionHistory.transaction_history_select_id(1, 2, transaction_id)
        self.assertEqual(len(rows), 1)
        return rows[0]

    def _client(self):
        app = Flask(__name__)
        app.register_blueprint(routeModuleTransactionManagement.investment_transaction_management_bp)
        return app.test_client()

    def test_add_buy_fills_price_from_history_and_share_from_amount(self):
        res = self._add(transaction_type='01', amount=1000, share=0, price=0, fee=0)
        self.assertTrue(res.success, res.msg)
        row = self._row(res.data['transaction_id'])
        self.assertEqual(row['TRANSACTION_TYPE'], '01')
        self.assertEqual(row['TRANSACTION_DATE'], '2026-12-22')
        self.assertAlmostEqual(row['TOTAL_PRICE'], 1000)
        self.assertAlmostEqual(row['UNIT_PRICE'], 1.25)
        self.assertAlmostEqual(row['SHARE'], 800.0)
        self.assertEqual(row['FUND_NAME'], 'Test Fund')

    def test_add_sell_fills_share_from_amount_and_price(self):
        res = self._add(transaction_type='11', amount=500, share=0, price=2.0)
        self.assertTrue(res.success, res.msg)
        row = self._row(res.data['transaction_id'])
        self.assertEqual(row['TRANSACTION_TYPE'], '11')
        self.assertAlmostEqual(row['SHARE'], 250.0)
        self.assertAlmostEqual(row['TOTAL_PRICE'], 500)

    def test_add_buy_fills_amount_from_share_and_price(self):
        res = self._add(transaction_type='01', amount=0, share=100, price=1.5)
        self.assertTrue(res.success, res.msg)
        row = self._row(res.data['transaction_id'])
        self.assertAlmostEqual(row['TOTAL_PRICE'], 150.0)
        self.assertAlmostEqual(row['SHARE'], 100.0)

    def test_add_rejects_non_x1_type(self):
        res = self._add(transaction_type='09')
        self.assertFalse(res.success)
        self.assertEqual(res.code, 400)
        self.assertEqual(daoTransactionHistory.transaction_history_select(1, 2, FUND_CODE), [])

    def test_update_x1_to_x8_changes_date_and_fields(self):
        added = self._add(transaction_type='01', amount=1000, share=800, price=1.25, fee=0)
        tx_id = added.data['transaction_id']
        res = self._update(tx_id, transaction_type='08', amount=1200, share=900,
                           price=1.3, fee=1.5, date='2026-12-21')
        self.assertTrue(res.success, res.msg)
        row = self._row(tx_id)
        self.assertEqual(row['TRANSACTION_TYPE'], '08')
        self.assertEqual(row['TRANSACTION_DATE'], '2026-12-21')
        self.assertAlmostEqual(row['TOTAL_PRICE'], 1200)
        self.assertAlmostEqual(row['SHARE'], 900)
        self.assertAlmostEqual(row['UNIT_PRICE'], 1.3)
        self.assertAlmostEqual(row['TRANSACTION_FEE'], 1.5)
        self.assertEqual(row['CODE'], FUND_CODE)
        self.assertEqual(row['FUND_NAME'], 'Test Fund')

    def test_update_x1_can_stay_x1(self):
        tx_id = self._add().data['transaction_id']
        res = self._update(tx_id, transaction_type='01', amount=1100, share=880,
                           price=1.25, fee=0)
        self.assertTrue(res.success, res.msg)
        row = self._row(tx_id)
        self.assertEqual(row['TRANSACTION_TYPE'], '01')
        self.assertAlmostEqual(row['TOTAL_PRICE'], 1100)
        self.assertAlmostEqual(row['SHARE'], 880)

    def test_update_x1_to_x9_then_x9_is_readonly(self):
        tx_id = self._add().data['transaction_id']
        res = self._update(tx_id, transaction_type='09', amount=1200, share=900,
                           price=1.3, fee=0)
        self.assertTrue(res.success, res.msg)
        self.assertEqual(self._row(tx_id)['TRANSACTION_TYPE'], '09')

        blocked = self._update(tx_id, transaction_type='09', amount=999, share=999,
                               price=2, fee=0)
        self.assertFalse(blocked.success)
        self.assertEqual(blocked.code, 400)
        self.assertIn('已完成', blocked.msg)
        row = self._row(tx_id)
        self.assertAlmostEqual(row['TOTAL_PRICE'], 1200)

    def test_update_x8_to_x9_allowed_but_x8_to_x8_rejected(self):
        tx_id = self._add().data['transaction_id']
        self.assertTrue(self._update(tx_id, transaction_type='08').success)

        blocked = self._update(tx_id, transaction_type='08', amount=1300)
        self.assertFalse(blocked.success)
        self.assertEqual(blocked.code, 400)

        allowed = self._update(tx_id, transaction_type='09', amount=1300)
        self.assertTrue(allowed.success, allowed.msg)
        self.assertEqual(self._row(tx_id)['TRANSACTION_TYPE'], '09')

    def test_update_rejects_category_change(self):
        tx_id = self._add(transaction_type='01').data['transaction_id']
        res = self._update(tx_id, transaction_type='19')
        self.assertFalse(res.success)
        self.assertEqual(res.code, 400)
        self.assertEqual(self._row(tx_id)['TRANSACTION_TYPE'], '01')

    def test_update_share_change_category_allows_x1_to_x8_and_x9(self):
        tx_id = self._add(transaction_type='21', amount=0, share=50, price=0).data['transaction_id']
        res = self._update(tx_id, transaction_type='28', amount=0, share=60, price=0)
        self.assertTrue(res.success, res.msg)
        self.assertEqual(self._row(tx_id)['TRANSACTION_TYPE'], '28')
        res = self._update(tx_id, transaction_type='29', amount=0, share=60, price=0)
        self.assertTrue(res.success, res.msg)
        self.assertEqual(self._row(tx_id)['TRANSACTION_TYPE'], '29')

    def test_update_to_buy_sell_fills_missing_price_share_and_amount(self):
        tx_id = self._add(transaction_type='01', amount=1000, share=800, price=1.25,
                          date='2026-12-20').data['transaction_id']
        res = self._update(tx_id, transaction_type='08', amount=1000, share=0,
                           price=0, date='2026-12-22')
        self.assertTrue(res.success, res.msg)
        row = self._row(tx_id)
        self.assertEqual(row['TRANSACTION_TYPE'], '08')
        self.assertEqual(row['TRANSACTION_DATE'], '2026-12-22')
        self.assertAlmostEqual(row['UNIT_PRICE'], 1.25)
        self.assertAlmostEqual(row['SHARE'], 800.0)

    def test_update_rejects_missing_record_and_code_mismatch(self):
        missing = self._update(999, transaction_type='08')
        self.assertFalse(missing.success)
        self.assertEqual(missing.code, 404)

        tx_id = self._add().data['transaction_id']
        mismatch = self._update(tx_id, transaction_type='08', code='999999')
        self.assertFalse(mismatch.success)
        self.assertEqual(mismatch.code, 400)
        self.assertEqual(self._row(tx_id)['TRANSACTION_TYPE'], '01')

    def test_delete_any_status_and_reject_missing(self):
        missing = self._delete(999)
        self.assertFalse(missing.success)
        self.assertEqual(missing.code, 404)

        tx_id = self._add().data['transaction_id']
        self.assertTrue(self._update(tx_id, transaction_type='09').success)
        deleted = self._delete(tx_id)
        self.assertTrue(deleted.success, deleted.msg)
        self.assertEqual(daoTransactionHistory.transaction_history_select_id(1, 2, tx_id), [])

    def test_fund_list_aggregates_and_sorts_by_latest_date(self):
        self._add(code=FUND_CODE, date='2026-12-20', amount=100, share=80, price=1.25)
        self._add(code=FUND_CODE, date='2026-12-22', amount=100, share=80, price=1.25)
        self._add(code=FUND_CODE_2, date='2026-12-21', amount=200, share=100, price=2.0)

        res = processModuleTransactionManagement.get_fund_list(1, 2)
        self.assertTrue(res.success, res.msg)
        self.assertEqual([f['code'] for f in res.data], [FUND_CODE, FUND_CODE_2])
        self.assertEqual(res.data[0]['fund_name'], 'Test Fund')
        self.assertEqual(res.data[0]['latest_transaction_date'], '2026-12-22')

    def test_history_sorted_by_date_desc_and_id_desc(self):
        first = self._add(transaction_type='01', date='2026-12-20').data['transaction_id']
        second = self._add(transaction_type='11', date='2026-12-22').data['transaction_id']
        third = self._add(transaction_type='21', date='2026-12-22', amount=0, share=10, price=0).data['transaction_id']

        res = processModuleTransactionManagement.get_fund_transactions(1, 2, FUND_CODE)
        self.assertTrue(res.success, res.msg)
        self.assertEqual([t['transaction_id'] for t in res.data], [third, second, first])

    def test_pending_lists_only_x1_and_x8(self):
        first = self._add(transaction_type='01', date='2026-12-20').data['transaction_id']
        second = self._add(transaction_type='11', date='2026-12-21').data['transaction_id']
        third = self._add(transaction_type='21', date='2026-12-22', amount=0, share=10, price=0).data['transaction_id']
        self.assertTrue(self._update(second, transaction_type='18', amount=1000, share=800, price=1.25, date='2026-12-21').success)
        self.assertTrue(self._update(third, transaction_type='29', amount=0, share=10, price=0, date='2026-12-22').success)

        res = processModuleTransactionManagement.get_pending_transactions(1, 2)
        self.assertTrue(res.success, res.msg)
        self.assertEqual([t['transaction_id'] for t in res.data], [second, first])
        self.assertEqual({t['transaction_type'] for t in res.data}, {'18', '01'})

    def test_routes_funds_pending_and_validation(self):
        client = self._client()
        added = client.post('/transaction_management/add', json={
            'plan_id': 1, 'module_id': 2, 'code': FUND_CODE,
            'transaction_date': '2026-12-22', 'transaction_type': '01',
            'amount': 1000, 'share': 800, 'price': 1.25, 'transaction_fee': 0,
        })
        self.assertEqual(added.status_code, 200)
        tx_id = added.get_json()['data']['transaction_id']

        bad_add = client.post('/transaction_management/add', json={
            'plan_id': 1, 'module_id': 2, 'code': FUND_CODE,
            'transaction_date': '2026-12-22', 'transaction_type': '08',
            'amount': 1000, 'share': 800, 'price': 1.25, 'transaction_fee': 0,
        })
        self.assertEqual(bad_add.status_code, 400)

        funds = client.post('/transaction_management/funds', json={'plan_id': 1, 'module_id': 2})
        self.assertEqual(funds.status_code, 200)
        self.assertEqual(funds.get_json()['data'][0]['code'], FUND_CODE)

        pending = client.post('/transaction_management/pending', json={'plan_id': 1, 'module_id': 2})
        self.assertEqual(pending.status_code, 200)
        self.assertEqual(pending.get_json()['data'][0]['transaction_id'], tx_id)

        history = client.post('/transaction_management/transactions', json={
            'plan_id': 1, 'module_id': 2, 'code': FUND_CODE,
        })
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.get_json()['data'][0]['transaction_id'], tx_id)

        single = client.post('/transaction_management/transaction', json={
            'plan_id': 1, 'module_id': 2, 'transaction_id': tx_id,
        })
        self.assertEqual(single.status_code, 200)

        bad_update = client.post('/transaction_management/update', json={
            'plan_id': 1, 'module_id': 2, 'transaction_id': tx_id, 'code': FUND_CODE,
            'transaction_date': '2026-12-22', 'transaction_type': '19',
            'amount': 1000, 'share': 800, 'price': 1.25, 'transaction_fee': 0,
        })
        self.assertEqual(bad_update.status_code, 400)

        ok_update = client.post('/transaction_management/update', json={
            'plan_id': 1, 'module_id': 2, 'transaction_id': tx_id, 'code': FUND_CODE,
            'transaction_date': '2026-12-21', 'transaction_type': '08',
            'amount': 1200, 'share': 900, 'price': 1.3, 'transaction_fee': 1,
        })
        self.assertEqual(ok_update.status_code, 200)
        self.assertTrue(ok_update.get_json()['success'])

        deleted = client.post('/transaction_management/delete', json={
            'plan_id': 1, 'module_id': 2, 'transaction_id': tx_id,
        })
        self.assertEqual(deleted.status_code, 200)
        self.assertTrue(deleted.get_json()['success'])

        missing_delete = client.post('/transaction_management/delete', json={
            'plan_id': 1, 'module_id': 2, 'transaction_id': tx_id,
        })
        self.assertEqual(missing_delete.status_code, 404)


if __name__ == '__main__':
    unittest.main()
