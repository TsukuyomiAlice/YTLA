# coding=utf-8
from core.classic.frame._type.func.loggerConfig import process_log
from core.classic.frame.router.instance.instanceProcessToRoutes import Response
from ..dao import daoFundInfo, daoFundHistory
from ..script import scriptFundInfo, scriptFundHistory


def _fetch_missing_fund_info(code):
    """为 fund.db 中不存在的基金触发抓取，返回 (ok, message)。"""
    try:
        name = scriptFundInfo.get_name(code)
    except Exception as e:
        return False, f'基金不存在或获取基金信息失败: {e}'
    if not name or name == 'error':
        return False, '基金不存在或获取基金信息失败'
    if len(daoFundInfo.fund_info_select(code)) != 1:
        return False, '基金信息未找到'
    return True, ''


def _fetch_missing_history(code):
    """触发历史净值抓取，返回 (ok, message)。"""
    try:
        scriptFundHistory.get_history(code)
    except Exception as e:
        return False, f'获取基金历史净值失败: {e}'
    return True, ''


@process_log
def get_fund_info(code):
    """获取基金基本信息

    Args:
        code: 基金代码

    Returns:
        Response: 包含基金信息的响应
    """
    response = Response()
    try:
        db_res = daoFundInfo.fund_info_select(code)
        if len(db_res) != 1:
            # 库中不存在时，复用已有抓取逻辑补全基金名称与历史净值
            ok, msg = _fetch_missing_fund_info(code)
            if not ok:
                response.fail(404, msg)
                return response
            db_res = daoFundInfo.fund_info_select(code)
        if len(db_res) == 1 and len(daoFundHistory.get_fund_history_full_list(code)) == 0:
            ok, msg = _fetch_missing_history(code)
            if not ok:
                response.fail(502, msg)
                return response
        if len(db_res) == 1:
            fund_info = {
                'code': db_res[0]['CODE'],
                'name': db_res[0]['NAME'],
                'fund_type': db_res[0]['FUND_TYPE'],
                'ratio': db_res[0]['RATIO'],
                'share_accuracy': db_res[0]['SHARE_ACCURACY'],
                'fee_free_limit': db_res[0]['FEE_FREE_LIMIT'],
            }
            # 获取最新净值
            latest_price_res = daoFundHistory.fund_history_select_latest_price(code)
            if len(latest_price_res) > 0:
                fund_info['latest_price'] = latest_price_res[0]['CURRENT_PRICE']
            else:
                fund_info['latest_price'] = 0
            response.data = fund_info
            response.success = True
        else:
            response.fail(404, '基金信息未找到')
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def get_fund_history(code):
    """获取基金历史净值数据

    Args:
        code: 基金代码

    Returns:
        Response: 包含历史净值数据的响应
    """
    response = Response()
    try:
        db_res = daoFundHistory.get_fund_history_full_list(code)
        if len(db_res) == 0:
            # 基金不存在时先补全基金信息；存在但无历史时触发净值抓取
            if len(daoFundInfo.fund_info_select(code)) != 1:
                ok, msg = _fetch_missing_fund_info(code)
                if not ok:
                    response.fail(404, msg)
                    return response
            ok, msg = _fetch_missing_history(code)
            if not ok:
                response.fail(502, msg)
                return response
            db_res = daoFundHistory.get_fund_history_full_list(code)
        history_list = []
        for row in db_res:
            history_item = {
                'transaction_date': row['TRANSACTION_DATE'],
                'current_price': row['CURRENT_PRICE'],
                'origin_price': row['ORIGIN_PRICE'],
                'fluctuation': row['FLUCTUATION'],
                'share_change_ratio': row['SHARE_CHANGE_RATIO'],
                'share_change_note': row['SHARE_CHANGE_NOTE']
            }
            history_list.append(history_item)
        response.data = history_list
        response.success = True
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def get_fund_latest_price(code):
    """获取基金最新净值

    Args:
        code: 基金代码

    Returns:
        Response: 包含最新净值的响应
    """
    response = Response()
    try:
        db_res = daoFundHistory.fund_history_select_latest_price(code)
        if len(db_res) > 0:
            response.data = {
                'latest_price': db_res[0]['CURRENT_PRICE'],
                'origin_price': db_res[0]['ORIGIN_PRICE']
            }
        else:
            response.data = {
                'latest_price': 0,
                'origin_price': 0
            }
        response.success = True
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response
