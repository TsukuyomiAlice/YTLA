# coding=utf-8

from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.deepseek_harness.modules.harness_guide.process import processHarnessGuide

deepseek_harness_harness_guide_bp = Blueprint('deepseek_harness_harness_guide', __name__)


@deepseek_harness_harness_guide_bp.route('/harness_guide/health', methods=['GET'])
def health_check():
    return jsonify({'success': True, 'status': 'ok'})


@deepseek_harness_harness_guide_bp.route('/harness_guide/documents', methods=['GET'])
@router_log
def list_documents():
    try:
        return jsonify(processHarnessGuide.list_documents()), 200
    except Exception as exc:
        return jsonify({'success': False, 'message': str(exc)}), 500


@deepseek_harness_harness_guide_bp.route('/harness_guide/documents/<document_id>', methods=['GET'])
@router_log
def get_document(document_id):
    try:
        document = processHarnessGuide.get_document(document_id)
        if document is None:
            return jsonify({'success': False, 'message': '文档不存在'}), 404
        return jsonify({'success': True, 'document': document}), 200
    except Exception as exc:
        return jsonify({'success': False, 'message': str(exc)}), 500


@deepseek_harness_harness_guide_bp.route('/harness_guide/plan', methods=['POST'])
@router_log
def build_plan():
    try:
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({'success': False, 'message': '请求体必须是 JSON'}), 400
        return jsonify(processHarnessGuide.build_plan(payload)), 200
    except ValueError as exc:
        return jsonify({'success': False, 'message': str(exc)}), 400
    except Exception as exc:
        return jsonify({'success': False, 'message': str(exc)}), 500
