"""原接口的解析、公开投影与共享辅助函数。"""
from __future__ import annotations

import logging
from flask import jsonify
from core import db
from core.storage.email import local_imports as local_email_imports
from core.email.resource_lifetime import normalize_expiry

logger = logging.getLogger("webui.routes.email_pool")
_EMAIL_SYNC_SOURCES = frozenset({'outlook', 'generic_api', 'cloudflare_domain', 'icloud_hide', 'email_butler'})
_EMAIL_SYNC_STATES = frozenset({'pending', 'sending', 'delivered', 'blocked', 'local_only', 'not_required'})


def _derivation_managed_by_butler():
    return jsonify({
        "ok": False,
        "error": "历史子邮箱管理入口已下线，请在邮箱池管理邮箱；子地址生成请到 Email Butler 操作。",
        "reason_code": "email_derivation_managed_by_butler",
    }), 410


def _pool_row_for_source(email: str, source: str) -> dict | None:
    source = str(source or "").strip().lower()
    if source == "generic_api":
        return db.get_generic_api_email_by_email(email)
    if source == "cloudflare_domain":
        return db.get_domain_email_by_email(email)
    if source == "icloud_hide":
        return db.get_icloud_hide_email_by_email(email)
    if source == "email_butler":
        return local_email_imports.get_butler_email(email)
    return db.get_outlook_by_email(email)


def _public_email_sync(value: dict | None) -> dict:
    """同步回执只公开展示字段，连接、凭据和原始请求始终留在服务端。"""
    value = value if isinstance(value, dict) else {}
    state = value.get('state')
    return {
        'state': state if state in _EMAIL_SYNC_STATES else 'not_required',
        'kind': value.get('kind') if value.get('kind') in {'import', 'return'} else '',
        'error_code': str(value.get('error_code') or '')[:120],
        'permanent': value.get('permanent') is True,
        'lease_retained': value.get('lease_retained') is True,
        'message': str(value.get('message') or '')[:300],
    }


def _email_sync_status(source: str, email: str) -> dict:
    from core.email.email_butler import service_facts

    return _public_email_sync(service_facts.sync_status(source, email))


def _pool_import_pending(row: dict | None) -> bool:
    return bool(row and (row.get('status') == 'pending_sync'
        or row.get('service_sync_state') in {'pending', 'sending', 'blocked'}))


def _parse_email_pool_import(text: str, source: str, *, include_account_fields: bool = False, expires_at=None) -> dict:
    """Parse only the fields that belong to an email resource.

    ``include_account_fields`` is retained for old API clients that still send
    ``as_registered``. The new email UI never enables that path.
    """
    source = str(source or "").strip().lower()
    required = 1 if source == "email_butler" else 2 if source == "generic_api" else 4
    records: list[dict] = []
    errors: list[dict] = []
    extra_fields = 0
    total_lines = 0
    for line_no, raw_line in enumerate(str(text or "").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        total_lines += 1
        parts = line.split("----") if "----" in line else line.split("====")
        parts = [part.strip() for part in parts]
        if len(parts) < required:
            errors.append({"line": line_no, "reason": f"需要 {required} 段字段"})
            continue
        email = parts[0]
        if "@" not in email or any(char.isspace() for char in email):
            errors.append({"line": line_no, "reason": "邮箱格式不正确"})
            continue
        if any(not part for part in parts[:required]):
            errors.append({"line": line_no, "reason": "必填字段不能为空"})
            continue
        expected = 3 if source == 'generic_api' and not include_account_fields else required
        if len(parts) > expected:
            extra_fields += len(parts) - expected
        if source == "email_butler":
            try:
                record = {"email": local_email_imports.butler_forward_address(email)}
            except ValueError as exc:
                errors.append({"line": line_no, "reason": str(exc)})
                continue
        elif source == "generic_api":
            record = {"email": email, "code_url": parts[1]}
            if include_account_fields:
                record.update({
                    "access_token": parts[2] if len(parts) > 2 else "",
                    "totp_secret": parts[3] if len(parts) > 3 else "",
                })
        else:
            record = {
                "email": email,
                "password": parts[1],
                "client_id": parts[2],
                "refresh_token": parts[3],
            }
            if include_account_fields:
                record.update({
                    "access_token": parts[4] if len(parts) > 4 else "",
                    "totp_secret": parts[5] if len(parts) > 5 else "",
                })
        lifetime = (parts[2] if source == 'generic_api' and not include_account_fields and len(parts) > 2 else '')
        try:
            record.update(normalize_expiry(lifetime or expires_at, reject_expired=True))
        except ValueError as exc:
            errors.append({'line': line_no, 'reason': str(exc), 'reason_code': str(exc).split(':', 1)[0]})
            continue
        records.append(record)
    return {
        "records": records,
        "errors": errors,
        "total_lines": total_lines,
        "extra_fields": extra_fields,
    }


def _public_butler_import_batch(value):
    """导入失败按本地结果汇总，保留原批次的重跑能力和错误原因。"""
    if not isinstance(value, dict):
        return value
    from copy import deepcopy
    from core.operations.presentation import public_result_status

    result = deepcopy(value)
    counts = dict(result.get('counts') or {})
    unknown = int(counts.get('unknown', result.get('unknown')) or 0)
    if unknown:
        counts['failed'] = int(counts.get('failed', result.get('failed')) or 0) + unknown
        counts['unknown'] = 0
        result.update({'failed': counts['failed'], 'unknown': 0, 'counts': counts})
        result['internal_unknown_count'] = unknown
    original = result.get('status')
    result['status'] = public_result_status(original)
    if unknown and original in {'partial', 'completed'} and not (
        int(counts.get('pending') or 0) or int(counts.get('submitting') or 0)
    ):
        result['status'] = 'partial_success' if int(counts.get('imported') or 0) else 'failed'
    if result['status'] != original:
        result['internal_status'] = original
    return result
