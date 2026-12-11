"""列表、详情与公开读取接口。"""
from __future__ import annotations

from flask import jsonify, request
from core.storage import admin_repository
from webui.runtime import WebUIContext


def register_queries_routes(bp, context: WebUIContext):
    @bp.get("/api/codex")
    def api_codex_list():
        archived_mode = str(request.args.get("archived", default="0") or "0").lower()
        date_from = str(request.args.get("date_from", default="") or "").strip()
        date_to = str(request.args.get("date_to", default="") or "").strip()
        q = str(request.args.get("q", default="") or "").strip()
        plan_filter = str(request.args.get("plan", default="") or "").strip().lower()
        status_filter = str(request.args.get("status", default="") or "").strip().lower()
        oauth_filter = str(request.args.get("oauth_status", default="") or "").strip().lower()
        account_filter = str(request.args.get("account_id", default="") or "").strip()
        sub2api_id_filter = str(request.args.get("sub2api_id", default="") or "").strip()
        expired_date = str(request.args.get("expired_date", default="") or "").strip()
        limit = request.args.get("limit", default=500, type=int)
        paged = str(request.args.get("paged", default="") or "").lower() in {"1", "true", "yes"}
        page_arg = request.args.get("page", default=None, type=int)
        page_size_arg = request.args.get("page_size", default=None, type=int)
        page = max(1, int(page_arg or 1))
        page_size = max(1, min(500, int(page_size_arg or limit or 50)))
        result = admin_repository.list_codex(
            admin_repository.PageRequest(page=page, page_size=page_size, filters={
                "archived": archived_mode,
                "date_from": date_from,
                "date_to": date_to,
                "q": q,
                "plan": plan_filter,
                "status": status_filter,
                "oauth_status": oauth_filter,
                "account_id": account_filter,
                "sub2api_id": sub2api_id_filter,
                "expired_date": expired_date,
            })
        )
        if not (paged or page_arg is not None or page_size_arg is not None):
            result["accounts"] = result.get("accounts", [])[:limit]
        return jsonify(result)
