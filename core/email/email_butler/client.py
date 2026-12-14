# -*- coding: utf-8 -*-
"""Email Butler v2 业务适配；历史完整身份保持固定归属。"""
from __future__ import annotations

from core.email.mailbox_wait import bounded_sleep, cooperative_checkpoint, cooperative_poll_limit
import hashlib
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from config import email as _email_cfg
from core.email.otp import extract_otp

logger = logging.getLogger('core.email_butler_client')

_OTP_RE = re.compile(r"^\d{6}$")
_INBOUND_WAIT_CHUNK_SECONDS = 75
_TRANSIENT_INBOUND_ERROR_MARKERS = (
    "ConnectionError",
    "ConnectTimeout",
    "ReadTimeout",
    "SSLError",
    "Timeout",
    "HTTP 408",
    "HTTP 425",
    "HTTP 429",
    "HTTP 500",
    "HTTP 502",
    "HTTP 503",
    "HTTP 504",
    "HTTP 520",
    "HTTP 522",
    "HTTP 523",
    "HTTP 524",
)


class EmailButlerClientError(RuntimeError):
    """Email Butler 连接、租用或收信失败。"""
    def __init__(self, message: str, *, status_code: int | None = None, error_code: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.definite_rejection = status_code is not None and 400 <= status_code < 500 and status_code != 408


class EmailButlerClaimUnknown(EmailButlerClientError):
    """The claim may have committed remotely; only the same intent may recover it."""
    request_unknown = True


class EmailButlerIntentLocked(EmailButlerClientError):
    """An existing intent cannot switch address, owner or provider."""
    identity_locked = True


@dataclass
class EmailButlerAccount:
    email: str
    mailbox_id: str
    lease_id: str = ""
    leased_until: str = ""
    provider: str = ""
    mailbox_email: str = ""
    recipient_mode: str = ""
    strict_family: bool = False
    api_base: str | None = None
    api_key: str | None = field(default=None, repr=False)
    acquisition_id: str = ""
    identity_type: str = "primary"
    parent_email: str = ""
    identity_id: str = ""
    credential_ref: str = ""
    client_id: str = ""
    api_version: int = 2


_CONTEXT_CACHE: dict[str, EmailButlerAccount] = {}
_RECIPIENT_CAPABILITY_CACHE: dict[tuple[str, str], float] = {}
_RECIPIENT_CAPABILITY = "inbound.recipient_evidence.v1"
_RECIPIENT_MODE = "forwarded_exact_v1"


def _cache_key(email: str) -> str:
    return str(email or "").strip().lower()


def _api_base(override: str | None = None) -> str:
    base = str(
        override if override is not None else getattr(_email_cfg, "EMAIL_BUTLER_API_BASE", "") or ""
    ).strip()
    if not base:
        raise EmailButlerClientError("Email Butler API 地址未配置，请填写 /v2 根地址。")
    return base.rstrip("/")


def _api_key(override: str | None = None) -> str:
    key = str(
        override if override is not None else getattr(_email_cfg, "EMAIL_BUTLER_API_KEY", "") or ""
    ).strip()
    if not key:
        raise EmailButlerClientError("Email Butler API Key 未配置。")
    return key


def _request_timeout() -> int:
    return max(3, int(getattr(_email_cfg, "EMAIL_BUTLER_REQUEST_TIMEOUT", 20) or 20))


def _request(method: str, path: str, **kwargs) -> dict:
    """旧合同仅保留可定位错误，禁止向退役接口提交业务写入。"""
    raise EmailButlerClientError("api_version_retired: 请使用 Email Butler v2 租约接口",
                                 status_code=410, error_code="api_version_retired")


def test_connection(*, api_base: str | None = None, api_key: str | None = None) -> dict:
    """只读验证 v2 身份及现有、新导入各自所需的权限。"""
    from core.email.email_butler import v2
    try:
        who = v2.me(api_base=_api_base(api_base), api_key=_api_key(api_key), timeout=_request_timeout())
    except v2.ButlerV2Error as exc:
        raise _v2_error(exc) from exc
    services, permissions = who['allowed_services'], who['permissions']
    if services != '*' and not {'openai', '*'}.intersection(services):
        raise EmailButlerClientError('service_not_allowed: 当前 Key 未授权 openai 服务',
                                     status_code=403, error_code='service_not_allowed')
    required = {'leases.read', 'codes.read', 'leases.release', 'leases.create', 'leases.long_term'}
    missing = sorted(required.difference(permissions)) if '*' not in permissions else []
    return {'ok': True, 'ready': not missing, 'api_version': 2, 'name': who.get('name') or '',
            'consumer': who['client_id'], 'service': 'openai', 'permissions': permissions,
            'capabilities': permissions, 'missing_permissions': missing,
            'api_base': v2.normalize_base(_api_base(api_base)), 'limits': who['limits']}


def _signal_result(payload: dict, target: str, *, strict_family: bool, mailbox_email: str) -> dict:
    try:
        code = int(payload.get("code") or 200)
    except (ValueError, TypeError):
        raise EmailButlerClientError("signal_receipt_invalid: 邮件信号扫描状态无效") from None
    if payload.get("ok") is False or code >= 400:
        error = str(payload.get("error_code") or "signal_scan_failed")
        raise EmailButlerClientError(f"{error}: {str(payload.get('error') or payload.get('message') or '邮件信号扫描未完成')[:300]}")
    signal = payload.get("signal")
    if not isinstance(signal, dict) or not isinstance(signal.get("detected"), bool):
        raise EmailButlerClientError("signal_receipt_invalid: 邮件信号扫描缺少明确结果")
    if strict_family:
        _validate_recipient_match(payload, target, True, mailbox_email)
        if signal["detected"]:
            _validate_recipient_receipt(payload, target, True, mailbox_email)
    return {
        "ok": True,
        "detected": signal["detected"],
        "checked_at": str(payload.get("checked_at") or ""),
        "received_at": str(signal.get("received_at") or ""),
        "subject": str(signal.get("subject") or "")[:300],
        "sender": str(signal.get("from") or "")[:200],
        "message_id": str(signal.get("message_id") or "")[:300],
        "confidence": str(signal.get("confidence") or "none"),
    }


def _signal_request(*, lookback_days: int, strict_family: bool, mailbox_email: str) -> dict:
    result = {
        "signal_type": "openai_account_deactivation",
        "lookback_days": max(1, min(int(lookback_days or 120), 365)),
        "folders": ["inbox", "junk"],
    }
    if strict_family:
        if not mailbox_email.partition("@")[0] or not mailbox_email.partition("@")[2]:
            raise EmailButlerClientError("mailbox_mismatch: 严格信号扫描必须指定最终收件箱")
        result.update(recipient_mode=_RECIPIENT_MODE, strict_family=True, mailbox_email=mailbox_email)
    return result


def scan_openai_deactivation(email: str, *, lookback_days: int = 120,
                            api_base: str | None = None, api_key: str | None = None,
                            mailbox_email: str = "", strict_family: bool = False) -> dict:
    """v2 公开接口没有邮件信号扫描，不能用验证码结果推断账号存活。"""
    raise EmailButlerClientError('signal_scan_unsupported: Email Butler v2 未提供封号邮件扫描接口',
                                 error_code='signal_scan_unsupported')


def scan_openai_deactivation_bulk(emails: list[str], *, lookback_days: int = 120,
                                 api_base: str | None = None, api_key: str | None = None,
                                 mailbox_email: str, strict_family: bool = True) -> dict[str, dict]:
    """逐地址明确不支持扫描，不伪造阴性结果。"""
    return {_cache_key(email): {'ok': False, 'error_code': 'signal_scan_unsupported',
            'error': 'Email Butler v2 未提供封号邮件扫描接口'} for email in emails}


from .client_contexts import (
    _mailbox_account as _mailbox_account,
    _account_from_legacy_intent as _account_from_legacy_intent,
    restore_local_account as restore_local_account,
    original_handoff_acquisition as original_handoff_acquisition,
    pick_local_account as pick_local_account,
    pick_account as pick_account,
    get_account_context as get_account_context,
    active_mailbox_leases as active_mailbox_leases,
    restore_account_context as restore_account_context,
)

from .client_profiles import (
    _outcome_for_status as _outcome_for_status,
    _hme_profile_key as _hme_profile_key,
    _persist_hme_context as _persist_hme_context,
    _restore_hme_context as _restore_hme_context,
    report_hme_identity as report_hme_identity,
    _return_account_context as _return_account_context,
    return_account as return_account,
    release_account as release_account,
)

from .client_otp import (
    _message_otp as _message_otp,
    _is_transient_inbound_error as _is_transient_inbound_error,
    _require_recipient_capability as _require_recipient_capability,
    _validate_recipient_match as _validate_recipient_match,
    _validate_recipient_receipt as _validate_recipient_receipt,
    fetch_inbound_otp as fetch_inbound_otp,
    fetch_latest_otp as fetch_latest_otp,
    _v2_error as _v2_error,
    _fetch_v2_otp as _fetch_v2_otp,
)
