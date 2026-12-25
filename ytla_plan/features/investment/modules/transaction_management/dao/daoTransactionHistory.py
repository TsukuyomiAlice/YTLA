# coding=utf-8

import os

from core.classic.frame.database.func import sqliteConnector

"""
数据库路径: {base}/plan_{plan_id}/module_{module_id}/transaction.db
"""
table_name = "TRANSACTION_HISTORY"


def transaction_db_exists(plan_id: int, module_id: int):
    """交易库文件是否存在（不会创建文件）。"""
    path = sqliteConnector.database_root_plan_module(plan_id, module_id, 'transaction')
    return os.path.isfile(path)


class DBConnector:
    """Database connector for transaction history (plan+module scoped)."""

    def __init__(self, plan_id: int, module_id: int, ensure_table: bool = True):
        self.plan_id = plan_id
        self.module_id = module_id
        self.table_name = table_name
        self.ensure_table = ensure_table
        if ensure_table:
            self.create_table()

    def db_exists(self):
        return transaction_db_exists(self.plan_id, self.module_id)

    def table_exists(self):
        """检查数据库文件及交易表是否存在，不修改数据库。"""
        if not self.db_exists():
            return False
        path = sqliteConnector.database_root_plan_module(self.plan_id, self.module_id, 'transaction')
        try:
            rows = sqliteConnector.sqlite_cursor(
                path,
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
                [self.table_name],
                readonly=True,
            )
            return len(rows) > 0
        except Exception:
            return False

    def execute_cursor(self, sql, params=None):
        """
        数据库参数化查询执行方法（安全版本）

        使用参数化查询执行 SQL 语句，适用于包含用户输入或动态参数的场景，
        能有效防止 SQL 注入。主要用于 INSERT/UPDATE 等含动态值的 DML 语句。

        :param sql: str - 带有占位符的 SQL 语句（例如使用 ? 作为参数占位符）
        :param params: Tuple/List - 与 SQL 语句中占位符对应的参数值
        :return: sqlite3.Cursor 对象 - 包含执行结果的光标对象，
                 可通过 fetchall()/fetchone() 获取查询结果，
                 或通过 rowcount 获取受影响行数
        """
        if params is None:
            params = []
        if not self.ensure_table and not self.table_exists():
            return []
        res = sqliteConnector.execute_cursor_plan_module(self.plan_id, self.module_id, 'transaction', sql, params)
        return res

    def drop_table(self):
        """
        数据库的默认销毁方法
        :return:
        """
        sql = f"DROP TABLE {self.table_name}"
        self.execute_cursor(sql)

    def truncate_table(self):
        """
        数据库的默认清空方法
        :return:
        """
        sql1 = f"DELETE FROM {self.table_name} where 1 = 1"
        self.execute_cursor(sql1)
        sql2 = "VACUUM"
        self.execute_cursor(sql2)

    def create_table(self):
        """
        数据库的默认创建方法
        :return:
        """
        sql = f"CREATE TABLE IF NOT EXISTS {self.table_name}(" \
              f" TRANSACTION_ID integer," \
              f" CODE varchar(6) not null," \
              f" TRANSACTION_DATE date not null," \
              f" TRANSACTION_TYPE varchar(2) not null," \
              f" TOTAL_PRICE double," \
              f" SHARE double," \
              f" UNIT_PRICE double," \
              f" TRANSACTION_FEE double," \
              f" FUND_NAME varchar," \
              f" primary key (TRANSACTION_ID)" \
              f");"
        self.execute_cursor(sql)


"""
下方Instance方法
"""


class Instance:

    def __init__(self, transaction_id: int):
        self.transaction_id = transaction_id
        self.code: str = ''
        self.fund_name: str = ''
        self.transaction_date: str = ''
        self.transaction_type: str = ''
        self.amount: float = 0
        self.share: float = 0
        self.price: float = 0
        self.transaction_fee: float = 0

    def get_instance_by_pk(self, plan_id: int, module_id: int, ensure_table: bool = True):
        db_res = transaction_history_select_id(
            plan_id, module_id, self.transaction_id, ensure_table=ensure_table
        )
        if len(db_res) == 1:
            self.code = db_res[0]['CODE']
            self.fund_name = db_res[0]['FUND_NAME']
            self.transaction_date = db_res[0]['TRANSACTION_DATE']
            self.transaction_type = db_res[0]['TRANSACTION_TYPE']
            self.amount = db_res[0]['TOTAL_PRICE']
            self.share = db_res[0]['SHARE']
            self.price = db_res[0]['UNIT_PRICE']
            self.transaction_fee = db_res[0]['TRANSACTION_FEE']


