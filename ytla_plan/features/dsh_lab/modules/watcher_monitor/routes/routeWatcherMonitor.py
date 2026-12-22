# coding=utf-8

from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.dsh_lab.modules.watcher_monitor.process import processWatcherMonitor as monitor

dsh_lab_watcher_monitor_bp = Blueprint('dsh_lab_watcher_monitor', __name__)

API_PREFIX = '/dsh_lab/watcher_monitor'


def _handle_exception(exc):
    if isinstance(exc, monitor.WatcherMonitorValidationError):
        return jsonify({'success': False, 'message': str(exc)}), 400
    return jsonify({'success': False, 'message': str(exc)}), 500


@dsh_lab_watcher_monitor_bp.route(f'{API_PREFIX}/health', methods=['GET'])
def health_check():
    return jsonify({'success': True, 'status': 'ok', 'watcher_monitor': True})


@dsh_lab_watcher_monitor_bp.route(f'{API_PREFIX}/status', methods=['GET'])
@router_log
def watcher_status():
    try:
        raw_lines = request.args.get('log_lines')
        return jsonify(
            {'success': True, 'data': monitor.get_status(raw_lines)}
        ), 200
    except Exception as exc:
        return _handle_exception(exc)
