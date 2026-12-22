# coding=utf-8
from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.investment.modules.transaction_management.process import processModuleTransactionManagement

investment_transaction_management_bp = Blueprint('investment_transaction_management', __name__)


@investment_transaction_management_bp.route('/transaction_management/funds', methods=['POST'])
@router_log
def get_fund_list():
    """获取交易库基金列表"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    if not plan_id or not module_id:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleTransactionManagement.get_fund_list(plan_id, module_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_transaction_management_bp.route('/transaction_management/transactions', methods=['POST'])
@router_log
def get_fund_transactions():
    """获取某支基金的历史交易"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    code = data.get('code')
    if not plan_id or not module_id or not code:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleTransactionManagement.get_fund_transactions(plan_id, module_id, code)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_transaction_management_bp.route('/transaction_management/pending', methods=['POST'])
@router_log
def get_pending_transactions():
    """获取全部待确认/待完成交易"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    if not plan_id or not module_id:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleTransactionManagement.get_pending_transactions(plan_id, module_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_transaction_management_bp.route('/transaction_management/transaction', methods=['POST'])
@router_log
def get_transaction():
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    transaction_id = data.get('transaction_id')
    if not plan_id or not module_id or not transaction_id:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleTransactionManagement.get_transaction(plan_id, module_id, transaction_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_transaction_management_bp.route('/transaction_management/add', methods=['POST'])
@router_log
def add_transaction():
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    code = data.get('code')
    transaction_date = data.get('transaction_date')
    transaction_type = data.get('transaction_type')
    amount = data.get('amount', 0)
    share = data.get('share', 0)
    price = data.get('price', 0)
    transaction_fee = data.get('transaction_fee', 0)

    if not plan_id or not module_id or not code or not transaction_date or not transaction_type:
        return jsonify({'success': False, 'message': '必要参数不能为空'}), 400

    res = processModuleTransactionManagement.add_transaction(
        plan_id, module_id, code, transaction_date, transaction_type, amount, share, price, transaction_fee
    )
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_transaction_management_bp.route('/transaction_management/update', methods=['POST'])
@router_log
def update_transaction():
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    transaction_id = data.get('transaction_id')
    code = data.get('code')
    transaction_date = data.get('transaction_date')
    transaction_type = data.get('transaction_type')
    amount = data.get('amount', 0)
    share = data.get('share', 0)
    price = data.get('price', 0)
    transaction_fee = data.get('transaction_fee', 0)

    if not plan_id or not module_id or not transaction_id:
        return jsonify({'success': False, 'message': '必要参数不能为空'}), 400

    res = processModuleTransactionManagement.update_transaction(
        plan_id, module_id, transaction_id, code, transaction_date, transaction_type,
        amount, share, price, transaction_fee
    )
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code


@investment_transaction_management_bp.route('/transaction_management/delete', methods=['POST'])
@router_log
def delete_transaction():
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    transaction_id = data.get('transaction_id')
    if not plan_id or not module_id or not transaction_id:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleTransactionManagement.delete_transaction(plan_id, module_id, transaction_id)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code
