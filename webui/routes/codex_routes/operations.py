"""后台操作受理与日志接口。"""
from __future__ import annotations

from flask import jsonify, request
from core.codex import bulk_submission as codex_bulk_submission
from core.operations.bulk_mutation_service import public_submission
from core.codex import operation_service as codex_operation_service
from core import db
from webui.runtime import WebUIContext
from webui.route_helpers import _feature_unavailable
from webui.routes.bulk_mutations import submission_error
from webui.routes.codex_routes.common import _bulk_request_data, logger


def register_operations_routes(bp, context: WebUIContext):
    logger = context.logger
    _enqueue_codex_retry = context.enqueue_codex_retry

    @bp.post("/api/codex/refresh-token-bulk")
    def api_codex_refresh_token_bulk():
        """手动刷新选中的 Codex OAuth token，不触发邮箱/短信授权。"""
        data = _bulk_request_data()
        filenames = data.get("filenames") or []
        if not isinstance(filenames, list) or not filenames:
            return jsonify({"ok": False, "error": "filenames 必须是非空数组"}), 400
        if len(filenames) > 500:
            return jsonify({"ok": False, "error": "单次最多刷新 500 个凭证"}), 400

        try:
            result = public_submission(codex_bulk_submission.submit_refresh(filenames))
        except (TypeError, ValueError) as exc:
            return submission_error(exc)
        if result.get("unavailable"):
            return jsonify({"ok": False, **result}), 503
        started, skipped = result.get("started") or [], result.get("skipped") or []

        if not started:
            return jsonify({"ok": False, "error": "没有可刷新的凭证", "skipped": skipped}), 409
        return jsonify({
            "ok": True,
            "message": f"已创建 {len(started)} 个 OAuth Token 刷新任务",
            "started": started,
            "started_count": len(started),
            "skipped": skipped,
            "batch_id": result.get("batch_id"),
        }), 202

    @bp.post("/api/codex/stop")
    def api_codex_stop():
        """停止单个 Codex 补跑。Body {email}。"""
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip()
        if not email:
            return jsonify({"ok": False, "error": "email 为空"}), 400
        acc = db.get_account_by_email(email)
        if acc is None:
            return jsonify({"ok": False, "error": f"账号不存在: {email}"}), 404
        result = codex_operation_service.request_cancel(email=email)
        status = int(result.pop("status", 200) or 200)
        return jsonify(result), status

    @bp.post("/api/codex/stop-bulk")
    def api_codex_stop_bulk():
        """批量停止 Codex 补跑。Body {emails:[...]} 或 {account_ids:[...]}。"""
        data = _bulk_request_data()
        emails = data.get("emails") or []
        ids = data.get("account_ids") or data.get("ids") or []
        if isinstance(emails, list) and emails:
            target_field, targets = "emails", emails
        elif isinstance(ids, list) and ids:
            target_field, targets = "account_ids", ids
        else:
            return jsonify({"ok": False, "error": "emails 或 account_ids 必须是非空数组"}), 400
        if len(targets) > 500:
            return jsonify({"ok": False, "error": "单次最多停止 500 个"}), 400
        try:
            result = codex_bulk_submission.cancel_reauthorization(**{target_field: targets})
        except (TypeError, ValueError) as exc:
            return submission_error(exc)
        return jsonify(public_submission(result))

    @bp.post("/api/codex/reset-retrying")
    def api_codex_reset_retrying():
        """手动重置某账号的 Codex 补跑中状态。Body {email, status?}。"""
        from datetime import datetime as _dt

        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip()
        raw_status = (data.get("status") or "failed").strip().lower()
        if raw_status in ("", "none", "null", "clear"):
            raw_status = "empty"
        if not email:
            return jsonify({"ok": False, "error": "email 为空"}), 400
        if raw_status not in ("failed", "skipped", "empty"):
            return jsonify({"ok": False, "error": "status 仅支持 failed/skipped/empty"}), 400

        acc = db.get_account_by_email(email)
        if acc is None:
            return jsonify({"ok": False, "error": f"账号不存在: {email}"}), 404

        new_status = "" if raw_status == "empty" else raw_status
        err = None if raw_status == "empty" else "用户手动重置补跑中状态"
        ok = db.update_account_codex_status(email, new_status, err)
        if not ok:
            return jsonify({"ok": False, "error": f"账号不存在: {email}"}), 404

        if codex_operation_service.is_retrying(email):
            return jsonify({"ok": False, "error": "任务仍在数据库队列或运行中，请先停止并等待收口"}), 409

        try:
            log_path = codex_operation_service.log_path(email)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as f:
                ts = _dt.now().strftime("%H:%M:%S")
                shown = new_status or "空"
                f.write(f"{ts} [WARNING] [Codex 补跑] 用户手动重置补跑中状态，当前状态={shown}\n")
        except Exception:
            logger.exception("写入 Codex 补跑重置日志失败")

        return jsonify({"ok": True, "message": "已重置补跑中状态", "status": new_status})

    @bp.post("/api/codex/retry")
    def api_codex_retry():
        """手动补跑某账号的 Codex 授权。Body {email}。"""
        unavailable = _feature_unavailable("codex_retry")
        if unavailable:
            return unavailable
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip()
        if not email:
            return jsonify({"ok": False, "error": "email 为空"}), 400
        queued = _enqueue_codex_retry(email, trigger="manual")
        if queued.get("busy"):
            return jsonify({"ok": False, **queued}), 409
        if not queued.get("accepted"):
            status = 404 if str(queued.get("error") or "").startswith("账号不存在") else 409
            return jsonify({"ok": False, **queued}), status
        return jsonify({
            "ok": True,
            **queued,
            "message": f"已创建任务实例 #{queued['task_id']}，后台开始补跑",
        }), 202

    @bp.post("/api/codex/retry-bulk")
    def api_codex_retry_bulk():
        """批量补跑 Codex。Body {account_ids:[...]} 或 {filenames:[...]}。"""
        unavailable = _feature_unavailable("codex_retry")
        if unavailable:
            return unavailable
        data = _bulk_request_data()
        ids = data.get("account_ids") or data.get("ids") or []
        filenames = data.get("filenames") or []
        if not isinstance(ids, list) or not isinstance(filenames, list):
            return jsonify({"ok": False, "error": "account_ids 和 filenames 必须是数组"}), 400
        if not ids and not filenames:
            return jsonify({"ok": False, "error": "account_ids 或 filenames 必须是非空数组"}), 400
        if len(ids) + len(filenames) > 500:
            return jsonify({"ok": False, "error": "单次最多选择 500 个账号"}), 400
        try:
            result = public_submission(codex_bulk_submission.submit_reauthorization(
                account_ids=ids, filenames=filenames, trigger="manual_bulk",
            ))
        except (TypeError, ValueError) as exc:
            return submission_error(exc)
        if not result.get("accepted"):
            return jsonify({"ok": False, **result}), 503 if result.get("unavailable") else 409
        return jsonify({
            "ok": True,
            **result,
            "message": f"已创建 {result['started_count']} 个数据库执行实例",
        }), 202

    @bp.get("/api/codex/retry-log")
    def api_codex_retry_log():
        """读取某邮箱最近一次补跑的日志。?email=xxx"""
        email = (request.args.get("email") or "").strip()
        if not email:
            return jsonify({"ok": False, "error": "email 为空"}), 400
        p = codex_operation_service.log_path(email)
        if not p.exists():
            return jsonify({"ok": True, "log": "", "running": False})
        max_bytes = 50_000
        size = p.stat().st_size
        with p.open("rb") as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
            content = f.read().decode("utf-8", errors="replace")
        return jsonify({
            "ok": True,
            "log": content,
            "running": codex_operation_service.is_retrying(email),
        })