def instance_list(plan_id: int, module_id: int, pk_list: list, ensure_table: bool = True):
    res = []
    for i in pk_list:
        p = Instance(i)
        p.get_instance_by_pk(plan_id, module_id, ensure_table=ensure_table)
        res.append(p)
    return res


def instance_list_by_code(plan_id: int, module_id: int, code: str, ensure_table: bool = True):
    pk_list = get_transaction_list(plan_id, module_id, code, ensure_table=ensure_table)
    if len(pk_list) > 0:
        for i in range(len(pk_list)):
            pk_list[i] = pk_list[i]['TRANSACTION_ID']
    return instance_list(plan_id, module_id, pk_list, ensure_table=ensure_table)


"""
下方DAO方法
"""


def transaction_history_generate_id(plan_id: int, module_id: int):
    """
    生成交易ID
    """
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT TRANSACTION_ID FROM {con.table_name} ORDER BY TRANSACTION_ID DESC LIMIT 1"
    res = con.execute_cursor(sql)
    transaction_id = 1 if len(res) == 0 else res[0]['TRANSACTION_ID'] + 1
    return transaction_id


def transaction_history_new_insert(plan_id: int, module_id: int, code, transaction_date, transaction_type, total_price, share):
    """
    新建交易
    :param code:
    :param transaction_date:
    :param transaction_type:
    :param total_price:
    :param share:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    transaction_id = transaction_history_generate_id(plan_id, module_id)
    sql = f"INSERT INTO {con.table_name}(TRANSACTION_ID, CODE, TRANSACTION_DATE, TRANSACTION_TYPE, TOTAL_PRICE, " \
          f"SHARE, UNIT_PRICE, TRANSACTION_FEE) VALUES (?, ?, ?, ?, ?, ?, 0, 0)"
    res = con.execute_cursor(
        sql, [transaction_id, code, transaction_date, transaction_type, total_price, share]
    )
    return res


def transaction_history_select_id(plan_id: int, module_id: int, transaction_id, ensure_table: bool = True):
    """
    抽取交易(指定交易编号)
    :param transaction_id:
    :return:
    """
    con = DBConnector(plan_id, module_id, ensure_table=ensure_table)
    sql = f"SELECT TRANSACTION_ID, CODE, FUND_NAME, TRANSACTION_DATE, TRANSACTION_TYPE, TOTAL_PRICE, " \
          f"SHARE, UNIT_PRICE, TRANSACTION_FEE FROM {con.table_name} WHERE TRANSACTION_ID = ?"
    res = con.execute_cursor(sql, [transaction_id])
    return res


def get_transaction_list(plan_id: int, module_id: int, code, ensure_table: bool = True):
    con = DBConnector(plan_id, module_id, ensure_table=ensure_table)
    sql = (f"SELECT TRANSACTION_ID FROM {con.table_name} WHERE CODE = ? "
           f"ORDER BY TRANSACTION_DATE ASC, TRANSACTION_TYPE DESC")
    res = con.execute_cursor(sql, [code])
    return res


def transaction_history_new_full_insert(
        plan_id: int, module_id: int,
        code, transaction_date, transaction_type, total_price, share, unit_price, transaction_fee, fund_name):
    """
    插入完整交易
    :param code:
    :param transaction_date:
    :param transaction_type:
    :param total_price:
    :param share:
    :param unit_price:
    :param transaction_fee:
    :param fund_name:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    transaction_id = transaction_history_generate_id(plan_id, module_id)
    sql = f"INSERT INTO {con.table_name}(TRANSACTION_ID, CODE, TRANSACTION_DATE, TRANSACTION_TYPE, TOTAL_PRICE, " \
          f"SHARE, UNIT_PRICE, TRANSACTION_FEE, FUND_NAME) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
    res = con.execute_cursor(
        sql,
        [transaction_id, code, transaction_date, transaction_type, total_price, share,
         unit_price, transaction_fee, fund_name]
    )
    return res


def transaction_history_select(plan_id: int, module_id: int, code, ensure_table: bool = True):
    """
    抽取交易(按交易日期、交易编号降序)
    :param code:
    :param ensure_table: 为 False 时只读查询，不创建数据库或交易表
    :return:
    """
    con = DBConnector(plan_id, module_id, ensure_table=ensure_table)
    sql = f"SELECT * FROM {con.table_name} WHERE CODE = ? " \
          f"ORDER BY TRANSACTION_DATE DESC, TRANSACTION_ID DESC"
    res = con.execute_cursor(sql, [code])
    return res


