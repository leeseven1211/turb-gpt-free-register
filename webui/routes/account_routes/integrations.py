"""账号与 Sub2API、C2A 的提交入口。"""
from __future__ import annotations

from urllib.parse import urlparse
from flask import jsonify, request
from core.accounts import bulk_submission as account_bulk_submission
from core import db
from core.operations.bulk_mutation_service import public_submission
from webui.runtime import WebUIContext
from webui.route_helpers import _feature_unavailable


def register_integrations_routes(bp, context: WebUIContext):
    logger = context.logger

    def _join_sub2_url(base: str, path: str) -> str:
        base = str(base or "").strip().rstrip("/")
        path = str(path or "").strip()
        if not base or not path:
            return ""
        parsed = urlparse(path)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return path
        return f"{base}/{path.lstrip('/')}"

    def _sub2_codex_session_import_url() -> str:
        from config import sub2api as sub2api_cfg
        api_base = str(getattr(sub2api_cfg, "SUB2API_API_BASE", "") or "").strip()
        if api_base:
            return _join_sub2_url(api_base, "/api/v1/admin/accounts/import/codex-session")
        # 兼容旧配置：之前 SUB2API_API_URL 是完整上传接口 URL。
        return str(getattr(sub2api_cfg, "SUB2API_API_URL", "") or "").strip()

    @bp.post("/api/accounts/<int:acc_id>/codex/upload-sub2")
    def api_account_codex_upload_sub2(acc_id: int):
        """持久入队单账号手动上传，远端结果通过任务引用查询。"""
        from core.integrations.sub2api import manual_upload
        unavailable = _feature_unavailable("sub2_upload")
        if unavailable:
            return unavailable
        acc = db.get_account(acc_id)
        if not acc:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        try:
            result = manual_upload.queue_account(acc)
        except Exception as exc:
            return jsonify({"ok": False, "error_code": getattr(exc, "code", "sub2api_manual_queue_failed"),
                            "error": str(exc) if isinstance(exc, (manual_upload.ManualUploadError, ValueError)) else "手动上传入队失败，请查看服务日志"}), 400
        if not result.get("accepted"):
            return jsonify({"ok": False, **result}), 409 if result.get("busy") else 400
        return jsonify({"ok": True, **result, "account_id": acc_id, "email": acc.get("email"),
                        "message": "手动上传已入队，请在任务中心查看最终结果"}), 202

    @bp.post("/api/accounts/codex/upload-sub2-bulk")
    def api_accounts_codex_upload_sub2_bulk():
        """批量上传 Codex OAuth 凭证。Body {account_ids:[...]}。"""
        unavailable = _feature_unavailable("sub2_upload")
        if unavailable:
            return unavailable
        data = request.get_json(silent=True) or {}
        ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(ids) > 500:
            return jsonify({"ok": False, "error": "单次最多提交 500 个账号"}), 400

        from core.integrations.sub2api import manual_upload
        try:
            result = manual_upload.queue_accounts(ids)
        except ValueError as exc:
            return jsonify({"ok": False, "error_code": getattr(exc, "code", "sub2api_manual_queue_failed"), "error": str(exc)}), 400
        return jsonify(public_submission({"ok": True, **result})), 202

    @bp.post("/api/accounts/<int:acc_id>/c2a/sync")
    def api_account_c2a_sync(acc_id: int):
        """将一个本地账号的当前 AT 原位更新到唯一同邮箱 C2A 账号。"""
        unavailable = _feature_unavailable("c2a_sync")
        if unavailable:
            return unavailable
        from core.integrations.c2a import client as c2a_client
        from core.integrations.c2a import manual_sync

        account = db.get_account(acc_id)
        if not account:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        try:
            queued = manual_sync.queue_account(account)
        except (manual_sync.C2AReimportError, c2a_client.C2AError, ValueError) as exc:
            return jsonify({
                "ok": False,
                "error_code": getattr(exc, "code", "c2a_manual_queue_failed"),
                "error": str(exc),
            }), 400
        except Exception:
            logger.exception("C2A 单账号重新导入入队失败：account_id=%s", acc_id)
            return jsonify({
                "ok": False,
                "error_code": "c2a_manual_queue_failed",
                "error": "C2A 重新导入入队失败，请查看服务日志",
            }), 500
        if not queued.get("accepted"):
            return jsonify({"ok": False, **queued}), 409 if queued.get("busy") else 400
        return jsonify({
            "ok": True,
            **queued,
            "account_id": acc_id,
            "email": account.get("email"),
            "message": "C2A 重新导入已入队，请在任务中心查看最终结果",
        }), 202

    @bp.post("/api/accounts/c2a/sync-bulk")
    def api_accounts_c2a_sync_bulk():
        """批量入队 C2A AT 原位更新。Body: {account_ids:[...]}。"""
        unavailable = _feature_unavailable("c2a_sync")
        if unavailable:
            return unavailable
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请求体必须是 JSON 对象"}), 400
        ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(ids) > 500:
            return jsonify({"ok": False, "error": "单次最多提交 500 个账号"}), 400

        try:
            result = account_bulk_submission.submit_accounts(ids, operation="c2a", trigger="c2a_manual_reimport")
        except ValueError as exc:
            return jsonify({"ok": False, "error_code": getattr(exc, "code", "c2a_manual_queue_failed"), "error": str(exc)}), 400
        return jsonify(public_submission({"ok": True, **result})), 202

    @bp.post("/api/codex/upload-sub2-bulk")
    def api_codex_upload_sub2_bulk():
        """从 Codex 管理页批量上传 OAuth 凭证。Body {filenames:[...]}。"""
        unavailable = _feature_unavailable("sub2_upload")
        if unavailable:
            return unavailable
        data = request.get_json(silent=True) or {}
        filenames = data.get("filenames") or []
        if not isinstance(filenames, list) or not filenames:
            return jsonify({"ok": False, "error": "filenames 必须是非空数组"}), 400
        if len(filenames) > 500:
            return jsonify({"ok": False, "error": "单次最多提交 500 个凭证"}), 400

        from core.integrations.sub2api import manual_upload
        try:
            result = manual_upload.queue_filenames(filenames)
        except ValueError as exc:
            return jsonify({"ok": False, "error_code": getattr(exc, "code", "sub2api_manual_queue_failed"), "error": str(exc)}), 400
        return jsonify(public_submission({"ok": True, **result})), 202
