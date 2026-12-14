"""子地址的可用容量与历史库存回执。"""
from __future__ import annotations

from config import email as email_config
from core.email.derivation_policy import _SUPPORTED_SOURCES, enabled_for, policy_snapshot
from core.email.derivation_profiles import _butler_locator_valid, _inventory_profile_usable
from core.storage.email import address_allocations as store, allocation_reads

EmailDerivationError = store.EmailDerivationError


def capacity_summary(source: str) -> dict:
    """仅 SELECT 统计实际可领取库存，复用领取健康条件及已固定收件配置。"""
    selected = str(source or "").strip()
    policy = policy_snapshot()
    result = {"source": selected, "enabled": False, "remaining": 0, "parent_count": 0,
        "remaining_parent_count": 0, "issued": 0, "max_children": policy["max_children"], "reason": ""}
    if not enabled_for(selected, policy=policy):
        result["reason"] = "该来源未启用邮箱子地址库存"
        return result
    if selected not in _SUPPORTED_SOURCES:
        result["reason"] = "该邮箱连接器尚未声明精确子地址能力"
        return result
    account_id = str(getattr(email_config, "ICLOUD_HME_ACCOUNT_ID", "") or "").strip()
    counts = allocation_reads.read_inventory_capacity(selected, account_id=account_id,
        profile_usable=_inventory_profile_usable)
    if counts is None:
        result["reason"] = "子地址账本尚未初始化"
        return result
    result.update(counts)
    result["enabled"] = result["remaining"] > 0
    if not result["enabled"]:
        result["reason"] = "可领取子地址库存不足，请先生成或恢复可用库存后重跑"
    return result


def generation_capacity_summary(source: str) -> dict:
    """只读取本地事实估算新意图容量，不同步母资源，也不创建路由或持久密钥。"""
    selected = str(source or "").strip()
    policy = policy_snapshot()
    result = {"source": selected, "enabled": False, "remaining": 0, "parent_count": 0,
              "remaining_parent_count": 0, "issued": 0, "max_children": policy["max_children"], "reason": ""}
    if selected not in _SUPPORTED_SOURCES:
        result["reason"] = "该邮箱连接器尚未声明精确子地址能力"
        return result
    if selected == "icloud_hide":
        mode = str(getattr(email_config, "ICLOUD_HME_INBOX_MODE", "sidecar"))
        if mode not in {"forward_imap", "forward_butler"}:
            result["reason"] = "iCloud 子地址需要 Gmail IMAP 或严格 Butler 收件链路"
            return result
        names = (("ICLOUD_HME_API_BASE", "EMAIL_BUTLER_API_BASE", "EMAIL_BUTLER_API_KEY", "ICLOUD_HME_FORWARD_IMAP_EMAIL")
                 if mode == "forward_butler" else ("ICLOUD_HME_API_BASE", "ICLOUD_HME_FORWARD_IMAP_SERVER",
                    "ICLOUD_HME_FORWARD_IMAP_EMAIL", "ICLOUD_HME_FORWARD_IMAP_PASSWORD"))
        missing = [name for name in names
                   if not str(getattr(email_config, name, "") or "").replace(" ", "").strip()]
        try:
            port_ok = 1 <= int(getattr(email_config, "ICLOUD_HME_FORWARD_IMAP_PORT", 993) or 993) <= 65535
        except (ValueError, TypeError):
            port_ok = False
        if mode == "forward_butler":
            port_ok = _butler_locator_valid({"api_base": getattr(email_config, "EMAIL_BUTLER_API_BASE", ""),
                "mailbox_email": getattr(email_config, "ICLOUD_HME_FORWARD_IMAP_EMAIL", "")})
        if missing or not port_ok:
            if mode == "forward_butler":
                result["reason"] = "子地址收件链路缺少完整 Butler API 地址、Key 或最终收件箱"
                return result
            result["reason"] = "子地址收件链路缺少完整 Gmail IMAP 配置" if not port_ok else "、".join(missing) + " 未配置"
            return result
    account_id = str(getattr(email_config, "ICLOUD_HME_ACCOUNT_ID", "") or "").strip() if selected == "icloud_hide" else ""
    counts = allocation_reads.read_generation_capacity(selected, account_id=account_id,
        max_children=policy["max_children"], tag_length=policy["tag_length"])
    if counts is None:
        result["reason"] = "子地址账本尚未初始化"
        return result
    result.update(counts)
    result["enabled"] = result["remaining"] > 0
    if not result["enabled"]:
        result["reason"] = "没有可派生的母邮箱，或每母邮箱派生额度已用完"
    return result


def public_summary(source: str | None = None) -> dict:
    selected = str(source or "").strip()
    policy = policy_snapshot()
    groups, parent_rows = allocation_reads.read_parent_allocation_counts(selected)
    parents = []
    summary = {"total": 0, "parent_count": len(groups), "available": 0, "disabled": 0, "reserved": 0, "used": 0, "replaced": 0, "retired": 0}
    for group in groups:
        key = (group["source"], int(group["parent_id"]))
        parent = parent_rows.get(key) or {}
        max_children = int((parent.get("policy") or {}).get("max_children", policy["max_children"]))
        child_count = int(group["issued"])
        parents.append({"source": key[0], "parent_id": key[1], "parent_email": parent.get("email", ""),
                        "child_count": child_count, "max_children": max_children,
                        "remaining": 0 if parent.get("email_invalid") else max(0, max_children - child_count)})
        summary["total"] += child_count
        for state in ("available", "disabled", "reserved", "used", "replaced", "retired"):
            summary[state] += int(group[state])
    return {**policy, **summary, "parents": parents}


def list_allocations(source: str | None = None, parent_id: int | None = None, page: int = 1, page_size: int = 50,
                     q: str = "", parent_q: str = "", state: str = "", related_q: str = "",
                     created_from: str = "", created_to: str = "") -> dict:
    page, page_size = max(1, int(page)), max(1, min(100, int(page_size)))
    if state and state not in store.ALLOCATION_STATES:
        raise EmailDerivationError("email_derivation_request_conflict", "未知的子地址库存状态")
    if created_from or created_to:
        from datetime import date
        try:
            for value in (created_from, created_to):
                if value:
                    date.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise EmailDerivationError("email_derivation_request_conflict", "生成时间须为有效日期") from exc
        if created_from and created_to and created_from > created_to:
            raise EmailDerivationError("email_derivation_request_conflict", "生成时间起始日期不能晚于结束日期")
    filters = dict(source=str(source or "").strip(), parent_id=parent_id, q=q, parent_q=parent_q,
        state=state, related_q=related_q, created_from=created_from, created_to=created_to)
    rows, total = allocation_reads.read_allocation_page(filters, limit=page_size, offset=(page - 1) * page_size)
    public = []
    for row in rows:
        unassigned = all(row.get(key) is None for key in ("acquisition_id", "owner_kind", "owner_id", "account_id"))
        public.append({
            "id": row["id"], "email": row["address"], "parent_id": row["parent_id"],
            "parent_email": row["parent_address"], "source": row["source"], "state": row["state"],
            "registered_account_id": row.get("account_id"),
            "root_task_id": row.get("owner_id") if row.get("owner_kind") == "registration_root" else None,
            "created_at": row.get("created_at"), "updated_at": row.get("updated_at"),
            "can_disable": unassigned and row["state"] == "available",
            "can_restore": unassigned and row["state"] == "disabled",
        })
    return {"items": public, "total": total, "page": page, "page_size": page_size}
