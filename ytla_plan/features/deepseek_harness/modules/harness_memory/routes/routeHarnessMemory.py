# coding=utf-8

from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.deepseek_harness.modules.harness_memory.process import processHarnessMemory as memory

deepseek_harness_harness_memory_bp = Blueprint('deepseek_harness_harness_memory', __name__)


def _handle_exception(exc):
    if isinstance(exc, memory.MemoryNotFoundError):
        return jsonify({'success': False, 'message': str(exc)}), 404
    if isinstance(exc, memory.MemoryValidationError):
        return jsonify({'success': False, 'message': str(exc)}), 400
    return jsonify({'success': False, 'message': str(exc)}), 500


@deepseek_harness_harness_memory_bp.route('/harness_memory/health', methods=['GET'])
def health_check():
    return jsonify({'success': True, 'status': 'ok'})


@deepseek_harness_harness_memory_bp.route('/harness_memory/handoff', methods=['GET'])
@router_log
def get_handoff():
    try:
        return jsonify({'success': True, 'data': memory.get_handoff()}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_memory_bp.route('/harness_memory/handoff', methods=['PUT'])
@router_log
def save_handoff():
    try:
        return jsonify({'success': True, 'data': memory.save_handoff(request.get_json(silent=True))}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_memory_bp.route('/harness_memory/history', methods=['GET'])
@router_log
def list_history():
    try:
        return jsonify({'success': True, 'data': memory.list_history()}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_memory_bp.route('/harness_memory/history/<name>', methods=['GET'])
@router_log
def get_history(name):
    try:
        return jsonify({'success': True, 'data': memory.get_history(name)}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_memory_bp.route('/harness_memory/protocol', methods=['GET'])
@router_log
def get_protocol():
    try:
        return jsonify({'success': True, 'data': memory.get_protocol()}), 200
    except Exception as exc:
        return _handle_exception(exc)
