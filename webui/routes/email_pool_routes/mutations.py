"""状态修改和批量控制接口。"""
from __future__ import annotations

import uuid
from flask import jsonify, request
from webui.runtime import WebUIContext
from webui.route_helpers import _pool_source_arg
from webui.routes.email_pool_routes.common import _email_sync_status


def register_mutations_routes(bp, context: WebUIContext):
    def _single_pool_status(data, source, *, domain=False):
        from core.storage.email import bulk_mutations
        email = str(data.get("email") or "").strip()
        status = str(data.get("status") or "").strip()
        allowed = ("available", "used", "failed") if domain else ("available", "used", "failed", "disabled")
        if not email or status not in allowed:
            return jsonify({"ok": False, "error": "email 或 status 非法"}), 400
        try:
            results = bulk_mutations.update_status_many([{"source": source, "email": email}], status, data.get("note"))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        item = results[0]
        if item.status != "updated":
            return jsonify({"ok": False, "error": item.reason, "error_code": item.reason_code}), (404 if item.reason_code == "email_not_found" else 409)
        bulk_mutations._after_commit((), {}, results)
        return jsonify({"ok": True, "updated": True})

    @bp.post("/api/outlook/status")
    def api_outlook_status():
        data = request.get_json(silent=True) or {}
        source = str(data.get("source") or _pool_source_arg()).strip()
        return _single_pool_status(data, "outlook" if source == "all" else source)

    def _submit_pool_bulk(operation, *, parameters):
        from core.operations.bulk_mutation_service import public_submission
        from core.operations.bulk_mutation_worker import submit_bulk_mutation
        from core.storage.email import bulk_mutations
        from webui.routes.bulk_mutations import submission_error

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请提交 JSON 对象"}), 400
        items = data.get("items") or data.get("emails") or []
        if not isinstance(items, list) or not items or len(items) > 5000:
            return jsonify({"ok": False, "error": "请选择 1 至 5000 个邮箱"}), 400
        try:
            targets = bulk_mutations.normalize_items(items,
                default_source=str(data.get("source") or _pool_source_arg() or "outlook"), deduplicate=False)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc), "reason_code": "invalid_email_target"}), 400
        key = str(request.headers.get("Idempotency-Key") or data.get("idempotency_key") or uuid.uuid4().hex).strip()
        if not key or len(key) > 200:
            return jsonify({"ok": False, "error": "请求编号无效"}), 400
        try:
            receipt = submit_bulk_mutation(operation, list(targets), parameters,
                idempotency_key=key, trigger="manual_" + operation)
        except (TypeError, ValueError) as exc:
            return submission_error(exc)
        return jsonify({**public_submission(receipt), "ok": True, "accepted": True}), 202

    @bp.post("/api/outlook/status-bulk")
    def api_outlook_status_bulk():
        """集合只在 Worker 内写入；请求返回可回查的持久命令。"""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请提交 JSON 对象"}), 400
        status = str(data.get("status") or "").strip()
        if status not in ("available", "used", "failed", "disabled"):
            return jsonify({"ok": False, "error": "status 非法"}), 400
        note = data.get("note")
        if note is not None and (not isinstance(note, str) or len(note) > 2000):
            return jsonify({"ok": False, "error": "备注须为不超过 2000 个字符的文本"}), 400
        return _submit_pool_bulk("email_pool_status", parameters={"status": status, "note": note})

    def _single_pool_delete(data, source):
        from core.storage.email import bulk_mutations
        email = str(data.get("email") or "").strip()
        if not email:
            return jsonify({"ok": False, "error": "email 为空"}), 400
        try:
            results = bulk_mutations.delete_many([{"source": source, "email": email}])
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        item = results[0]
        deleted = item.status == "updated"
        if deleted:
            bulk_mutations._after_commit((), {}, results)
        return jsonify({"ok": True, "deleted": deleted, "local_deleted": deleted,
            "sync": _email_sync_status(source, email) if deleted else None,
            "reason": item.reason if not deleted else "",
            "reason_code": item.reason_code if not deleted else ""})

    @bp.post("/api/outlook/delete")
    def api_outlook_delete():
        data = request.get_json(silent=True) or {}
        source = str(data.get("source") or _pool_source_arg()).strip()
        return _single_pool_delete(data, "outlook" if source == "all" else source)

    @bp.post("/api/outlook/delete-bulk")
    def api_outlook_delete_bulk():
        """批量移除由持久命令处理，原租约退还由既有同步 Worker 完成。"""
        return _submit_pool_bulk("email_pool_delete", parameters={})

    @bp.post("/api/domain-pool/status")
    def api_domain_pool_status():
        return _single_pool_status(request.get_json(silent=True) or {}, "cloudflare_domain", domain=True)

    @bp.post("/api/domain-pool/delete")
    def api_domain_pool_delete():
        return _single_pool_delete(request.get_json(silent=True) or {}, "cloudflare_domain")
