"""诊断修订清单的预览、提交和查询接口。"""
from __future__ import annotations

from flask import jsonify, request


def register_diagnostic_maintenance_routes(bp):
    def diagnostic_maintenance_response(method, *args, **kwargs):
        try:
            from core.operations.bulk_mutation_service import public_submission
            return jsonify({'ok': True, **public_submission(method(*args, **kwargs))})
        except ValueError as exc:
            return jsonify({'ok': False, 'error': str(exc), 'error_code': 'diagnostic_request_invalid'}), 400
        except LookupError as exc:
            return jsonify({'ok': False, 'error': str(exc), 'error_code': 'diagnostic_manifest_not_found'}), 404

    def diagnostic_payload():
        payload = request.get_json(silent=True)
        return payload if isinstance(payload, dict) else {}

    @bp.post('/api/operations/diagnostics/preview')
    def preview_diagnostics():
        from core.operations import diagnostic_maintenance
        payload = diagnostic_payload()
        return diagnostic_maintenance_response(diagnostic_maintenance.preview_diagnostics,
            payload.get('run_ids'), after_run_id=payload.get('after_run_id'), limit=payload.get('limit', 100),
            batch_key=payload.get('batch_key'))

    @bp.post('/api/operations/diagnostics/undo-preview')
    def preview_diagnostic_undo():
        from core.operations import diagnostic_maintenance
        payload = diagnostic_payload()
        return diagnostic_maintenance_response(diagnostic_maintenance.preview_undo,
            payload.get('audit_ids'), batch_key=payload.get('batch_key'))

    @bp.post('/api/operations/diagnostics/apply')
    def apply_diagnostic_manifest():
        from core.operations import diagnostic_maintenance
        payload = diagnostic_payload()
        return diagnostic_maintenance_response(diagnostic_maintenance.apply_manifest,
            payload.get('manifest'), idempotency_key=request.headers.get('Idempotency-Key') or payload.get('idempotency_key'),
            trigger='manual')

    @bp.get('/api/operations/diagnostics/manifests/<int:manifest_id>')
    def get_diagnostic_manifest(manifest_id):
        from core.operations import diagnostic_maintenance
        return diagnostic_maintenance_response(diagnostic_maintenance.manifest_status, str(manifest_id))
