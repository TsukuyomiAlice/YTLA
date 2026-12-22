# coding=utf-8
from core.classic.frame._type.func.loggerConfig import process_log
from core.classic.frame.router.instance.instanceProcessToRoutes import Response
from core.classic.modules.module.dao import daoModules
from ...fund_info.dao import daoFundHistory, daoFundInfo
from ...transaction_management.dao import daoTransactionHistory
from . import processTransactionMatchGroup


SOURCE_MODULE_TYPE = 'investment'
SOURCE_MODULE_SUB_TYPE = 'transaction_management'


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _get_valid_source_module(plan_id, source_module_id):
    """校验数据源模块属于当前 Plan、类型正确且处于启用状态。

    返回 (module_dict, error_message)。
    """
    plan_id_int = _parse_int(plan_id)
    source_id_int = _parse_int(source_module_id)
    if plan_id_int is None or source_id_int is None:
        return None, '数据源模块参数不合法'
    modules = daoModules.get_modules(plan_id=plan_id_int)
    for module in modules:
        if _parse_int(module.get('module_id')) != source_id_int:
            continue
        if _parse_int(module.get('belong_plan_id')) != plan_id_int:
            return None, '所选数据源模块不存在或不属于当前 Plan'
        if module.get('module_type') != SOURCE_MODULE_TYPE or module.get('module_sub_type') != SOURCE_MODULE_SUB_TYPE:
            return None, '所选数据源不是 transaction_management 模块'
        if str(module.get('delete_flag', '0')) != '0':
            return None, '所选数据源模块已被删除'
        if str(module.get('active_flag', '0')) != '1':
            return None, '所选数据源模块已停用，请重新选择数据源'
        return module, ''
    return None, '所选数据源模块不存在或不属于当前 Plan'


def _continuous_to_dict(continuous_history):
    return {
        'buy_side': continuous_history[0],
        'sell_side': continuous_history[1],
        'fund_days': continuous_history[2],
        'buy_side_grades': continuous_history[3],
        'sell_side_grades': continuous_history[4],
        'latest_flows': continuous_history[5],
    }


def _transaction_to_dict(row):
    """将交易记录行转换为前端使用的原始交易字段。"""
    return {
        'transaction_id': row.get('TRANSACTION_ID'),
        'code': row.get('CODE') or '',
        'transaction_date': row.get('TRANSACTION_DATE') or '',
        'transaction_type': str(row.get('TRANSACTION_TYPE') or ''),
        'amount': row.get('TOTAL_PRICE') or 0,
        'share': row.get('SHARE') or 0,
        'price': row.get('UNIT_PRICE') or 0,
        'transaction_fee': row.get('TRANSACTION_FEE') or 0,
        'fund_name': row.get('FUND_NAME') or '',
    }


def _build_empty_source_analysis(code, source_status, source_message):
    """数据源交易库不存在/为空时返回可展示的空分析结果。"""
    brief = processTransactionMatchGroup.InstanceForBrief(code)
    info = daoFundInfo.fund_info_select(code)
    ratio = 1
    if info:
        brief.fund_name = info[0].get('NAME') or ''
        ratio = info[0].get('RATIO') or 1
    latest_price_rows = daoFundHistory.fund_history_select_latest_price(code)
    if len(latest_price_rows) > 0:
        brief.latest_price = round(latest_price_rows[0]['CURRENT_PRICE'] * ratio, 4)
    continuous_history = processTransactionMatchGroup.analyze_continuous_history(code)
    return {
        'brief': brief.to_dict(),
        'match_list': [],
        'profit_list': [],
        'transactions': [],
        'continuous_history': _continuous_to_dict(continuous_history),
        'source_status': source_status,
        'source_message': source_message,
    }


