# -*- coding: utf-8 -*-
"""邮箱子地址的生成、持久恢复及收件链路解析。"""
from __future__ import annotations

import hashlib
import os
import threading
from typing import Any

from config import email as email_config
from core.email.derivation_policy import _SUPPORTED_SOURCES as _SUPPORTED_SOURCES
from core.email.derivation_policy import enabled_for as enabled_for, policy_snapshot as policy_snapshot, use_policy as use_policy
from core.email.derivation_profiles import _butler_locator_valid, _inventory_profile_usable, _profile_credentials
from core.email.derivation_summaries import capacity_summary as capacity_summary, generation_capacity_summary as generation_capacity_summary
from core.email.derivation_summaries import list_allocations as list_allocations, public_summary as public_summary
from core.storage import records as record_store
from core.storage.email import address_allocations as store, allocation_reads

_PROFILE_LOCK = threading.RLock()
EmailDerivationError = store.EmailDerivationError


def find_binding(address: str) -> dict | None:
    raw = str(address or "").strip()
    # 首期账本只生成 plus_tag；历史原地址保持既有读路径与连接开销。
    if not raw or "+" not in raw.rsplit("@", 1)[0]:
        return None
    return store.find_allocation(address=raw)


def _save_profile_secret(reference: str, password: str) -> None:
    """收件账号变化后仍在数据库保留原引用和旧版本密钥。"""
    from config.env_loader import env_file_lock
    from config.runtime import read_persisted_values, write_persisted_values

    with _PROFILE_LOCK, env_file_lock():
        persisted = read_persisted_values()
        if persisted.get(reference) != password:
            write_persisted_values({reference: password})
        os.environ[reference] = password


def _forward_profile() -> dict:
    if str(getattr(email_config, "ICLOUD_HME_INBOX_MODE", "sidecar")) == "forward_butler":
        base = str(getattr(email_config, "EMAIL_BUTLER_API_BASE", "") or "").strip().rstrip("/")
        mailbox = str(getattr(email_config, "ICLOUD_HME_FORWARD_IMAP_EMAIL", "") or "").strip().lower()
        key = str(getattr(email_config, "EMAIL_BUTLER_API_KEY", "") or "").strip()
        if not _butler_locator_valid({"api_base": base, "mailbox_email": mailbox}) or not key:
            raise RuntimeError("子地址收件链路缺少完整 Butler API 地址、Key 或最终收件箱")
        identity = hashlib.sha256(f"butler:{base}:{mailbox}".encode()).hexdigest()
        version = hashlib.sha256(f"{identity}:{key}".encode()).hexdigest()
        reference = f"EMAIL_DERIVATION_BUTLER_SECRET_{version[:20].upper()}"
        _save_profile_secret(reference, key)
        return store.create_inbox_profile(
            inbox_key=f"butler:{identity}", connector="forward_butler", credential_ref=reference,
            inbox_locator={"api_base": base, "mailbox_email": mailbox},
            data={"evidence_rules_version": 1, "require_recipient_evidence": True},
        )
    if str(getattr(email_config, "ICLOUD_HME_INBOX_MODE", "sidecar")) != "forward_imap":
        raise RuntimeError("当前 iCloud 收件连接器尚未声明子地址隔离能力，请使用 Gmail IMAP 或严格 Butler 链路")
    server = str(getattr(email_config, "ICLOUD_HME_FORWARD_IMAP_SERVER", "imap.gmail.com") or "").strip()
    try:
        port = int(getattr(email_config, "ICLOUD_HME_FORWARD_IMAP_PORT", 993) or 993)
    except (TypeError, ValueError) as exc:
        raise RuntimeError("子地址收件链路的 IMAP 端口无效") from exc
    if not 1 <= port <= 65535:
        raise RuntimeError("子地址收件链路的 IMAP 端口须为 1–65535")
    username = str(getattr(email_config, "ICLOUD_HME_FORWARD_IMAP_EMAIL", "") or "").strip()
    password = str(getattr(email_config, "ICLOUD_HME_FORWARD_IMAP_PASSWORD", "") or "").replace(" ", "").strip()
    if not server or not username or not password:
        raise RuntimeError("子地址收件链路缺少 Gmail IMAP 配置")
    identity = hashlib.sha256(f"imap:{server.lower()}:{port}:{username.lower()}".encode()).hexdigest()
    version = hashlib.sha256(f"{identity}:{password}".encode()).hexdigest()
    reference = f"EMAIL_DERIVATION_IMAP_SECRET_{version[:20].upper()}"
    _save_profile_secret(reference, password)
    return store.create_inbox_profile(
        inbox_key=f"imap:{identity}", connector="forward_imap", credential_ref=reference,
        inbox_locator={"server": server, "port": port, "email": username, "folder": "INBOX"},
        data={"evidence_rules_version": 1},
    )


