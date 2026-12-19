# coding=utf-8

from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.dsh_lab.modules.lab_notes.process import processLabNotes as notes

dsh_lab_lab_notes_bp = Blueprint('dsh_lab_lab_notes', __name__)

API_PREFIX = '/dsh_lab/lab_notes'


def _json_payload():
    payload = request.get_json(silent=True)
    if payload is None:
        raise notes.LabNotesValidationError('请求体必须是 JSON')
    return payload


def _handle_exception(exc):
    if isinstance(exc, notes.LabNotesNotFoundError):
        return jsonify({'success': False, 'message': str(exc)}), 404
    if isinstance(exc, notes.LabNotesValidationError):
        return jsonify({'success': False, 'message': str(exc)}), 400
    return jsonify({'success': False, 'message': str(exc)}), 500


@dsh_lab_lab_notes_bp.route(f'{API_PREFIX}/health', methods=['GET'])
def health_check():
    return jsonify({'success': True, 'status': 'ok', 'global_notebook': True})


@dsh_lab_lab_notes_bp.route(f'{API_PREFIX}/notes', methods=['GET'])
@router_log
def list_notes():
    try:
        return jsonify({'success': True, 'data': notes.list_notes()}), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_lab_notes_bp.route(f'{API_PREFIX}/notes', methods=['POST'])
@router_log
def create_note():
    try:
        return jsonify({'success': True, 'data': notes.create_note(_json_payload())}), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_lab_notes_bp.route(f'{API_PREFIX}/notes/<int:note_id>', methods=['GET'])
@router_log
def get_note(note_id):
    try:
        return jsonify({'success': True, 'data': {'note': notes.get_note(note_id)}}), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_lab_notes_bp.route(f'{API_PREFIX}/notes/<int:note_id>', methods=['PATCH'])
@router_log
def update_note(note_id):
    try:
        return jsonify(
            {'success': True, 'data': notes.update_note(note_id, _json_payload())}
        ), 200
    except Exception as exc:
        return _handle_exception(exc)


@dsh_lab_lab_notes_bp.route(f'{API_PREFIX}/notes/<int:note_id>', methods=['DELETE'])
@router_log
def delete_note(note_id):
    try:
        return jsonify({'success': True, 'data': notes.delete_note(note_id)}), 200
    except Exception as exc:
        return _handle_exception(exc)
