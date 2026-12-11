"""账号列表、资料、证据和操作回执接口。"""
from __future__ import annotations

from flask import jsonify, request
from core.accounts import registration_retry as account_registration_retry
from core.accounts.query import PLUS_SCOPES
from contracts.account_filters import ACCOUNT_FILTER_FIELDS
from core.storage import admin_repository
from core.storage.accounts import device_snapshots
from core.storage.task_query_context import task_query
from core import db
from core.accounts.liveness import service as live_check_service
from core.accounts.plans import service as plan_check_service
from core.accounts.search import AccountSearchError, account_search_filters, parse_account_search
from core.operations import query_service as operation_query_service
from webui.runtime import WebUIContext
from webui.route_helpers import _compact_account_for_list
from webui.routes.account_routes.common import _with_account_request_key


def register_queries_routes(bp, context: WebUIContext):
    logger = context.logger

    @bp.get("/api/accounts/operation-receipt")
    @_with_account_request_key
    def api_account_operation_receipt(*, account_request_key):
        if account_request_key is None:
            return jsonify({"ok": False, "error": "缺少账号操作请求编号"}), 400
        items = operation_query_service.find_account_request_receipts(account_request_key)
        response = jsonify({"ok": True, "found": bool(items), "items": items})
        response.headers["Cache-Control"] = "no-store"
        return response

    @bp.app_errorhandler(AccountSearchError)
    def invalid_account_search(error):
        return jsonify({"ok": False, "code": "account_search_invalid", "error": str(error)}), 400

    @bp.get("/api/accounts")
    @task_query()
    def api_accounts():
        limit = request.args.get("limit", default=500, type=int)
        archived = str(request.args.get("archived", default="0") or "0").lower()
        team_scope = request.args.get("team_scope", "all")
        if team_scope not in {"all", "team", "non_team"}:
            return jsonify({"ok": False, "error": "Team 账号范围无效", "field": "team_scope"}), 422
        plus_scope = request.args.get("plus_scope", "all")
        if plus_scope not in PLUS_SCOPES:
            return jsonify({"ok": False, "error": "Plus 账号范围无效", "field": "plus_scope"}), 422
        plan_filter = str(request.args.get("plan", default="") or "").lower()
        q = str(request.args.get("q", default="") or "").strip()
        search_terms = parse_account_search(q)
        column_filters = {
            key: str(request.args.get(key, default="") or "").strip().lower()
            for key in (*ACCOUNT_FILTER_FIELDS, "trial")
        }
        date_from = str(request.args.get("date_from", default="") or "").strip() or None
        date_to = str(request.args.get("date_to", default="") or "").strip() or None
        # 新分页接口：传 page/page_size 或 paged=1 时返回 {items,total,page,page_size,...}
        paged = str(request.args.get("paged", default="") or "").lower() in {"1", "true", "yes"}
        page_arg = request.args.get("page", default=None, type=int)
        page_size_arg = request.args.get("page_size", default=None, type=int)
        page = max(1, int(page_arg or 1))
        page_size = max(1, min(500, int(page_size_arg or limit or 50)))
        is_paged = paged or page_arg is not None or page_size_arg is not None
        include_facets = is_paged and str(request.args.get("include_facets") or "1").lower() not in {"0", "false", "no"}
        result = admin_repository.list_accounts(
            admin_repository.PageRequest(page=page, page_size=page_size, filters=column_filters),
            archived=archived,
            team_scope=team_scope,
            plus_scope=plus_scope,
            plan=plan_filter,
            q=q,
            date_from=date_from or "",
            date_to=date_to or "",
            include_facets=include_facets,
        )
        account_registration_retry.attach_projection(result.get("items") or [])
        result["items"] = [_compact_account_for_list(r) for r in (result.get("items") or [])]
        result.update({
            "ok": True, "page": page, "page_size": page_size, "compact": True,
            "search_terms": account_search_filters(search_terms),
        })
        # 旧调用方不传分页参数时仍返回数组，但底层也只执行 SQL 分页，不再加载全表。
        if not is_paged:
            return jsonify(result["items"])
        return jsonify(result)

    @bp.get("/api/accounts/<int:acc_id>/roxy-profile")
    def api_account_roxy_profile(acc_id: int):
        """只读返回账号最后一次绑定的 Roxy Profile 名称和 ID。"""
        account = db.get_account(acc_id)
        if not account:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        from core.browser.roxy.profile_binding import last_account_profile

        profile = last_account_profile(account)
        profile_id = profile["profile_id"]
        if not profile_id:
            from core.storage.accounts.auth import latest_roxy_profile_id

            profile_id = latest_roxy_profile_id(acc_id)
        if profile_id:
            try:
                from core.browser.roxy.client import RoxyBrowserClient

                active_name = RoxyBrowserClient().get_active_profile_name(profile_id)
                if active_name:
                    profile["window_name"] = active_name
            except Exception as exc:
                logger.debug("读取 Roxy 当前窗口名称失败：%s", type(exc).__name__)
        return jsonify({
            "ok": True,
            "profile_id": profile_id,
            "window_name": profile["window_name"],
        })

    @bp.post("/api/accounts/roxy-profile/backfill-history")
    def api_accounts_roxy_profile_backfill_history():
        """把本地历史记录中的 Profile ID 和窗口名称补入账号元数据。"""
        from core.browser.roxy.profile_binding import backfill_account_profile_ids, load_historical_profile_bindings

        profile_bindings = load_historical_profile_bindings()
        result = backfill_account_profile_ids(profile_bindings)
        return jsonify({"ok": True, "source_profile_ids": len(profile_bindings), **result})

    @bp.get("/api/accounts/<int:acc_id>/plan-details")
    def api_account_plan_details(acc_id: int):
        """优惠与逐国查询明细按需读取，列表轮询只携带摘要。"""
        account = db.get_account(acc_id)
        if not account:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        from core.accounts.plans.countries import public_country_results
        return jsonify({"ok": True, "item": {
            "account_promotions": account.get("account_promotions"),
            "promotion_query_snapshot": account.get("promotion_query_snapshot"),
            "plan_check_country_results": public_country_results(account.get("plan_check_country_results")),
        }})

    @bp.get("/api/accounts/plan-check-status")
    def api_account_plan_check_status():
        """套餐查询轻量状态，不返回 Token、邮箱密码等敏感字段。"""
        limit = request.args.get("limit", default=5000, type=int)
        archived = str(request.args.get("archived", default="0") or "0").lower()
        team_scope = request.args.get("team_scope", "all")
        if team_scope not in {"all", "team", "non_team"}:
            return jsonify({"ok": False, "error": "Team 账号范围无效", "field": "team_scope"}), 422
        plus_scope = request.args.get("plus_scope", "all")
        if plus_scope not in PLUS_SCOPES:
            return jsonify({"ok": False, "error": "Plus 账号范围无效", "field": "plus_scope"}), 422
        plan_filter = str(request.args.get("plan", default="") or "").lower()
        q = str(request.args.get("q", default="") or "").strip()
        column_filters = {
            key: str(request.args.get(key, default="") or "").strip().lower()
            for key in (*ACCOUNT_FILTER_FIELDS, "trial")
        }
        date_from = str(request.args.get("date_from", default="") or "").strip()
        date_to = str(request.args.get("date_to", default="") or "").strip()
        page_arg = request.args.get("page", default=None, type=int)
        page_size_arg = request.args.get("page_size", default=None, type=int)
        page = max(1, int(page_arg or 1))
        page_size = max(1, min(500, int(page_size_arg or limit or 50)))
        snapshot = admin_repository.list_account_statuses(
            admin_repository.PageRequest(page=page, page_size=page_size, filters=column_filters),
            compact=str(request.args.get("compact") or "").lower() in {"1", "true"},
            archived=archived,
            team_scope=team_scope,
            plus_scope=plus_scope,
            plan=plan_filter,
            q=q,
            date_from=date_from,
            date_to=date_to,
        )
        snapshot.update({"offset": (page - 1) * page_size, "limit": page_size})
        snapshot["queue"] = plan_check_service.queue_settings()
        return jsonify(snapshot)

    @bp.get("/api/accounts/<int:acc_id>/device-evidence")
    def api_account_device_evidence(acc_id: int):
        account = db.get_account(acc_id)
        if not account:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        kind = str(request.args.get("kind") or "").strip().lower()
        if kind and kind not in {"registration", "operation"}:
            return jsonify({"ok": False, "error": "kind 只支持 registration、operation"}), 400
        email = str(account.get("email") or "").strip()
        try:
            items = device_snapshots.list_snapshot_metadata(acc_id, email)
        except Exception:
            logger.exception("读取设备证据 metadata 失败：account_id=%s", acc_id)
            return jsonify({"ok": False, "error": "设备证据读取失败"}), 503
        if kind:
            items = [item for item in items if item.get("capture_kind") == kind]
        missing = sorted({
            str(field)
            for item in items
            for field in (item.get("missing_fields") or [])
            if isinstance(field, str)
        })
        return jsonify({
            "ok": True,
            "account_id": acc_id,
            "kind": kind or None,
            "items": items,
            "coverage": {
                "available": bool(items),
                "captured_count": len(items),
                "missing_fields": missing,
            },
        })

    @bp.get("/api/accounts/live-check-log")
    def api_account_live_check_log():
        """读取某邮箱最近一次查活日志。?email=xxx"""
        from core.accounts.liveness.protocol import legacy as account_liveness
        email = (request.args.get("email") or "").strip()
        if not email:
            return jsonify({"ok": False, "error": "email 为空"}), 400
        p = account_liveness.log_path(email)
        if not p.exists():
            return jsonify({"ok": True, "log": "", "running": live_check_service.is_checking(email)})
        max_bytes = 80_000
        size = p.stat().st_size
        with p.open("rb") as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
            content = f.read().decode("utf-8", errors="replace")
        return jsonify({
            "ok": True,
            "log": content,
            "running": live_check_service.is_checking(email),
        })
