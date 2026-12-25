# coding=utf-8

from flask import Blueprint, jsonify, request

from core.classic.frame._type.func.loggerConfig import router_log
from ..process import processKanbanBoard as board
from ..process import processKanbanTransfer as transfer

agile_kanban_bp = Blueprint('agile_kanban', __name__)

API_PREFIX = '/agile/kanban'


def _json_payload():
    payload = request.get_json(silent=True)
    if payload is None:
        raise board.KanbanValidationError('请求体必须是 JSON')
    return payload


def _handle_exception(exc):
    if isinstance(exc, board.KanbanNotFoundError):
        return jsonify({'success': False, 'message': str(exc)}), 404
    if isinstance(exc, board.KanbanConflictError):
        return jsonify({'success': False, 'message': str(exc)}), 409
    if isinstance(exc, (board.KanbanValidationError, transfer.KanbanTransferError)):
        return jsonify({'success': False, 'message': str(exc)}), 400
    return jsonify({'success': False, 'message': str(exc)}), 500


def _body_context(payload):
    if not isinstance(payload, dict):
        raise board.KanbanValidationError('请求体必须是 JSON 对象')
    return payload.get('plan_id'), payload.get('module_id')


@agile_kanban_bp.route(f'{API_PREFIX}/health', methods=['GET'])
def health_check():
    return jsonify({
        'success': True,
        'status': 'ok',
        'module': 'agile/kanban',
        'multi_board': True,
    })


@agile_kanban_bp.route(f'{API_PREFIX}/options', methods=['GET'])
@router_log
def get_options():
    try:
        refresh = request.args.get('refresh') in ('1', 'true', 'TRUE')
        return jsonify({'success': True, 'data': board.get_options(refresh=refresh)}), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/boards', methods=['GET'])
