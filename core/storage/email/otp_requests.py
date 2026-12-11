"""完整地址认证租约、并发围栏及验证码取件提交事实。"""
from __future__ import annotations

from typing import Any

from core.storage import records as record_store
from core.storage.email.allocation_contracts import (
    OtpLeaseBusy,
    StaleOtpFence,
)


def get_otp_request(request_id: int, *, conn=None) -> dict | None:
    return record_store.get_row(record_store.EMAIL_OTP_REQUESTS, request_id, conn=conn)


def find_active_otp_request(address: str, *, conn=None) -> dict | None:
    from core.storage.email import address_allocations as legacy

    rows = record_store.list_rows(record_store.EMAIL_OTP_REQUESTS, where="address_key = %s AND state = 'active'",
                                  params=(legacy.normalize_address(address),), order_by="id DESC", limit=1, conn=conn)
    return rows[0] if rows else None


def list_otp_requests(address: str, *, limit: int = 100, conn=None) -> list[dict]:
    from core.storage.email import address_allocations as legacy

    return record_store.list_rows(record_store.EMAIL_OTP_REQUESTS, where="address_key = %s", params=(legacy.normalize_address(address),),
                                  order_by="id DESC", limit=limit, conn=conn)


def acquire_otp_request(*, address: str, owner_kind: str, owner_id: Any,
                        address_binding_id: int | None = None, attempt_id: int | None = None,
                        challenge_id: str = "", new_generation: bool = True, lease_seconds: int = 120,
                        execution_token: str = "", conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    address_key = legacy.normalize_address(address)
    if not address_key or not owner_kind or str(owner_id or "") == "":
        raise ValueError("认证租约必须提供完整地址和业务归属")
    with legacy._connection(conn) as current:
        record_store.advisory_xact_lock(current, f"email-otp-address:{address_key}")
        if address_binding_id is not None:
            binding = legacy.get_allocation(address_binding_id, conn=current)
            if not binding or binding["address_norm"] != address_key:
                raise ValueError("认证请求与完整地址绑定不一致")
        previous_rows = legacy.list_otp_requests(address_key, limit=1, conn=current)
        previous = previous_rows[0] if previous_rows else None
        active = legacy.find_active_otp_request(address_key, conn=current)
        same_owner = active and (active["owner_kind"], active["owner_id"]) == (owner_kind, str(owner_id))
        if active and active["lease_expires_at"] > legacy._now() and (not same_owner or execution_token != active["execution_token"]):
            raise OtpLeaseBusy("该完整邮箱已有活跃认证执行")
        fence = max(int(previous["fence"]) if previous else 0, int(active["fence"]) if active else 0) + 1
        if active and same_owner and not new_generation:
            if challenge_id and challenge_id != active["challenge_id"]:
                raise ValueError("复用认证请求时 challenge 必须保持一致")
            record_store.patch_row(record_store.EMAIL_OTP_REQUESTS, active["id"], {
                "execution_token": execution_token or legacy.secrets.token_hex(16), "fence": fence,
                "lease_expires_at": legacy._expires(lease_seconds),
            }, conn=current)
            return legacy.get_otp_request(active["id"], conn=current)
        if active:
            record_store.patch_row(record_store.EMAIL_OTP_REQUESTS, active["id"], {"state": "superseded", "lease_expires_at": legacy._now()}, conn=current)
        generation = int(previous["send_generation"]) + 1 if previous else 1
        request_id = record_store.insert_row(record_store.EMAIL_OTP_REQUESTS, {
            "address_key": address_key, "address_binding_id": address_binding_id, "owner_kind": owner_kind,
            "owner_id": str(owner_id), "attempt_id": attempt_id, "challenge_id": challenge_id or legacy.secrets.token_hex(16),
            "send_generation": generation, "requested_at": legacy._now(), "send_state": "prepared", "state": "active",
            "submission_state": "not_started", "execution_token": execution_token or legacy.secrets.token_hex(16),
            "fence": fence, "lease_expires_at": legacy._expires(lease_seconds),
        }, conn=current)
        return legacy.get_otp_request(request_id, conn=current)


def _update_otp(request_id, *, execution_token, fence, changes, conn=None):
    from core.storage.email import address_allocations as legacy

    with legacy._connection(conn) as current:
        row = record_store.get_row(record_store.EMAIL_OTP_REQUESTS, request_id, conn=current, for_update=True)
        if not row or row["state"] != "active" or row["execution_token"] != execution_token or int(row["fence"]) != int(fence) or row["lease_expires_at"] <= legacy._now():
            raise StaleOtpFence("认证执行资格已经失效")
        record_store.patch_row(record_store.EMAIL_OTP_REQUESTS, request_id, changes, conn=current)
        return legacy.get_otp_request(request_id, conn=current)


def renew_otp_lease(request_id: int, *, execution_token: str, fence: int, lease_seconds: int = 120, conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    return legacy._update_otp(request_id, execution_token=execution_token, fence=fence,
                       changes={"lease_expires_at": legacy._expires(lease_seconds)}, conn=conn)


def update_otp_send(request_id: int, *, execution_token: str, fence: int, send_state: str,
                    cursor: dict | None = None, conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    if send_state not in {"prepared", "sent", "request_unknown", "failed"}:
        raise ValueError("未知发码状态")
    changes = {"send_state": send_state}
    if cursor is not None:
        changes["cursor"] = legacy._metadata(cursor)
    return legacy._update_otp(request_id, execution_token=execution_token, fence=fence, changes=changes, conn=conn)


def record_otp_candidate(request_id: int, *, execution_token: str, fence: int, message_key: str,
                         evidence: dict | None = None, cursor: dict | None = None, conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    if not str(message_key or "").strip():
        raise ValueError("验证码候选必须具有稳定消息标识")
    changes = {"candidate_message_key": message_key, "candidate_evidence": legacy._metadata(evidence)}
    if cursor is not None:
        changes["cursor"] = legacy._metadata(cursor)
    with legacy._connection(conn) as current:
        row = record_store.get_row(record_store.EMAIL_OTP_REQUESTS, request_id, conn=current, for_update=True)
        if row and row.get("candidate_message_key") and row["candidate_message_key"] != message_key and row["submission_state"] in {"started", "result_unknown"}:
            raise ValueError("提交结果未明确前不能替换原验证码候选事实")
        return legacy._update_otp(request_id, execution_token=execution_token, fence=fence, changes=changes, conn=current)


def record_otp_submission(request_id: int, *, execution_token: str, fence: int, submission_state: str, conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    if submission_state not in {"offered", "started", "confirmed", "result_unknown", "rejected"}:
        raise ValueError("未知验证码提交状态")
    changes = {"submission_state": submission_state}
    if submission_state == "confirmed":
        changes.update(state="confirmed", lease_expires_at=legacy._now())
    return legacy._update_otp(request_id, execution_token=execution_token, fence=fence, changes=changes, conn=conn)


def finish_otp_request(request_id: int, *, execution_token: str, fence: int, state: str = "confirmed", conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    if state not in {"confirmed", "invalid", "cancelled", "expired"}:
        raise ValueError("未知认证请求终态")
    return legacy._update_otp(request_id, execution_token=execution_token, fence=fence,
                       changes={"state": state, "lease_expires_at": legacy._now()}, conn=conn)
