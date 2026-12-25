# coding=utf-8
from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.investment.modules.fund_info.process import processModuleFundInfo
from features.investment.modules.fund_info.script import scriptFundRefreshTask

investment_fund_info_bp = Blueprint('investment_fund_info', __name__)


@investment_fund_info_bp.record_once
def _recover_stale_refresh_tasks(state):
    """应用启动/蓝图注册时把上个进程遗留的 running 批量任务标记为中断。"""
    try:
        scriptFundRefreshTask.recover_stale_tasks()
    except Exception:
        pass


@investment_fund_info_bp.route('/fund_info/get', methods=['POST'])
@router_log
def get_fund_info():
    """获取基金基本信息"""
    data = request.json
    code = data.get('code')
    if not code:
        return jsonify({'success': False, 'message': '基金代码不能为空'}), 400
    res = processModuleFundInfo.get_fund_info(code)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_info_bp.route('/fund_info/history', methods=['POST'])
@router_log
def get_fund_history():
    """获取基金历史净值数据"""
    data = request.json
    code = data.get('code')
    if not code:
        return jsonify({'success': False, 'message': '基金代码不能为空'}), 400
    res = processModuleFundInfo.get_fund_history(code)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_info_bp.route('/fund_info/latest_price', methods=['POST'])
@router_log
def get_fund_latest_price():
    """获取基金最新净值"""
    data = request.json
    code = data.get('code')
    if not code:
        return jsonify({'success': False, 'message': '基金代码不能为空'}), 400
    res = processModuleFundInfo.get_fund_latest_price(code)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_info_bp.route('/fund_info/refresh', methods=['POST'])
@router_log
def refresh_fund():
    """按基金代码刷新净值（incremental 增量 / full 全量重拉）"""
    data = request.json or {}
    code = data.get('code')
    mode = data.get('mode', 'incremental')
    if not code:
        return jsonify({'success': False, 'message': '基金代码不能为空'}), 400
    res = processModuleFundInfo.refresh_fund(code, mode)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_info_bp.route('/fund_info/batch_refresh/start', methods=['POST'])
@router_log
def start_batch_refresh():
    """启动当前 Plan 下全部交易基金的批量净值更新任务"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    if not plan_id:
        return jsonify({'success': False, 'message': 'plan_id 不能为空'}), 400
    res = processModuleFundInfo.start_batch_refresh(plan_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_info_bp.route('/fund_info/batch_refresh/status', methods=['POST'])
@router_log
def get_batch_refresh_status():
    """获取当前 Plan 最近一个未确认的批量更新任务状态"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    if not plan_id:
        return jsonify({'success': False, 'message': 'plan_id 不能为空'}), 400
    res = processModuleFundInfo.get_batch_refresh_status(plan_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_info_bp.route('/fund_info/batch_refresh/ack', methods=['POST'])
@router_log
def ack_batch_refresh():
    """确认并隐藏批量更新任务结果"""
    data = request.json or {}
    task_id = data.get('task_id')
    if not task_id:
        return jsonify({'success': False, 'message': 'task_id 不能为空'}), 400
    res = processModuleFundInfo.ack_batch_refresh(task_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code