@router_log
def list_boards():
    try:
        return jsonify({
            'success': True,
            'data': board.list_boards(
                source_kind=request.args.get('source_kind'),
                source_board_id=request.args.get('source_board_id'),
                plan_id=request.args.get('plan_id'),
                module_id=request.args.get('module_id'),
            ),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/transfer_targets', methods=['GET'])
@router_log
def transfer_targets():
    try:
        return jsonify({
            'success': True,
            'data': board.list_boards(
                source_kind=request.args.get('source_kind'),
                source_board_id=request.args.get('source_board_id'),
                plan_id=request.args.get('plan_id'),
                module_id=request.args.get('module_id'),
            ),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/board', methods=['POST'])
@router_log
def get_board():
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': board.get_board_data(plan_id, module_id),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/init', methods=['POST'])
@router_log
def initialize_board():
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': board.initialize_board(plan_id, module_id, payload),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/settings', methods=['PATCH', 'POST'])
@router_log
def update_settings():
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': board.update_board_settings(plan_id, module_id, payload),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


# ---------------------------------------------------------------------------
# AI providers / agents settings
# ---------------------------------------------------------------------------

@agile_kanban_bp.route(f'{API_PREFIX}/ai_providers', methods=['GET', 'POST'])
@router_log
def ai_providers():
    try:
        if request.method == 'GET':
            return jsonify({
                'success': True,
                'data': board.list_providers(
                    request.args.get('plan_id'), request.args.get('module_id')
                ),
            }), 200
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': {'provider': board.create_provider(plan_id, module_id, payload)},
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/ai_providers/<int:provider_id>', methods=['PATCH', 'DELETE'])
@router_log
def ai_provider_detail(provider_id):
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        if request.method == 'DELETE':
            result = board.delete_provider(plan_id, module_id, provider_id)
        else:
            result = {
                'provider': board.update_provider(
                    plan_id, module_id, provider_id, payload
                )
            }
        return jsonify({'success': True, 'data': result}), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/ai_agents', methods=['GET', 'POST'])
@router_log
def ai_agents():
    try:
        if request.method == 'GET':
            return jsonify({
                'success': True,
                'data': board.list_agents(
                    request.args.get('plan_id'), request.args.get('module_id')
                ),
            }), 200
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': {'agent': board.create_agent(plan_id, module_id, payload)},
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/ai_agents/<int:agent_id>', methods=['PATCH', 'DELETE'])
@router_log
def ai_agent_detail(agent_id):
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        if request.method == 'DELETE':
            result = board.delete_agent(plan_id, module_id, agent_id)
        else:
            result = {
                'agent': board.update_agent(plan_id, module_id, agent_id, payload)
            }
        return jsonify({'success': True, 'data': result}), 200
    except Exception as exc:
        return _handle_exception(exc)


# ---------------------------------------------------------------------------
# Items / comments / events
# ---------------------------------------------------------------------------

@agile_kanban_bp.route(f'{API_PREFIX}/items', methods=['POST'])
@router_log
def create_item():
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': {'item': board.create_item(plan_id, module_id, payload)},
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/items/<int:item_id>', methods=['GET', 'PATCH'])
@router_log
def item_detail(item_id):
    try:
        if request.method == 'GET':
            result = board.get_item(
                request.args.get('plan_id'), request.args.get('module_id'), item_id
            )
            return jsonify({'success': True, 'data': {'item': result}}), 200
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': {'item': board.update_item(plan_id, module_id, item_id, payload)},
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/items/<int:item_id>/move', methods=['POST'])
@router_log
def move_item(item_id):
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': {'item': board.move_item(plan_id, module_id, item_id, payload)},
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/items/<int:item_id>/comments', methods=['POST'])
@router_log
def add_comment(item_id):
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': board.add_comment(plan_id, module_id, item_id, payload),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/events', methods=['GET'])
@router_log
def get_events():
    try:
        return jsonify({
            'success': True,
            'data': board.get_events(
                request.args.get('plan_id'),
                request.args.get('module_id'),
                request.args.get('after'),
                request.args.get('limit'),
            ),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


# ---------------------------------------------------------------------------
# Agent collaboration API
# ---------------------------------------------------------------------------

@agile_kanban_bp.route(f'{API_PREFIX}/agent/brief', methods=['GET'])
@router_log
def agent_brief():
    try:
        return jsonify({
            'success': True,
            'data': board.get_agent_brief(
                request.args.get('plan_id'),
                request.args.get('module_id'),
                request.args.get('agent_identity'),
            ),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/agent/events', methods=['GET'])
@router_log
def agent_events():
    try:
        return jsonify({
            'success': True,
            'data': board.get_agent_events(
                request.args.get('plan_id'),
                request.args.get('module_id'),
                request.args.get('after'),
                request.args.get('limit'),
                request.args.get('agent_identity'),
            ),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/agent/respond', methods=['POST'])
@router_log
def agent_respond():
    try:
        return jsonify({
            'success': True,
            'data': board.agent_respond(_json_payload()),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/agent/idea', methods=['POST'])
@router_log
def agent_idea():
    try:
        return jsonify({
            'success': True,
            'data': {'item': board.agent_idea(_json_payload())},
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/agent/comment', methods=['POST'])
@router_log
def agent_comment():
    try:
        return jsonify({
            'success': True,
            'data': board.agent_comment(_json_payload()),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/agent/move', methods=['POST'])
@router_log
def agent_move():
    try:
        return jsonify({
            'success': True,
            'data': {'item': board.agent_move(_json_payload())},
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/agent/claim', methods=['POST'])
@router_log
def agent_claim():
    try:
        payload = _json_payload()
        plan_id, module_id = _body_context(payload)
        return jsonify({
            'success': True,
            'data': board.claim_event(plan_id, module_id, payload),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


# ---------------------------------------------------------------------------
# Cross-board transfer
# ---------------------------------------------------------------------------

@agile_kanban_bp.route(f'{API_PREFIX}/transfer', methods=['POST'])
@router_log
def transfer_items():
    try:
        return jsonify({
            'success': True,
            'data': transfer.transfer_items(_json_payload()),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)


@agile_kanban_bp.route(f'{API_PREFIX}/transfers', methods=['GET'])
@router_log
def list_transfers():
    try:
        return jsonify({
            'success': True,
            'data': transfer.list_transfers(
                plan_id=request.args.get('plan_id'),
                module_id=request.args.get('module_id'),
                board_kind=request.args.get('board_kind'),
                board_id=request.args.get('board_id'),
                limit=request.args.get('limit'),
            ),
        }), 200
    except Exception as exc:
        return _handle_exception(exc)
