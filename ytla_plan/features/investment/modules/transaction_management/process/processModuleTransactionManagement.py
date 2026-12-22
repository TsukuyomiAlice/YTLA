# coding=utf-8
from core.classic.frame._type.func.loggerConfig import process_log
from core.classic.frame.router.instance.instanceProcessToRoutes import Response
from ..dao import daoTransactionHistory
from ..script import scriptTransactionHistory
from ...fund_info.dao import daoFundInfo


# 新增交易只允许 x1（生成）状态：买入、卖出、份额变动、份额分红、现金分红
ADD_ALLOWED_TYPES = ('01', '11', '21', '31', '41')
# 交易类型首位（类别）不可变，末位（状态）只允许按规则迁移
TRANSACTION_CATEGORIES = ('0', '1', '2', '3', '4')
STATUS_SUFFIX_GENERATE = '1'
STATUS_SUFFIX_CONFIRMED = '8'
STATUS_SUFFIX_DONE = '9'
ALLOWED_TRANSITIONS = {
    STATUS_SUFFIX_GENERATE: (STATUS_SUFFIX_GENERATE, STATUS_SUFFIX_CONFIRMED, STATUS_SUFFIX_DONE),
    STATUS_SUFFIX_CONFIRMED: (STATUS_SUFFIX_DONE,),
}


def _transaction_to_dict(t):
    return {
        'transaction_id': t['TRANSACTION_ID'],
        'code': t['CODE'],
        'transaction_date': t['TRANSACTION_DATE'],
        'transaction_type': t['TRANSACTION_TYPE'],
        'amount': t['TOTAL_PRICE'],
        'share': t['SHARE'],
        'price': t['UNIT_PRICE'],
        'transaction_fee': t['TRANSACTION_FEE'],
        'fund_name': t['FUND_NAME'],
    }


@process_log
def get_fund_list(plan_id, module_id):
    """获取交易库中出现过的基金列表（按最近交易日期倒序）"""
    response = Response()
    try:
        funds = daoTransactionHistory.transaction_fund_summary_list(plan_id, module_id)
        data = []
        for fund in funds:
            fund_name = fund['FUND_NAME'] or ''
            if not fund_name:
                info = daoFundInfo.fund_info_select(fund['CODE'])
                if info and info[0].get('NAME'):
                    fund_name = info[0]['NAME']
            data.append({
                'code': fund['CODE'],
                'fund_name': fund_name,
                'latest_transaction_date': fund['LATEST_TRANSACTION_DATE'],
            })
        response.data = data
        response.success = True
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def get_fund_transactions(plan_id, module_id, code):
    """获取某支基金的历史交易（按交易日期、交易编号倒序）"""
    response = Response()
    try:
        transactions = daoTransactionHistory.transaction_history_select(plan_id, module_id, code)
        response.data = [_transaction_to_dict(t) for t in transactions]
        response.success = True
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def get_pending_transactions(plan_id, module_id):
    """获取全部未确认/未完成交易（x1 / x8）"""
    response = Response()
    try:
        transactions = daoTransactionHistory.transaction_history_select_pending(plan_id, module_id)
        response.data = [_transaction_to_dict(t) for t in transactions]
        response.success = True
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def get_transaction(plan_id, module_id, transaction_id):
    response = Response()
    try:
        transaction = daoTransactionHistory.transaction_history_select_id(plan_id, module_id, transaction_id)
        if len(transaction) == 1:
            response.data = _transaction_to_dict(transaction[0])
            response.success = True
        else:
            response.fail(404, '交易记录不存在')
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def update_transaction(plan_id, module_id, transaction_id, code, transaction_date, transaction_type, amount, share, price, transaction_fee):
    response = Response()
    try:
        records = daoTransactionHistory.transaction_history_select_id(plan_id, module_id, transaction_id)
        if len(records) != 1:
            response.fail(404, '交易记录不存在')
            return response
        current = records[0]
        current_code = str(current['CODE'])
        # 交易必须属于当前基金；不允许通过确认修改基金代码
        if code is not None and str(code) != current_code:
            response.fail(400, '基金代码与交易记录不一致')
            return response

        current_type = str(current['TRANSACTION_TYPE'])
        target_type = str(transaction_type) if transaction_type else current_type
        target_date = transaction_date if transaction_date else current['TRANSACTION_DATE']

        if (len(current_type) != 2
                or current_type[0] not in TRANSACTION_CATEGORIES
                or current_type[1] not in (STATUS_SUFFIX_GENERATE, STATUS_SUFFIX_CONFIRMED, STATUS_SUFFIX_DONE)):
            response.fail(400, f'当前交易类型不合法: {current_type}')
            return response
        if len(target_type) != 2 or target_type[0] != current_type[0] or target_type[1] not in (
                STATUS_SUFFIX_GENERATE, STATUS_SUFFIX_CONFIRMED, STATUS_SUFFIX_DONE):
            response.fail(400, '交易类别不可变，确认时只能修改状态')
            return response

        current_status = current_type[1]
        target_status = target_type[1]
        if current_status == STATUS_SUFFIX_DONE:
            response.fail(400, '已完成的交易不可修改')
            return response
        allowed_targets = ALLOWED_TRANSITIONS.get(current_status, ())
        if target_status not in allowed_targets:
            response.fail(400, f'不允许的交易状态迁移: {current_type} -> {target_type}')
            return response

        try:
            amount, share, price, transaction_fee = scriptTransactionHistory.prepare_transaction_fields(
                current_code, target_date, target_type, amount, share, price, transaction_fee
            )
        except (TypeError, ValueError) as e:
            response.fail(400, f'交易数值不合法: {e}')
            return response

        daoTransactionHistory.transaction_history_update(
            plan_id, module_id, transaction_id, target_type,
            amount, share, price, transaction_fee, transaction_date=target_date
        )
        response.success = True
        response.msg = '更新成功'
        response.data = {
            'transaction_id': current['TRANSACTION_ID'],
            'code': current_code,
            'transaction_date': target_date,
            'transaction_type': target_type,
            'amount': amount,
            'share': share,
            'price': price,
            'transaction_fee': transaction_fee,
            'fund_name': current['FUND_NAME']
        }
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def add_transaction(plan_id, module_id, code, transaction_date, transaction_type, amount, share, price, transaction_fee):
    response = Response()
    try:
        if str(transaction_type) not in ADD_ALLOWED_TYPES:
            response.fail(400, '新增交易类型必须为 x1（01/11/21/31/41）')
            return response
        transaction_id = scriptTransactionHistory.log_on(
            plan_id, module_id, code, transaction_date, str(transaction_type), amount, share, price, transaction_fee
        )
        response.data = {'transaction_id': transaction_id}
        response.success = True
        response.msg = '添加成功'
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def delete_transaction(plan_id, module_id, transaction_id):
    response = Response()
    try:
        records = daoTransactionHistory.transaction_history_select_id(plan_id, module_id, transaction_id)
        if len(records) != 1:
            response.fail(404, '交易记录不存在')
            return response
        daoTransactionHistory.transaction_history_delete(plan_id, module_id, transaction_id)
        response.success = True
        response.msg = '删除成功'
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response
