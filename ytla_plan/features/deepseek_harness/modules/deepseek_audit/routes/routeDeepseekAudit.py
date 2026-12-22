# coding=utf-8

from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.deepseek_harness.modules.deepseek_audit.process import (
    processDeepseekAudit as audit,
)
from features.deepseek_harness.modules.deepseek_audit.process import (
    processAuditPricing as pricing,
)

deepseek_harness_deepseek_audit_bp = Blueprint(
    'deepseek_harness_deepseek_audit', __name__
)

API_PREFIX = '/deepseek_audit'


def _handle_exception(exc):
    if isinstance(exc, audit.AuditNotFoundError):
        return jsonify({'success': False, 'message': str(exc)}), 404
    if isinstance(exc, audit.AuditValidationError):
        return jsonify({'success': False, 'message': str(exc)}), 400
    return jsonify({'success': False, 'message': str(exc)}), 500


@deepseek_harness_deepseek_audit_bp.route(f'{API_PREFIX}/health', methods=['GET'])
def health_check():
    return jsonify({'success': True, 'status': 'ok', 'deepseek_audit': True})


@deepseek_harness_deepseek_audit_bp.route(f'{API_PREFIX}/overview', methods=['GET'])
@router_log
def audit_overview():
    try:
        sync_flag = str(request.args.get('sync') or '').strip().lower() in (
            '1', 'true', 'yes', 'on'
        )
        if sync_flag:
            data = audit.sync_and_get_overview()
        else:
            data = audit.get_overview()
        return jsonify({'success': True, 'data': data}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_deepseek_audit_bp.route(f'{API_PREFIX}/runs', methods=['GET'])
@router_log
def audit_runs():
    try:
        params = request.args.to_dict(flat=True)
        data = audit.list_runs(params)
        return jsonify({'success': True, 'data': data}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_deepseek_audit_bp.route(f'{API_PREFIX}/runs/<run_id>', methods=['GET'])
@router_log
def audit_run_detail(run_id):
    try:
        data = audit.get_run(run_id)
        return jsonify({'success': True, 'data': data}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_deepseek_audit_bp.route(f'{API_PREFIX}/sessions/sync', methods=['POST'])
@router_log
def audit_sync_sessions():
    try:
        payload = request.get_json(silent=True) or {}
        force = payload.get('force', False)
        if not isinstance(force, bool):
            raise audit.AuditValidationError('force 必须是布尔值')
        data = audit.sync_sessions(force=force)
        return jsonify({'success': True, 'data': data}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_deepseek_audit_bp.route(f'{API_PREFIX}/pricing', methods=['GET'])
@router_log
def audit_pricing():
    try:
        data = pricing.public_pricing_summary()
        return jsonify({'success': True, 'data': data}), 200
    except Exception as exc:
        return _handle_exception(exc)
