# -*- coding: utf-8 -*-
"""完整邮箱地址、固定收件配置和认证租约的 PostgreSQL 事实仓储。"""
from __future__ import annotations

import json as json
import secrets as secrets
import string as string
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any as Any
from typing import Callable as Callable

from core.storage import postgres as postgres_store  # noqa: F401
from core.storage import records as record_store
from core.storage.email.allocation_contracts import (  # noqa: F401
    DEFAULT_MAX_CHILDREN,
    DEFAULT_TAG_LENGTH,
    EmailDerivationError,
    OtpLeaseBusy,
    StaleOtpFence,
)
from core.storage.email.allocation_inventory import (  # noqa: F401
    _bind_business,
    allocate_address,
    claim_address,
    inventory_eligibility,
    update_inventory_status,
)
from core.storage.email.allocation_records import (  # noqa: F401
    _new_address,
    address_is_taken,
    allocation_filters,
    allocation_summary,
    configure_parent,
    create_inbox_profile,
    find_allocation,
    get_allocation,
    get_inbox_profile,
    get_parent,
    list_allocations,
    list_inbox_profiles,
    mark_allocation_state,
    parent_allocation_counts,
    retire_inbox_profile,
)
from core.storage.email.otp_requests import (  # noqa: F401
    _update_otp,
    acquire_otp_request,
    find_active_otp_request,
    finish_otp_request,
    get_otp_request,
    list_otp_requests,
    record_otp_candidate,
    record_otp_submission,
    renew_otp_lease,
    update_otp_send,
)

_PARENT_TABLES = {
    "icloud_hide": record_store.ICLOUD_HIDE_POOL,
    "outlook": record_store.OUTLOOK_POOL,
    "cloudflare_domain": record_store.DOMAIN_POOL,
    "generic_api": record_store.GENERIC_API_POOL,
}
_STATES = {"available", "disabled", "reserved", "used", "replaced", "retired"}
_SECRET_KEYS = {"password", "secret", "token", "cookie", "code", "otp", "body", "raw_message", "access_token", "refresh_token"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _expires(seconds: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=max(1, int(seconds)))).isoformat(timespec="microseconds")


def normalize_address(address: str) -> str:
    """仅规范大小写和空白，保留点号及完整标签。"""
    return str(address or "").strip().lower()


@contextmanager
def _connection(conn=None):
    if conn is not None:
        yield conn
    else:
        with record_store.transaction() as own:
            yield own


def _metadata(value: dict | None) -> dict:
    """新账本不接受验证码、原文或凭据副本。"""
    def inspect(item):
        if isinstance(item, dict):
            for key, child in item.items():
                lowered = str(key).lower()
                if lowered in _SECRET_KEYS or any(lowered.endswith("_" + part) for part in ("password", "secret", "token", "cookie", "otp")):
                    raise ValueError("邮箱地址账本不能保存密钥、验证码或邮件原文")
                inspect(child)
        elif isinstance(item, (tuple, list)):
            for child in item:
                inspect(child)
    result = dict(value or {})
    inspect(result)
    return result


def _parent_table(source: str):
    try:
        return _PARENT_TABLES[str(source)]
    except KeyError:
        raise ValueError(f"邮箱来源不支持持久母资源：{source}") from None


# 分配状态为业务值集合，不携带数据表或查询能力。
ALLOCATION_STATES = frozenset(_STATES)