def _outlook_profile(parent: dict, conn) -> dict:
    return store.create_inbox_profile(
        inbox_key=f"outlook-pool:{int(parent['id'])}", connector="outlook",
        credential_ref=f"parent:outlook:{int(parent['id'])}",
        inbox_locator={"parent_id": int(parent["id"]), "email": str(parent.get("email") or "")},
        data={"evidence_rules_version": 1}, conn=conn,
    )


def acquire_address(
    source: str, *, owner_kind: str | None, owner_id: Any,
    acquisition_id: str | None, job_id: int | None = None,
    attempt_id: int | None = None, policy: dict | None = None,
) -> str:
    """同一意图恢复原身份；新意图只领取已生成人工库存。"""
    if not owner_kind or owner_id is None or not str(acquisition_id or "").strip():
        raise EmailDerivationError("email_derivation_identity_conflict", "子地址领取缺少持久业务意图")
    previous = store.find_allocation(acquisition_id=str(acquisition_id))
    if not previous:
        raise EmailDerivationError("email_derivation_source_disabled",
            "子邮箱领取已统一到 Email Butler，请使用 Butler 邮箱来源；本地仅恢复历史身份")
    if source not in _SUPPORTED_SOURCES:
        raise EmailDerivationError("email_derivation_source_unsupported", "该邮箱连接器尚未声明子地址的精确取码及持久恢复能力")
    account_id = str(getattr(email_config, "ICLOUD_HME_ACCOUNT_ID", "") or "").strip()
    allocation = store.claim_address(
        source=source, acquisition_id=str(acquisition_id), owner_kind=owner_kind, owner_id=owner_id,
        job_id=job_id, attempt_id=attempt_id,
        account_ids=[account_id] if source == "icloud_hide" and account_id else None,
        profile_validator=lambda profile: _inventory_profile_usable(profile, source),
    )
    if not allocation:
        raise EmailDerivationError("email_derivation_inventory_empty", "可领取子地址库存不足，请先生成或恢复可用库存后重跑原任务")
    return str(allocation["address"])


def generate_inventory(source: str, count: int, request_id: str, parent_id: int | None = None) -> dict:
    """人工生成无业务归属库存；请求重试先恢复原结果，再考虑上游准备。"""
    source = str(source or "").strip().lower()
    if source not in _SUPPORTED_SOURCES:
        raise EmailDerivationError("email_derivation_source_unsupported", "该来源尚未支持精确子地址库存")
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 1000:
        raise EmailDerivationError("email_derivation_request_conflict", "生成数量必须是 1–1000 的整数")
    request_id = str(request_id or "").strip()
    if not request_id or len(request_id) > 200 or (parent_id is not None and (isinstance(parent_id, bool) or not isinstance(parent_id, int) or parent_id < 1)):
        raise EmailDerivationError("email_derivation_request_conflict", "生成请求身份或母资源编号无效")
    request = {"request_id": request_id, "source": source, "count": count, "parent_id": parent_id}
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"email-address-generation-request:{request_id}")
        saved_request = allocation_reads.read_generation_request(request_id, conn=conn)
        if saved_request:
            if (saved_request["source"], int(saved_request["requested"]), saved_request.get("parent_id")) != (source, count, parent_id):
                raise EmailDerivationError("email_derivation_request_conflict", "该生成请求已用于不同来源、数量或母资源")
            result = dict(saved_request["result"])
            result["reused"] = int(result["created"]) + int(result["reused"])
            result["created"] = 0
            return result
        previous = allocation_reads.read_legacy_generation_allocations(request_id, conn=conn)
        if previous:
            if any(row.get("generation_request") != request for row in previous):
                raise EmailDerivationError("email_derivation_request_conflict", "该生成请求已用于不同来源、数量或母资源")
            failure = previous[0].get("generation_result") or {}
            return _generation_result(count, created=0, reused=len(previous), failure=failure)
        raise EmailDerivationError("email_derivation_source_disabled",
            "子邮箱生成和库存管理已统一到 Email Butler，请前往 Butler 管理")


def _generation_result(requested: int, *, created: int, reused: int, failure: dict | None = None) -> dict:
    shortfall = max(0, requested - created - reused)
    failure = failure or {}
    return {"requested": requested, "created": created, "reused": reused, "shortfall": shortfall,
        "reason_code": failure.get("reason_code", "email_derivation_capacity_exhausted") if shortfall else "",
        "reason": failure.get("reason", "合格母资源的累计生成额度已用完") if shortfall else ""}


def update_inventory_status(ids: list[int], state: str) -> dict:
    if not isinstance(ids, list) or not ids or len(ids) > 1000 or any(isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in ids):
        raise EmailDerivationError("email_derivation_request_conflict", "请选择 1–1000 个有效子地址编号")
    raise EmailDerivationError("email_derivation_source_disabled",
        "子邮箱库存管理已统一到 Email Butler；本地历史记录只读")


