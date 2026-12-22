# coding=utf-8
from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.investment.modules.fund_transaction.process import processModuleFundTransaction

investment_fund_transaction_bp = Blueprint('investment_fund_transaction', __name__)


@investment_fund_transaction_bp.route('/fund_transaction/data_sources', methods=['POST'])
@router_log
def get_data_sources():
    """获取当前 Plan 下可用的 transaction_management 数据源"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    if not plan_id:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleFundTransaction.get_data_sources(plan_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_transaction_bp.route('/fund_transaction/source_funds', methods=['POST'])
@router_log
def get_source_funds():
    """获取指定数据源交易库中出现过的基金列表"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    source_module_id = data.get('source_module_id')
    if not plan_id or not source_module_id:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleFundTransaction.get_source_funds(plan_id, source_module_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_fund_transaction_bp.route('/fund_transaction/analysis', methods=['POST'])
@router_log
def get_transaction_analysis():
    """获取基金交易分析数据"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    code = data.get('code')
    source_module_id = data.get('source_module_id')
    if not plan_id or not module_id or not code or not source_module_id:
        return jsonify({'success': False, 'message': '参数不完整（缺少当前模块或数据源模块）'}), 400
    res = processModuleFundTransaction.get_transaction_analysis(plan_id, module_id, code, source_module_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code
