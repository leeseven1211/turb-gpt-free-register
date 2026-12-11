"""列表、详情与公开读取接口。"""
from __future__ import annotations

from flask import jsonify, request
from core.storage import admin_repository
from core import db
from core.storage.email import local_imports as local_email_imports
from webui.runtime import WebUIContext
from webui.route_helpers import _pool_source_arg
from webui.routes.email_pool_routes.common import _EMAIL_SYNC_SOURCES, _derivation_managed_by_butler, _email_sync_status, _public_email_sync


def register_queries_routes(bp, context: WebUIContext):
    @bp.get('/api/email-service-sync')
    def api_email_service_sync():
        """读取导入和退号同步进度；已删除邮箱仍可查看原同步结果。"""
        from core.email.email_butler import service_facts

        limit = request.args.get('limit', default=100, type=int)
        if limit is None or not 1 <= limit <= 200:
            return jsonify({'ok': False, 'error': '数量须为 1 至 200', 'error_code': 'invalid_sync_limit'}), 400
        counts = service_facts.summary()
        items = []
        for row in service_facts.list_sync(limit=limit):
            if not isinstance(row, dict):
                continue
            items.append({**_public_email_sync(row), 'source': str(row.get('source') or ''),
                'email': str(row.get('email') or ''), 'updated_at': str(row.get('updated_at') or '')})
        return jsonify({'ok': True, 'summary': {key: int(counts.get(key) or 0)
            for key in ('pending', 'sending', 'delivered', 'blocked')}, 'items': items})

    @bp.post('/api/email-service-sync/retry')
    def api_email_service_sync_retry():
        """只重试原持久同步意图，不重新申请或导入邮箱。"""
        from core.email.email_butler import service_facts

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'ok': False, 'error': '请求格式无效', 'error_code': 'invalid_sync_request'}), 400
        source, email, kind = (str(data.get(key) or '').strip() for key in ('source', 'email', 'kind'))
        if source not in _EMAIL_SYNC_SOURCES or '@' not in email or kind not in {'import', 'return'}:
            return jsonify({'ok': False, 'error': '邮箱来源、地址或同步类型无效', 'error_code': 'invalid_sync_request'}), 400
        if not service_facts.retry(source, email, kind):
            return jsonify({'ok': False, 'error': '没有可重试的原同步记录', 'error_code': 'sync_event_not_retryable'}), 409
        return jsonify({'ok': True, 'sync': _email_sync_status(source, email)}), 202

    @bp.get("/api/outlook")
    def api_outlook():
        status = request.args.get("status") or None
        limit = request.args.get("limit", default=500, type=int)
        source = _pool_source_arg()
        q = str(request.args.get("q", default="") or "").strip()
        imported_date = str(request.args.get("imported_date", default="") or "").strip()
        used_date = str(request.args.get("used_date", default="") or "").strip()
        usage = str(request.args.get("usage", default="") or "").strip().lower()
        paged = str(request.args.get("paged", default="") or "").lower() in {"1", "true", "yes"}
        page_arg = request.args.get("page", default=None, type=int)
        page_size_arg = request.args.get("page_size", default=None, type=int)
        page = max(1, int(page_arg or 1))
        page_size = max(1, min(500, int(page_size_arg or limit or 50)))
        result = admin_repository.list_email_pool(
            admin_repository.PageRequest(page=page, page_size=page_size, filters={
                "source": source,
                "q": q,
                "status": status or "",
                "imported_date": imported_date,
                "used_date": used_date,
                "usage": usage,
            })
        )
        if not (paged or page_arg is not None or page_size_arg is not None):
            return jsonify(result["items"])
        return jsonify(result)

    @bp.get("/api/email-derivation/summary")
    def api_email_derivation_summary():
        """保留旧路径的明确下线响应，不再读取历史管理视图。"""
        return _derivation_managed_by_butler()

    @bp.get("/api/email-derivation/allocations")
    def api_email_derivation_allocations():
        return _derivation_managed_by_butler()

    @bp.post("/api/email-derivation/generate")
    def api_email_derivation_generate():
        """旧调用方收到明确迁移提示，不能再修改本地库存。"""
        return _derivation_managed_by_butler()

    @bp.post("/api/email-derivation/status-bulk")
    def api_email_derivation_status_bulk():
        return _derivation_managed_by_butler()

    @bp.get("/api/outlook/secret")
    def api_outlook_secret():
        """按需读取单条邮箱资源，普通列表不会下发敏感凭证或取码地址。"""
        source = str(request.args.get("source") or "outlook").strip()
        email = str(request.args.get("email") or "").strip()
        field = str(request.args.get("field") or "copy_line").strip()
        if not email:
            return jsonify({"ok": False, "error": "email 为空"}), 400
        try:
            value = (local_email_imports.butler_email_secret(email, field) if source == "email_butler"
                     else db.email_pool_secret(source, email, field))
        except LookupError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify({"ok": True, "source": source, "email": email, "field": field, "value": value})

    @bp.post("/api/outlook/secret-bulk")
    def api_outlook_secret_bulk():
        """按需读取当前选择的邮箱素材，避免列表接口批量暴露秘密。"""
        data = request.get_json(silent=True) or {}
        items = data.get("items") or []
        field = str(data.get("field") or "copy_line").strip()
        if not isinstance(items, list) or not items:
            return jsonify({"ok": False, "error": "items 必须是非空数组"}), 400
        if len(items) > 500:
            return jsonify({"ok": False, "error": "单次最多读取 500 条"}), 400
        from core.storage.email.secrets import read_many
        return jsonify(read_many(items, field, default_source=str(data.get("source") or "outlook")))

    @bp.get("/api/domain-pool")
    def api_domain_pool():
        status = request.args.get("status") or None
        limit = request.args.get("limit", default=500, type=int)
        return jsonify(db.list_domain_email_pool(status=status, limit=limit))
