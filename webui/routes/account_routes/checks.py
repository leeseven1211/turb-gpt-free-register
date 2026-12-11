"""账号查活、刷新 AT 和套餐查询入口。"""
from __future__ import annotations

from flask import jsonify, request
from core.accounts import bulk_submission as account_bulk_submission
from core import db
from core.accounts.liveness import service as live_check_service
from core.accounts.plans import service as plan_check_service
from core.accounts.liveness.router import LiveCheckDriverError
from core.operations.bulk_mutation_service import public_submission
from webui.runtime import WebUIContext
from webui.route_helpers import _feature_unavailable
from webui.routes.account_routes.common import _with_account_request_key


def register_checks_routes(bp, context: WebUIContext):
    @bp.post("/api/accounts/check-live-bulk")
    @_with_account_request_key
    def api_accounts_check_live_bulk(*, account_request_key):
        """批量查活：只在线验证现有 AT，不发送邮箱 OTP、不刷新 AT。"""
        data = request.get_json(silent=True) or {}
        requested_driver = data.get("driver")
        if requested_driver is not None and not isinstance(requested_driver, str):
            return jsonify({"ok": False, "error": "driver 必须是字符串"}), 400
        requested_driver = str(requested_driver or "").strip().lower() or None
        try:
            effective_driver = live_check_service.resolve_driver(requested_driver)
        except LiveCheckDriverError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        unavailable = _feature_unavailable("live_check", driver=effective_driver)
        if unavailable:
            return unavailable
        ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(ids) > 500:
            return jsonify({"ok": False, "error": "单次最多查活 500 个账号"}), 400
        result = account_bulk_submission.submit_accounts(
            ids, operation="live", trigger="manual_bulk", parameters={"driver": effective_driver},
            request_key=account_request_key,
        )
        return jsonify(public_submission({"ok": True, "message": f"已入队 {result.get('started_count', 0)} 个查活任务",
                        **result, "queue": live_check_service.queue_settings(),
                        "live_check_driver": effective_driver})), 202

    @bp.post("/api/accounts/refresh-token-bulk")
    @_with_account_request_key
    def api_accounts_refresh_token_bulk(*, account_request_key):
        """批量刷新 AT：明确通过邮箱登录重新获取并保存最新 accessToken。"""
        unavailable = _feature_unavailable("token_refresh")
        if unavailable:
            return unavailable
        data = request.get_json(silent=True) or {}
        ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        result = account_bulk_submission.submit_accounts(
            ids, operation="token", trigger="token_refresh_manual", request_key=account_request_key,
        )
        return jsonify(public_submission({"ok": True, "message": f"已入队 {result.get('started_count', 0)} 个刷新AT任务",
                        **result, "queue": live_check_service.queue_settings()})), 202

    @bp.post("/api/accounts/check-plan")
    @_with_account_request_key
    def api_account_check_plan(*, account_request_key):
        """把单账号套餐查询加入后台队列；线路统一由账号功能代理策略决定。"""
        unavailable = _feature_unavailable("plan_check")
        if unavailable:
            return unavailable
        data = request.get_json(silent=True) or {}
        acc_id = data.get("account_id") or data.get("id")
        email = (data.get("email") or "").strip()
        acc = None
        if acc_id is not None:
            try:
                acc = db.get_account(int(acc_id))
            except Exception:
                acc = None
        if acc is None and email:
            acc = db.get_account_by_email(email)
        if not acc:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        if db.account_is_deactivated(acc):
            return jsonify({"ok": False, "deactivated": True, "error": "账号已废号，不能查询套餐"}), 409
        token = (acc.get("access_token") or "").strip()
        if not token and not bool(plan_check_service.get_config_snapshot().get("PLAN_CHECK_AUTO_REFRESH_AT_ENABLED", True)):
            return jsonify({"ok": False, "error": "该账号没有 access_token"}), 400
        account_id = int(acc.get("id"))
        queued = plan_check_service.enqueue_account_plan_check(
            account_id=account_id,
            email=acc.get("email") or "",
            access_token=token,
            trigger="manual",
            proxy=None,
            timezone_offset_min=str(data.get("timezone_offset_min") or "-"),
            **({"account_request_key": account_request_key} if account_request_key else {}),
        )
        if queued.get("busy"):
            return jsonify({"ok": False, **queued}), 409
        if not queued.get("accepted"):
            return jsonify({"ok": False, **queued}), 503
        return jsonify({"ok": True, "started": True, **queued}), 202

    @bp.post("/api/accounts/check-plan-bulk")
    @_with_account_request_key
    def api_accounts_check_plan_bulk(*, account_request_key):
        """批量把套餐查询加入统一后台队列；每个账号独立获取线路。"""
        unavailable = _feature_unavailable("plan_check")
        if unavailable:
            return unavailable
        data = request.get_json(silent=True) or {}
        ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(ids) > 500:
            return jsonify({"ok": False, "error": "单次最多查询 500 个账号"}), 400
        timezone_offset_min = str(data.get("timezone_offset_min") or "-")
        result = account_bulk_submission.submit_accounts(
            ids, operation="plan", trigger="manual_bulk",
            parameters={"timezone_offset_min": timezone_offset_min}, request_key=account_request_key,
        )
        return jsonify(public_submission({"ok": True, **result})), 202