def transaction_history_select_pending(plan_id: int, module_id: int):
    """
    抽取尚未确认或完成的交易（交易类型末位为 1 或 8）
    :return:
    """
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT TRANSACTION_ID, CODE, FUND_NAME, TRANSACTION_DATE, TRANSACTION_TYPE, TOTAL_PRICE, " \
          f"SHARE, UNIT_PRICE, TRANSACTION_FEE FROM {con.table_name} " \
          f"WHERE SUBSTR(TRANSACTION_TYPE, 2, 1) IN ('1', '8') " \
          f"ORDER BY TRANSACTION_DATE DESC, TRANSACTION_ID DESC"
    res = con.execute_cursor(sql)
    return res


def transaction_fund_summary_list(plan_id: int, module_id: int, ensure_table: bool = True):
    """
    按基金代码汇总交易库中出现过的基金，按最近交易日期降序
    :return:
    """
    con = DBConnector(plan_id, module_id, ensure_table=ensure_table)
    sql = f"SELECT CODE, MAX(COALESCE(FUND_NAME, '')) AS FUND_NAME, " \
          f"MAX(TRANSACTION_DATE) AS LATEST_TRANSACTION_DATE " \
          f"FROM {con.table_name} GROUP BY CODE " \
          f"ORDER BY LATEST_TRANSACTION_DATE DESC, CODE ASC"
    res = con.execute_cursor(sql)
    return res


def transaction_history_count(plan_id: int, module_id: int, ensure_table: bool = True):
    """统计交易记录数量（可只读，不创建数据库或表）。"""
    con = DBConnector(plan_id, module_id, ensure_table=ensure_table)
    sql = f"SELECT COUNT(*) AS COUNT FROM {con.table_name}"
    res = con.execute_cursor(sql)
    if len(res) == 0:
        return 0
    return res[0]['COUNT']


def transaction_history_select_asc(plan_id: int, module_id: int, code):
    """
    抽取交易(按交易日期升序)
    :param code:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT * FROM {con.table_name} WHERE CODE = ? " \
          f"ORDER BY TRANSACTION_DATE ASC, TRANSACTION_TYPE DESC, TRANSACTION_ID ASC"
    res = con.execute_cursor(sql, [code])
    return res


def transaction_history_select_after_date_asc(plan_id: int, module_id: int, code, transaction_date):
    """
    抽取交易(按交易日期升序)
    :param code:
    :param transaction_date:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT * FROM {con.table_name} WHERE CODE = ? " \
          f"AND TRANSACTION_DATE > ? " \
          f"ORDER BY TRANSACTION_DATE ASC, TRANSACTION_TYPE DESC"
    res = con.execute_cursor(sql, [code, transaction_date])
    return res


def transaction_history_select_multi_id(plan_id: int, module_id: int, transaction_ids):
    """
    抽取交易(多比交易)
    :param transaction_ids:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT TRANSACTION_ID, CODE, FUND_NAME, TRANSACTION_DATE, TRANSACTION_TYPE, TOTAL_PRICE, " \
          f"SHARE, UNIT_PRICE, TRANSACTION_FEE FROM {con.table_name} WHERE TRANSACTION_ID in {transaction_ids}"
    res = con.execute_cursor(sql)
    return res


def transaction_history_update(plan_id: int, module_id: int, transaction_id, transaction_type, total_price, share, unit_price, transaction_fee, transaction_date=None):
    """
    更新交易情报
    :param transaction_id:
    :param transaction_type:
    :param total_price:
    :param share:
    :param unit_price:
    :param transaction_fee:
    :param transaction_date: 可选，传入时同时更新交易日期
    :return:
    """
    con = DBConnector(plan_id, module_id)
    if transaction_date is None:
        sql = f"UPDATE {con.table_name} " \
              f"SET TRANSACTION_TYPE = ?, " \
              f"TOTAL_PRICE = ?, " \
              f"SHARE = ?, " \
              f"UNIT_PRICE = ?, " \
              f"TRANSACTION_FEE = ? " \
              f"WHERE TRANSACTION_ID = ?"
        params = [transaction_type, total_price, share, unit_price, transaction_fee, transaction_id]
    else:
        sql = f"UPDATE {con.table_name} " \
              f"SET TRANSACTION_DATE = ?, " \
              f"TRANSACTION_TYPE = ?, " \
              f"TOTAL_PRICE = ?, " \
              f"SHARE = ?, " \
              f"UNIT_PRICE = ?, " \
              f"TRANSACTION_FEE = ? " \
              f"WHERE TRANSACTION_ID = ?"
        params = [transaction_date, transaction_type, total_price, share, unit_price, transaction_fee, transaction_id]
    res = con.execute_cursor(sql, params)
    return res


def transaction_history_delete(plan_id: int, module_id: int, transaction_id):
    """
    删除不正确的交易内容
    :param transaction_id:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    sql = f"DELETE FROM {con.table_name} WHERE TRANSACTION_ID = ?"
    res = con.execute_cursor(sql, [transaction_id])
    return res


