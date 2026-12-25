# coding=utf-8
from core.classic.frame._type.func.loggerConfig import process_log
from core.classic.frame.router.instance.instanceProcessToRoutes import Response
from ..dao import daoFundInfo, daoFundHistory
from ..script import scriptFundInfo, scriptFundHistory, scriptFundRefreshTask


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


def _latest_history_summary(code):
    """读取某只基金最新净值日期与最新净值。"""
    latest_date_rows = daoFundHistory.fund_history_select_latest_date(code)
    latest_date = latest_date_rows[0]['TRANSACTION_DATE'] if latest_date_rows else ''
    latest_price_rows = daoFundHistory.fund_history_select_latest_price(code)
    latest_price = latest_price_rows[0]['CURRENT_PRICE'] if latest_price_rows else 0
    return latest_date, latest_price


@process_log
def refresh_fund(code, mode='incremental'):
    """按基金代码刷新净值。

    mode='incremental'：沿用 get_history 做增量更新（基金信息缺失时先抓取名称）；
    mode='full'：重新拉取全部历史并在单事务中替换旧历史。
    """
    response = Response()
    try:
        code = str(code or '').strip()
        if not code:
            response.fail(400, '基金代码不能为空')
            return response
        mode = str(mode or 'incremental').strip()
        if mode not in ('incremental', 'full'):
            response.fail(400, '不支持的刷新模式')
            return response
        if mode == 'incremental':
            if len(daoFundInfo.fund_info_select(code)) != 1:
                ok, msg = _fetch_missing_fund_info(code)
                if not ok:
                    response.fail(404, msg)
                    return response
            try:
                updated_count = scriptFundHistory.get_history(code)
            except Exception as e:
                response.fail(502, f'获取基金历史净值失败: {e}')
                return response
        else:
            try:
                updated_count = scriptFundHistory.refresh_full_history(code)
            except Exception as e:
                response.fail(502, f'重新拉取基金历史净值失败: {e}')
                return response
        latest_date, latest_price = _latest_history_summary(code)
        response.data = {
            'code': code,
            'mode': mode,
            'updated_count': updated_count,
            'latest_date': latest_date,
            'latest_price': latest_price,
        }
        response.success = True
        response.msg = '刷新成功'
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def start_batch_refresh(plan_id):
    """启动当前 Plan 下全部交易基金的批量净值更新任务。"""
    response = Response()
    try:
        task, code, msg = scriptFundRefreshTask.start_batch_task(plan_id)
        if code != 200:
            response.fail(code, msg)
            return response
        response.data = task
        response.success = True
    except ValueError as e:
        response.fail(400, str(e))
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def get_batch_refresh_status(plan_id):
    """获取当前 Plan 最近一个未确认的批量更新任务状态。"""
    response = Response()
    try:
        response.data = scriptFundRefreshTask.get_latest_status(plan_id)
        response.success = True
    except ValueError as e:
        response.fail(400, str(e))
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def ack_batch_refresh(task_id):
    """确认并隐藏批量更新任务结果。"""
    response = Response()
    try:
        task, code, msg = scriptFundRefreshTask.acknowledge_task(task_id)
        if code != 200:
            response.fail(code, msg)
            return response
        response.data = task
        response.success = True
    except ValueError as e:
        response.fail(400, str(e))
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response