def resolve_route(address: str, *, source: str | None = None) -> dict | None:
    binding = find_binding(address)
    if binding is None:
        return None
    if source and binding["source"] != source:
        raise EmailDerivationError("email_derivation_identity_conflict", "子地址的原邮箱来源与当前任务不一致")
    parent = store.get_parent(binding["source"], int(binding["parent_id"]))
    profile = store.get_inbox_profile(int(binding["inbox_profile_id"]))
    if parent is None:
        raise EmailDerivationError("email_derivation_parent_unavailable", "子地址的原母资源缺失，不能猜测其他邮箱代收")
    if profile is None:
        raise EmailDerivationError("email_derivation_profile_unavailable", "子地址的原收件配置缺失，不能猜测其他邮箱代收")
    return {"binding": binding, "parent": parent, "profile": profile, "exact_target": binding["address"]}


def restore_address(address: str, *, source: str | None = None) -> dict | None:
    route = resolve_route(address, source=source)
    if route and route["binding"]["state"] == "retired":
        raise EmailDerivationError("email_derivation_identity_conflict", "该完整子地址已被明确退役")
    return route


def material_line(address: str) -> str | None:
    route = resolve_route(address)
    if route is None:
        return None
    # 子地址和母收件身份分开保存；凭据本身仍在母资源及原保护位置。
    return str(address)


def release_address(address: str, *, status: str, note: str | None = None, permanent: bool = False) -> bool:
    binding = find_binding(address)
    if binding is None:
        return False
    if status == "used":
        store.mark_allocation_state(int(binding["id"]), "used")
    elif status == "replaced":
        store.mark_allocation_state(int(binding["id"]), "replaced")
    elif permanent or status in {"disabled", "retired"}:
        # 明确的完整地址永久失效只影响该地址，普通回收保留原意图。
        store.mark_allocation_state(int(binding["id"]), "retired", data={"retired_reason": "explicit_permanent_unusable"})
    elif status == "failed":
        store.mark_allocation_state(int(binding["id"]), binding["state"], data={"last_task_outcome": "failed"})
    return True


def inbox_profiles_for_addresses(addresses: list[str]) -> dict[str, dict]:
    """一次查出批量地址及其母地址的固定收件配置，不逐地址查整池。"""
    targets = list(dict.fromkeys(str(value or "").strip().lower() for value in addresses if str(value or "").strip()))
    if not targets:
        return {}
    rows = allocation_reads.read_inbox_routes(targets)
    result: dict[str, dict] = {}
    profiles: dict[int, dict] = {}
    for row in rows:
        profile_id = int(row["inbox_profile_id"])
        if profile_id not in profiles:
            profile = store.get_inbox_profile(profile_id)
            if profile is None or profile.get("connector") not in {"forward_imap", "forward_butler"}:
                raise RuntimeError("历史子地址的固定收件配置缺失")
            profiles[profile_id] = _profile_credentials(profile)
        child, parent = str(row["address_norm"]), str(row["parent_address"]).lower()
        if child in targets:
            result[child] = dict(profiles[profile_id])
        if parent in targets and parent not in result:
            result[parent] = {**profiles[profile_id], "strict_family": True}
    return result


def inbox_profile_for_address(address: str) -> dict | None:
    return inbox_profiles_for_addresses([address]).get(str(address or "").strip().lower())


def fetch_bound_otp(address: str, *, after_ts: float, **kwargs) -> str:
    route = restore_address(address)
    if route is None:
        raise RuntimeError("完整子地址没有持久收件绑定")
    profile = route["profile"]
    from core.email.email_butler import bridge as email_butler_bridge
    if route["binding"]["source"] == "icloud_hide" and email_butler_bridge.enabled():
        return email_butler_bridge.fetch_otp(address, after_ts=after_ts, profile=profile, **kwargs)
    if profile["connector"] in {"forward_imap", "forward_butler"}:
        from core.email.forward_imap import fetch_latest_otp, use_inbox_profile

        with use_inbox_profile(_profile_credentials(profile)):
            return fetch_latest_otp(address, after_ts=after_ts, **kwargs)
    if profile["connector"] == "outlook":
        from core.email.outlook.client import OutlookAccount, fetch_otp_with_account

        parent = route["parent"]
        account = OutlookAccount(
            email=str(parent["email"]), password=str(parent.get("password") or ""),
            client_id=str(parent.get("client_id") or "").strip() or str(parent.get("clientId") or "").strip(),
            refresh_token=str(parent.get("refresh_token") or "").strip() or str(parent.get("refreshToken") or "").strip(),
        )
        return fetch_otp_with_account(account, after_ts=after_ts, target_email=address, **kwargs)
    raise RuntimeError("原子地址收件连接器尚未支持精确取码")


def parent_has_allocations(source: str, parent_id: int, *, conn=None) -> bool:
    return bool(store.list_allocations(source=source, parent_id=int(parent_id), limit=1, conn=conn))


def mark_registered(address: str, account_id: int, *, conn) -> int | None:
    binding = store.find_allocation(address=address, conn=conn)
    if binding is None:
        return None
    store.mark_allocation_state(int(binding["id"]), "used", account_id=int(account_id), conn=conn)
    return int(binding["id"])
