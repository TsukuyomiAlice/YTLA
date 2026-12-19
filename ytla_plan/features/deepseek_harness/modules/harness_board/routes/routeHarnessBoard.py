# coding=utf-8

from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.deepseek_harness.modules.harness_board.process import processHarnessBoard as board

deepseek_harness_harness_board_bp = Blueprint('deepseek_harness_harness_board', __name__)


def _json_payload():
    payload = request.get_json(silent=True)
    if payload is None:
        raise board.BoardValidationError('请求体必须是 JSON')
    return payload


def _handle_exception(exc):
    if isinstance(exc, board.BoardNotFoundError):
        return jsonify({'success': False, 'message': str(exc)}), 404
    if isinstance(exc, board.BoardValidationError):
        return jsonify({'success': False, 'message': str(exc)}), 400
    return jsonify({'success': False, 'message': str(exc)}), 500


@deepseek_harness_harness_board_bp.route('/harness_board/health', methods=['GET'])
def health_check():
    return jsonify({'success': True, 'status': 'ok', 'global_board': True})


@deepseek_harness_harness_board_bp.route('/harness_board/board', methods=['GET'])
@router_log
def get_board():
    try:
        return jsonify({'success': True, 'data': board.get_board()}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/items', methods=['POST'])
@router_log
def create_item():
    try:
        item = board.create_item(_json_payload())
        return jsonify({'success': True, 'data': {'item': item}}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/items/<int:item_id>', methods=['GET'])
@router_log
def get_item(item_id):
    try:
        return jsonify({'success': True, 'data': {'item': board.get_item(item_id)}}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/items/<int:item_id>', methods=['PATCH'])
@router_log
def update_item(item_id):
    try:
        item = board.update_item(item_id, _json_payload())
        return jsonify({'success': True, 'data': {'item': item}}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/items/<int:item_id>/move', methods=['POST'])
@router_log
def move_item(item_id):
    try:
        item = board.move_item(item_id, _json_payload())
        return jsonify({'success': True, 'data': {'item': item}}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/items/<int:item_id>/comments', methods=['POST'])
@router_log
def add_comment(item_id):
    try:
        result = board.add_comment(item_id, _json_payload())
        return jsonify({'success': True, 'data': result}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/agent/brief', methods=['GET'])
@router_log
def agent_brief():
    try:
        return jsonify({'success': True, 'data': board.get_agent_brief()}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/agent/events', methods=['GET'])
@router_log
def agent_events():
    try:
        result = board.get_events(
            request.args.get('after'),
            request.args.get('limit'),
        )
        return jsonify({'success': True, 'data': result}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/agent/respond', methods=['POST'])
@router_log
def agent_respond():
    try:
        result = board.agent_respond(_json_payload())
        return jsonify({'success': True, 'data': result}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/agent/idea', methods=['POST'])
@router_log
def agent_idea():
    try:
        item = board.agent_idea(_json_payload())
        return jsonify({'success': True, 'data': {'item': item}}), 200
    except Exception as exc:
        return _handle_exception(exc)


@deepseek_harness_harness_board_bp.route('/harness_board/agent/protocol', methods=['GET'])
@router_log
def agent_protocol():
    try:
        return jsonify({'success': True, 'data': board.get_protocol()}), 200
    except Exception as exc:
        return _handle_exception(exc)
