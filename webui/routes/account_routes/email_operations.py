"""账号邮箱换绑入口。"""
from __future__ import annotations

from flask import jsonify, request
from core import db
from core.accounts.email_change import service as email_change_service
from core.operations.bulk_mutation_service import public_submission
from webui.runtime import WebUIContext
from webui.routes.account_routes.common import _with_account_request_key


def register_email_operations_routes(bp, context: WebUIContext):
    @bp.post("/api/accounts/<int:acc_id>/email-change")
    def api_account_email_change(acc_id: int):
        """Submit one protocol-only durable email-change operation."""
        data = request.get_json(silent=True) or {}
        account = db.get_account(acc_id)
        source = str(
            data.get("source")
            or data.get("email_source")
            or (account or {}).get("email_source")
            or ""
        ).strip().lower()
        result = email_change_service.submit_email_change(
            acc_id,
            source=source,
            trigger=str(data.get("trigger") or "manual_email_change"),
            idempotency_key=data.get("idempotency_key"),
        )
        if result.get("busy") or result.get("reconcile_required"):
            return jsonify({"ok": False, **result}), 409
        if not result.get("accepted"):
            status = 404 if result.get("error") == "账号不存在" else 400
            return jsonify({"ok": False, **result}), status
        return jsonify({"ok": True, **result}), 202

    @bp.post("/api/accounts/email-change-bulk")
    @_with_account_request_key
    def api_accounts_email_change_bulk(*, account_request_key):
        """Submit one native operation batch for selected accounts."""
        data = request.get_json(silent=True) or {}
        raw_ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(raw_ids, list) or not raw_ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(raw_ids) > 500:
            return jsonify({"ok": False, "error": "单次最多换绑 500 个账号"}), 400
        source = str(data.get("source") or data.get("email_source") or "").strip().lower()
        try:
            result = email_change_service.submit_email_change_bulk(
                raw_ids,
                source=source,
                trigger=str(data.get("trigger") or "manual_email_change_bulk"),
                idempotency_key=account_request_key or data.get("idempotency_key"),
            )
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), (
                409 if str(exc) == "idempotency_key_conflict" else 400
            )
        result = public_submission(result)
        if not result.get("accepted") and not result.get("started"):
            return jsonify({"ok": False, **result}), 409
        return jsonify({"ok": True, **result}), 202
