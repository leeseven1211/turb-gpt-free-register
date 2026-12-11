"""账号补齐和注册续跑的操作入口。"""
from __future__ import annotations

from flask import jsonify, request
from core.accounts import registration_retry as account_registration_retry
from core.accounts import bulk_submission as account_bulk_submission
from core.operations.bulk_mutation_service import public_submission
from webui.runtime import WebUIContext


def register_setup_routes(bp, context: WebUIContext):
    _enqueue_account_setup = context.enqueue_account_setup
    _enqueue_account_completion = context.enqueue_account_completion

    @bp.post("/api/accounts/<int:acc_id>/registration-retry")
    def api_account_registration_retry(acc_id: int):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请求体必须是 JSON 对象"}), 400
        try:
            result = account_registration_retry.retry_accounts([acc_id])
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify(result), 202 if result["started_count"] or result["reused_count"] else 200

    @bp.post("/api/accounts/registration-retry-bulk")
    def api_accounts_registration_retry_bulk():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请求体必须是 JSON 对象"}), 400
        try:
            result = account_registration_retry.retry_accounts(data.get("account_ids"))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify(result), 202 if result["started_count"] or result["reused_count"] else 200

    @bp.post("/api/accounts/<int:acc_id>/setup")
    def api_account_setup(acc_id: int):
        """只补齐账号密码、套餐和 Authenticator 2FA，不执行 Codex。"""
        queued = _enqueue_account_setup(acc_id, trigger="manual_account_setup")
        if queued.get("busy"):
            return jsonify({"ok": False, **queued}), 409
        if not queued.get("accepted"):
            status = 404 if queued.get("error") == "账号不存在" else 400
            return jsonify({"ok": False, **queued}), status
        return jsonify({"ok": True, **queued}), 202

    @bp.post("/api/accounts/setup-bulk")
    def api_accounts_setup_bulk():
        """批量只补齐账号密码、套餐和 Authenticator 2FA，不执行 Codex。"""
        data = request.get_json(silent=True) or {}
        raw_ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(raw_ids, list) or not raw_ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(raw_ids) > 500:
            return jsonify({"ok": False, "error": "单次最多补齐 500 个账号"}), 400
        result = account_bulk_submission.submit_accounts(
            raw_ids, operation="setup", trigger="manual_account_setup_bulk",
        )
        return jsonify(public_submission({"ok": bool(result.get("accepted") or result.get("skipped")), **result,
                        "reused": [], "reused_count": 0})), 202

    def _account_action_result(acc_id: int, action: str, *, trigger: str, replay_mode=None):
        action = str(action or "").strip().lower()
        if replay_mode is not None:
            replay_mode = str(replay_mode).strip().lower()
            if replay_mode not in {"auto", "strict", "compatible"}:
                return {"accepted": False, "error": "replay_mode 只支持 auto、strict、compatible"}, 400
            if action != "password_change":
                return {"accepted": False, "error": "replay_mode 仅支持 password_change"}, 400
        if action == "password":
            queued = _enqueue_account_setup(acc_id, trigger=trigger, steps={"password"}, task_type="password_setup")
        elif action == "twofa":
            queued = _enqueue_account_setup(acc_id, trigger=trigger, steps={"twofa"}, task_type="twofa_setup")
        elif action == "password_change":
            queued = _enqueue_account_setup(
                acc_id,
                trigger=trigger,
                steps={"password"},
                task_type="password_change",
                operation="password_change",
                replay_mode=replay_mode,
            )
        elif action == "password_reset":
            queued = _enqueue_account_setup(
                acc_id,
                trigger=trigger,
                steps={"password"},
                task_type="password_reset_required",
                operation="password_reset_required",
            )
        elif action == "twofa_change":
            queued = _enqueue_account_setup(
                acc_id,
                trigger=trigger,
                steps={"twofa"},
                task_type="twofa_change",
                operation="twofa_change",
            )
        elif action == "complete":
            queued = _enqueue_account_completion(acc_id, trigger=trigger)
        else:
            return {"accepted": False, "error": "action 只支持 password、twofa、password_change、password_reset、twofa_change、complete"}, 400
        if queued.get("busy"):
            return {"accepted": False, **queued}, 409
        if queued.get("accepted"):
            return {"accepted": True, **queued}, 202
        # “补全”发现当前账号已经满足配置时是幂等成功，不应显示成异常。
        if queued.get("ready"):
            return {"accepted": False, "ready": True, **queued}, 200
        return {"accepted": False, **queued}, 409 if queued.get("blocked") else 400

    @bp.post("/api/accounts/<int:acc_id>/action")
    def api_account_action(acc_id: int):
        data = request.get_json(silent=True) or {}
        payload, status = _account_action_result(
            acc_id,
            data.get("action"),
            trigger=f"manual_account_{str(data.get('action') or 'action').strip().lower()}",
            replay_mode=data.get("replay_mode"),
        )
        return jsonify({"ok": status < 400, **payload}), status

    @bp.post("/api/accounts/complete-bulk")
    def api_accounts_complete_bulk():
        data = request.get_json(silent=True) or {}
        raw_ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(raw_ids, list) or not raw_ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(raw_ids) > 500:
            return jsonify({"ok": False, "error": "单次最多补全 500 个账号"}), 400
        result = account_bulk_submission.submit_accounts(
            raw_ids, operation="complete", trigger="manual_account_completion_bulk",
        )
        return jsonify(public_submission({"ok": bool(result.get("accepted") or result.get("skipped") or result.get("ready")),
                        **result})), 202

    @bp.post("/api/accounts/action-bulk")
    def api_accounts_action_bulk():
        data = request.get_json(silent=True) or {}
        action = str(data.get("action") or "").strip().lower()
        raw_ids = data.get("account_ids") or data.get("ids") or []
        if action not in {"password", "twofa", "password_change", "password_reset", "twofa_change", "complete"}:
            return jsonify({"ok": False, "error": "action 只支持 password、twofa、password_change、password_reset、twofa_change、complete"}), 400
        if not isinstance(raw_ids, list) or not raw_ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if action not in {"password_change", "password_reset", "twofa_change"} and len(raw_ids) > 500:
            return jsonify({"ok": False, "error": "单次最多操作 500 个账号"}), 400
        result = account_bulk_submission.submit_accounts(
            raw_ids, operation=action, trigger=f"manual_account_{action}_bulk",
        )
        return jsonify(public_submission({"ok": bool(result.get("accepted") or result.get("skipped") or result.get("ready")),
                        "action": action, **result})), 202