@process_log
def get_data_sources(plan_id):
    """获取当前 Plan 下可用的 transaction_management 数据源列表。"""
    response = Response()
    try:
        plan_id_int = _parse_int(plan_id)
        if plan_id_int is None:
            response.fail(400, 'plan_id 不合法')
            return response
        modules = daoModules.get_modules(plan_id=plan_id_int)
        data = []
        for module in modules:
            if _parse_int(module.get('belong_plan_id')) != plan_id_int:
                continue
            if (module.get('module_type') != SOURCE_MODULE_TYPE
                    or module.get('module_sub_type') != SOURCE_MODULE_SUB_TYPE):
                continue
            if str(module.get('delete_flag', '0')) != '0':
                continue
            if str(module.get('active_flag', '0')) != '1':
                continue
            module_id = module.get('module_id')
            try:
                stats = daoTransactionHistory.transaction_fund_summary_list(
                    plan_id_int, module_id, ensure_table=False
                )
            except Exception:
                stats = []
            latest_date = ''
            for row in stats:
                row_date = row.get('LATEST_TRANSACTION_DATE') or ''
                if row_date > latest_date:
                    latest_date = row_date
            data.append({
                'module_id': module_id,
                'name': module.get('name') or '',
                'description': module.get('description') or '',
                'fund_count': len(stats),
                'latest_transaction_date': latest_date,
                'db_exists': daoTransactionHistory.transaction_db_exists(plan_id_int, module_id),
            })
        data.sort(key=lambda item: _parse_int(item['module_id']) or 0)
        response.data = data
        response.success = True
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response


@process_log
def get_source_funds(plan_id, source_module_id):
    """获取指定数据源交易库中出现过的基金（只读，不创建空库）。"""
    response = Response()
    try:
        module, error = _get_valid_source_module(plan_id, source_module_id)
        if error:
            response.fail(400, error)
            return response
        plan_id_int = _parse_int(plan_id)
        funds = daoTransactionHistory.transaction_fund_summary_list(
            plan_id_int, _parse_int(source_module_id), ensure_table=False
        )
        data = []
        for fund in funds:
            fund_name = fund.get('FUND_NAME') or ''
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
def get_transaction_analysis(plan_id, module_id, code, source_module_id=None):
    """获取基金交易分析数据

    Args:
        plan_id: 计划ID
        module_id: 当前分析模块ID（兼容保留）
        code: 基金代码
        source_module_id: 数据源 transaction_management 模块ID

    Returns:
        Response: 包含基金交易分析数据
    """
    response = Response()
    try:
        module, error = _get_valid_source_module(plan_id, source_module_id)
        if error:
            response.fail(400, error)
            return response
        plan_id_int = _parse_int(plan_id)
        source_module_id_int = _parse_int(source_module_id)

        # 只读分析：目标交易库不存在、缺少交易表或为空时给出空状态，不主动创建空库
        if not daoTransactionHistory.transaction_db_exists(plan_id_int, source_module_id_int):
            response.data = _build_empty_source_analysis(
                code, 'missing', '数据源交易库不存在，请先在 transaction_management 中创建并录入交易'
            )
            response.success = True
            return response
        connector = daoTransactionHistory.DBConnector(plan_id_int, source_module_id_int, ensure_table=False)
        if not connector.table_exists():
            response.data = _build_empty_source_analysis(
                code, 'missing', '数据源交易库尚未初始化或缺少交易表'
            )
            response.success = True
            return response
        if daoTransactionHistory.transaction_history_count(
                plan_id_int, source_module_id_int, ensure_table=False) == 0:
            response.data = _build_empty_source_analysis(
                code, 'empty', '数据源交易库为空，请先在 transaction_management 中添加交易记录'
            )
            response.success = True
            return response

        brief, match_list_sorted, profit_list = processTransactionMatchGroup.analyze_transaction_match_group(
            plan_id_int, source_module_id_int, code, ensure_table=False
        )
        continuous_history = processTransactionMatchGroup.analyze_continuous_history(code)
        raw_transactions = [
            _transaction_to_dict(row)
            for row in daoTransactionHistory.transaction_history_select(
                plan_id_int, source_module_id_int, code, ensure_table=False
            )
        ]
        raw_transactions.sort(
            key=lambda item: (item.get('transaction_date') or '', item.get('transaction_id') or 0)
        )

        # 构建返回数据
        data = {
            'brief': brief.to_dict(),
            'match_list': [],
            'profit_list': [],
            'transactions': raw_transactions,
            'continuous_history': _continuous_to_dict(continuous_history),
            'source_status': 'ok',
            'source_message': '',
        }

        # 转换match_list
        for transaction_list in match_list_sorted:
            match_group = []
            for ins in transaction_list:
                match_group.append(ins.to_dict())
            data['match_list'].append(match_group)

        # 转换profit_list
        for profit in profit_list:
            data['profit_list'].append(profit.to_dict())

        response.data = data
        response.success = True
    except Exception as e:
        response.success = False
        response.msg = str(e)
    return response
