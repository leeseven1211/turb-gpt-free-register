"""本地及远程导入接口。"""
from __future__ import annotations

from flask import jsonify, request
from core.storage import admin_repository
from core import db
from core.storage.email import local_imports as local_email_imports
from webui.runtime import WebUIContext
from webui.routes.email_pool_routes.common import _parse_email_pool_import, _public_butler_import_batch, logger


def register_imports_routes(bp, context: WebUIContext):
    logger = context.logger

    @bp.post("/api/outlook/import-preview")
    def api_outlook_import_preview():
        """Validate an email resource paste and report duplicates before writing."""
        data = request.get_json(silent=True) or {}
        source = str(data.get("source") or data.get("type") or "").strip().lower()
        if source not in ("outlook", "generic_api", "email_butler"):
            return jsonify({"ok": False, "error": "请选择 Outlook、通用 API 或 Butler 邮箱来源"}), 400
        parsed = _parse_email_pool_import(data.get("text") or "", source, expires_at=data.get('expires_at'))
        if parsed["total_lines"] > 5000:
            return jsonify({"ok": False, "error": "单次最多预览 5000 行邮箱"}), 400
        emails = [record["email"].lower() for record in parsed["records"]]
        seen: set[str] = set()
        duplicate_count = 0
        for email in emails:
            if email in seen:
                duplicate_count += 1
            seen.add(email)
        existing = admin_repository.email_pool_existing_emails(source, seen)
        unique_valid = len(seen)
        return jsonify({
            "ok": True,
            "source": source,
            "total_lines": parsed["total_lines"],
            "valid": len(parsed["records"]),
            "invalid": len(parsed["errors"]),
            "invalid_rows": parsed["errors"][:100],
            "duplicate_in_input": duplicate_count,
            "existing": len(existing),
            "new": max(0, unique_valid - len(existing)),
            "extra_fields": parsed["extra_fields"],
        })

    def _butler_import_action(action, *args, body=False, batch=False, status=200):
        """Keep import failures safe; remote credentials never reach the browser."""
        from core.email.email_butler import manual_import as service, v2

        messages = {
            'invalid_request_id': '导入请求编号无效，请重新预览。',
            'invalid_preview_token': '预览编号无效，请重新预览。',
            'invalid_batch_id': '导入批次编号无效。',
            'invalid_import_count': '导入数量须为大于 0 的整数。',
            'unsupported_import_type': '请选择当前支持的邮箱类型。',
            'invalid_import_domain': '请检查域名筛选。',
            'invalid_import_group': '请检查分组筛选。',
            'butler_configuration_required': '请先配置 Butler /v2 连接地址和 API Key。',
            'butler_filter_unsupported': '新版 Butler 按来源和数量分配邮箱，请清除旧筛选后重新预览。',
            'butler_availability_invalid': 'Butler 可用数量响应无效，请稍后重新预览。',
            'handoff_contract_unsupported': '当前 Butler 连接不支持所需的领取和收码方式，请检查连接配置。',
            'import_preview_not_found': '预览不存在，请重新预览。',
            'import_preview_expired': '预览已过期，请重新预览。',
            'import_preview_empty': '本次预览没有可导入的邮箱。',
            'import_snapshot_conflict': '连接配置已变化，请重新预览。',
            'import_request_conflict': '原请求已关联其他预览，请保留原编号恢复。',
            'import_batch_not_found': '找不到原导入批次，请保留编号核对。',
        }

        if body:
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                return jsonify({"ok": False, "error": "请提交 JSON 对象", "code": "invalid_body", "error_code": "invalid_body"}), 400
            args = (data,)
        try:
            result = getattr(service, action)(*args)
            if batch:
                result = _public_butler_import_batch(result)
            return jsonify({"ok": True, "batch": result} if batch else result), status
        except v2.ButlerV2Error as exc:
            remote_messages = {
                'permission_denied': '当前 Butler Key 缺少所需权限，请检查租约读取和长期租用授权。',
                'service_not_allowed': '当前 Butler Key 无权使用 OpenAI 服务。',
                'invalid_api_key': 'Butler Key 无效或已停用，请检查连接配置。',
                'no_inventory': 'Butler 当前没有符合条件的可租邮箱。',
                'service_unavailable': 'Butler 已暂停此服务的新租用。',
                'api_version_retired': '当前 Butler 接口版本已经退役，请核对 /v2 地址。',
            }
            upstream = getattr(exc, 'status_code', None)
            response_status = upstream if isinstance(upstream, int) and 400 <= upstream < 600 else 502
            if response_status == 401:
                # 上游 Key 失效不等于当前 Turb 登录会话失效。
                response_status = 502
            return jsonify({'ok': False, 'error': remote_messages.get(exc.error_code,
                'Butler 请求未确认，请保留原请求后重试。'), 'code': exc.error_code,
                'error_code': exc.error_code, 'retryable': exc.retryable,
                'request_unknown': exc.request_unknown, 'upstream_status': upstream}), response_status
        except service.RemoteError as exc:
            return jsonify({"ok": False, "error": "暂时无法读取 Butler，请稍后重试。", "code": "butler_unavailable", "error_code": "butler_unavailable"}), 502
        except LookupError as exc:
            code = str(exc).partition(':')[0]
            code = code if code in messages else 'import_not_found'
            return jsonify({"ok": False, "error": messages.get(code, '找不到原导入记录，请保留编号核对。'), "code": code, "error_code": code}), 404
        except ValueError as exc:
            code = str(exc).partition(':')[0]
            code = code if code in messages else 'import_invalid_request'
            conflict = code in {"import_request_conflict", "import_snapshot_conflict"}
            return jsonify({"ok": False, "error": messages.get(code, '导入条件无效，请检查选项或重新预览。'), "code": code, "error_code": code}), 409 if conflict else 400
        except Exception as exc:
            logger.error("Butler manual import action %s failed (%s)", action, type(exc).__name__)
            return jsonify({"ok": False, "error": "导入处理发生内部异常，请保留当前批次后重试", "code": "import_internal_error", "error_code": "import_internal_error"}), 500

    @bp.get("/api/email-butler/import-options")
    def api_butler_import_options():
        return _butler_import_action('options')

    @bp.post("/api/email-butler/import-preview")
    def api_butler_import_preview():
        return _butler_import_action('preview', body=True)

    @bp.post("/api/email-butler/imports")
    def api_butler_import_create():
        return _butler_import_action('create', body=True, batch=True, status=202)

    @bp.get("/api/email-butler/imports/<batch_id>")
    def api_butler_import_status(batch_id):
        return _butler_import_action('get', batch_id, batch=True)

    @bp.post("/api/email-butler/imports/<batch_id>/retry")
    def api_butler_import_retry(batch_id):
        return _butler_import_action('retry', batch_id, batch=True, status=202)

    @bp.post("/api/email-butler/imports/<batch_id>/cancel")
    def api_butler_import_cancel(batch_id):
        return _butler_import_action('cancel', batch_id, batch=True)

    @bp.post("/api/outlook/import")
    def api_outlook_import():
        """
        粘贴文本导入邮箱资源。
        Outlook：email----password----clientId----refreshToken
        通用 API：email----code_url[----expires_at（带时区 ISO8601）]
        分隔符兼容 ---- 与 ====。
        """
        data = request.get_json(silent=True) or {}
        source = (data.get("source") or data.get("type") or "").strip().lower()
        if source not in ("outlook", "generic_api", "email_butler"):
            return jsonify({"ok": False, "error": "导入时请选择具体类型：Outlook、通用 API 或 Butler 邮箱"}), 400
        text = data.get("text") or ""
        # Old API clients may still send as_registered; keep the compatibility
        # path while the current UI always imports resources only.
        as_registered = bool(data.get("as_registered", False))
        if as_registered and data.get('expires_at'):
            return jsonify({'ok': False, 'error': '邮箱有效期仅用于资源导入；已注册账号兼容导入不支持批次邮箱有效期'}), 400
        if source == "email_butler" and as_registered:
            return jsonify({"ok": False, "error": "Butler 邮箱仅导入本地资源，不导入为已注册账号"}), 400
        parsed = _parse_email_pool_import(text, source, include_account_fields=as_registered, expires_at=data.get('expires_at'))
        records = parsed["records"]
        if parsed["total_lines"] > 5000:
            return jsonify({"ok": False, "error": "单次最多导入 5000 行邮箱"}), 400
        if not records:
            need = ("每行一个已租用的完整邮箱地址" if source == "email_butler" else
                    "2 段：邮箱----取码地址" if source == "generic_api" else "4 段：email----password----clientId----refreshToken")
            error = parsed['errors'][0]['reason'] if parsed['errors'] else f"未解析到有效邮箱行（需 {need}，---- 或 ==== 分隔）"
            return jsonify({"ok": False, "error": error, 'invalid_rows': parsed['errors'][:100]}), 400
        try:
            if as_registered:
                inserted, skipped = db.import_registered_email_accounts(records, source=source)
            elif source == "email_butler":
                inserted, skipped = local_email_imports.import_resources(records, source=source)
            elif source == "generic_api":
                inserted, skipped = db.import_generic_api_emails(records)
            else:
                inserted, skipped = db.import_outlook_accounts(records)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        except Exception as exc:
            from core.email.email_butler.v2 import ButlerV2Error
            if not isinstance(exc, ButlerV2Error):
                raise
            return jsonify({'ok': False, 'error': '原邮箱租约未确认，请保留完整地址后重试。',
                'code': exc.error_code, 'error_code': exc.error_code,
                'upstream_status': exc.status_code, 'retryable': exc.retryable}), 502
        from core.email.email_butler import service_facts
        return jsonify({
            "ok": True,
            "inserted": inserted,
            "skipped": skipped,
            "parsed": len(records),
            'accepted_count': inserted,
            'pending_sync_count': service_facts.pending_count(source, [item['email'] for item in records]),
            "as_registered": as_registered,
            "invalid": len(parsed["errors"]),
            "invalid_rows": parsed['errors'][:100],
            "extra_fields": parsed["extra_fields"],
        })