def transaction_history_get_id(plan_id: int, module_id: int, code):
    """
    获取最近的交易
    :param code:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT TRANSACTION_ID FROM {con.table_name} WHERE CODE = ? ORDER BY TRANSACTION_ID DESC LIMIT 1"
    res = con.execute_cursor(sql, [code])
    return res


def transaction_history_get_id_all(plan_id: int, module_id: int, code):
    """
    获取最近的交易
    :param code:
    :return:
    """
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT TRANSACTION_ID FROM {con.table_name} WHERE CODE = ? " \
          f"AND TRANSACTION_TYPE IN ('01', '11', '21', '31', '41') " \
          f"ORDER BY TRANSACTION_DATE"
    res = con.execute_cursor(sql, [code])
    return res


def transaction_fund_code_get(plan_id: int, module_id: int, ensure_table: bool = True):
    """
    获取所有存在的交易的交易记录
    :param ensure_table: 为 False 时只读查询，不创建数据库或交易表
    """
    con = DBConnector(plan_id, module_id, ensure_table=ensure_table)
    sql = f"SELECT DISTINCT CODE FROM {con.table_name}"
    res = con.execute_cursor(sql)
    return res


def check_share_change_records(plan_id: int, module_id: int, code, transaction_date, transaction_id):
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT COUNT(*) AS COUNT FROM {con.table_name} WHERE " \
          f"CODE = ? AND TRANSACTION_TYPE = '28' AND " \
          f"TRANSACTION_DATE = ? and transaction_id < ?"
    res = con.execute_cursor(sql, [code, transaction_date, transaction_id])[0]['COUNT']
    return res


def select_appointed_transactions(plan_id: int, module_id: int, code):
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT TRANSACTION_ID, TRANSACTION_TYPE, TOTAL_PRICE, SHARE FROM {con.table_name} WHERE " \
          f"CODE = ? AND TRANSACTION_TYPE IN ('01', '11')"
    res = con.execute_cursor(sql, [code])
    return res


def select_plain_fund_name_list(plan_id: int, module_id: int):
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT DISTINCT CODE FROM {con.table_name} WHERE FUND_NAME = ''"
    res = con.execute_cursor(sql)
    return res


def update_fund_name(plan_id: int, module_id: int, code, fund_name):
    con = DBConnector(plan_id, module_id)
    sql = f"UPDATE {con.table_name} SET FUND_NAME = ? WHERE CODE = ?"
    con.execute_cursor(sql, [fund_name, code])


def transaction_sum(plan_id: int, module_id: int, code, transaction_type):
    con = DBConnector(plan_id, module_id)
    sql = (f"SELECT SUM(SHARE), SUM(TOTAL_PRICE) FROM {con.table_name} "
           f"WHERE CODE = ? AND TRANSACTION_TYPE IN ({transaction_type})")
    res = con.execute_cursor(sql, [code])[0]
    result = [0, 0]
    if res[0] is not None:
        result[0] = res[0]
    if res[1] is not None:
        result[1] = res[1]
    return result


def maintain_get_transaction_list(plan_id: int, module_id: int):
    con = DBConnector(plan_id, module_id)
    sql = f"SELECT TRANSACTION_ID FROM {con.table_name} ORDER BY TRANSACTION_DATE ASC, TRANSACTION_ID ASC"
    res = con.execute_cursor(sql)
    return res


def maintain_update_transaction_list(plan_id: int, module_id: int, old_transaction_id, new_transaction_id):
    con = DBConnector(plan_id, module_id)
    sql = (f"UPDATE {con.table_name} SET "
           f"TRANSACTION_ID = ? WHERE TRANSACTION_ID = ?")
    con.execute_cursor(sql, [new_transaction_id, old_transaction_id])


def update_transactions_to_confirmed(plan_id: int, module_id: int):
    con = DBConnector(plan_id, module_id)
    sql = f"UPDATE {con.table_name} SET TRANSACTION_TYPE = '09' WHERE TRANSACTION_TYPE = '01'"
    con.execute_cursor(sql)
    sql = f"UPDATE {con.table_name} SET TRANSACTION_TYPE = '19' WHERE TRANSACTION_TYPE = '11'"
    con.execute_cursor(sql)
    sql = f"UPDATE {con.table_name} SET TRANSACTION_TYPE = '29' WHERE TRANSACTION_TYPE = '21'"
    con.execute_cursor(sql)
    sql = f"UPDATE {con.table_name} SET TRANSACTION_TYPE = '39' WHERE TRANSACTION_TYPE = '31'"
    con.execute_cursor(sql)
    sql = f"UPDATE {con.table_name} SET TRANSACTION_TYPE = '49' WHERE TRANSACTION_TYPE = '41'"
    con.execute_cursor(sql)
