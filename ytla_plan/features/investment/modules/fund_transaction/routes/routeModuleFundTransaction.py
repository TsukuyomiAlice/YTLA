# coding=utf-8
from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.investment.modules.fund_transaction.process import processModuleFundTransaction

investment_fund_transaction_bp = Blueprint('investment_fund_transaction', __name__)


@investment_fund_transaction_bp.route('/fund_transaction/analysis', methods=['POST'])
@router_log
def get_transaction_analysis():
    """获取基金交易分析数据"""
    data = request.json or {}
    plan_id = data.get('plan_id')
    module_id = data.get('module_id')
    code = data.get('code')
    if not plan_id or not module_id or not code:
        return jsonify({'success': False, 'message': '参数不完整'}), 400
    res = processModuleFundTransaction.get_transaction_analysis(plan_id, module_id, code)
    return jsonify({'success': res.success, 'data': res.data, 'message': res.msg}), res.code
