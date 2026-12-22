# coding=utf-8

from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.dsh_lab.modules.idea_incubator.process import processIdeaIncubator as ideas

dsh_lab_idea_incubator_bp = Blueprint('dsh_lab_idea_incubator', __name__)

API_PREFIX = '/dsh_lab/idea_incubator'


def _json_payload():
    payload = request.get_json(silent=True)
    if payload is None:
        raise ideas.IdeaIncubatorValidationError('请求体必须是 JSON')
    return payload


def _handle_exception(exc):
    if isinstance(exc, ideas.IdeaIncubatorNotFoundError):
        return jsonify({'success': False, 'message': str(exc)}), 404
    if isinstance(exc, ideas.IdeaIncubatorValidationError):
        return jsonify({'success': False, 'message': str(exc)}), 400
    if isinstance(exc, ideas.IdeaIncubatorBoardError):
        return jsonify({'success': False, 'message': str(exc)}), 502
    return jsonify({'success': False, 'message': str(exc)}), 500


@dsh_lab_idea_incubator_bp.route(f'{API_PREFIX}/health', methods=['GET'])
def health_check():
    return jsonify({'success': True, 'status': 'ok', 'idea_incubator': True})


@dsh_lab_idea_incubator_bp.route(f'{API_PREFIX}/ideas', methods=['GET'])
@router_log
def list_ideas():
    try:
        return jsonify({'success': True, 'data': ideas.list_ideas()}), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_idea_incubator_bp.route(f'{API_PREFIX}/ideas', methods=['POST'])
@router_log
def create_idea():
    try:
        return jsonify({'success': True, 'data': ideas.create_idea(_json_payload())}), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_idea_incubator_bp.route(f'{API_PREFIX}/ideas/import_board', methods=['POST'])
@router_log
def import_board_ideas():
    try:
        payload = request.get_json(silent=True)
        if payload is None:
            payload = {}
        return jsonify({'success': True, 'data': ideas.import_board_ideas(payload)}), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_idea_incubator_bp.route(f'{API_PREFIX}/ideas/<int:idea_id>', methods=['GET'])
@router_log
def get_idea(idea_id):
    try:
        return jsonify({'success': True, 'data': {'idea': ideas.get_idea(idea_id)}}), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_idea_incubator_bp.route(f'{API_PREFIX}/ideas/<int:idea_id>', methods=['PATCH'])
@router_log
def update_idea(idea_id):
    try:
        return jsonify(
            {'success': True, 'data': ideas.update_idea(idea_id, _json_payload())}
        ), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_idea_incubator_bp.route(f'{API_PREFIX}/ideas/<int:idea_id>', methods=['DELETE'])
@router_log
def delete_idea(idea_id):
    try:
        return jsonify({'success': True, 'data': ideas.delete_idea(idea_id)}), 200
    except Exception as exc:
        return _handle_exception(exc)
