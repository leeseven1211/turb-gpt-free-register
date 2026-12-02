# -*- coding: utf-8 -*-
"""邮箱池仓储（Outlook / Generic API / Cloudflare Domain / iCloud Hide My Email）。"""
from __future__ import annotations

import json
import logging
import time
from contextlib import nullcontext
from typing import Any

from core.storage import compat_export, postgres as postgres_store, records as record_store
from core.storage._common import _LOCK, _POOL_SOURCE_SPECS, _locked_row_by_email, _now
from core.storage.accounts.repository import account_line as _account_line

logger = logging.getLogger(__name__)

_POOL_EXPORT_KINDS = {
    record_store.GENERIC_API_POOL.name: "generic_api_emails",
    record_store.DOMAIN_POOL.name: "domain_emails",
}


def outlook_line(row: dict) -> str:
    """生成 Outlook 邮箱素材行。"""
    return "----".join([
        row.get("email") or "",
        row.get("password") or "",
        row.get("client_id") or "",
        row.get("refresh_token") or "",
    ])


_outlook_line = outlook_line


def generic_api_email_line(row: dict) -> str:
    """生成通用 API 邮箱素材行。"""
    return "----".join([
        row.get("email") or "",
        row.get("code_url") or "",
    ])


_generic_api_email_line = generic_api_email_line


def registered_email_line(row: dict) -> str:
    """生成注册成功邮箱素材行。"""
    return row.get("original_email_line") or row.get("email") or ""


_registered_email_line = registered_email_line


def _decorate_outlook(row: dict, account_by_email: dict[str, dict] | None = None) -> dict:
    out = dict(row)
    out["copy_line"] = _outlook_line(out)
    account = None
    if account_by_email is not None:
        account = account_by_email.get((out.get("email") or "").lower())
    if account:
        out["registered_account_id"] = account.get("id")
        out["access_token"] = account.get("access_token")
        out["access_token_preview"] = (
            (account.get("access_token") or "")[:40] + "..."
            if account.get("access_token")
            else ""
        )
        out["account_copy_line"] = _account_line(account)
        out["totp_secret"] = account.get("totp_secret")
    return out


def _decorate_generic_api_email(row: dict, account_by_email: dict[str, dict] | None = None) -> dict:
    out = dict(row)
    out["copy_line"] = _generic_api_email_line(out)
    out["password"] = out.get("password") or ""
    out["client_id"] = out.get("client_id") or ""
    out["refresh_token"] = out.get("refresh_token") or ""
    account = None
    if account_by_email is not None:
        account = account_by_email.get((out.get("email") or "").lower())
    if account:
        out["registered_account_id"] = account.get("id")
        out["access_token"] = account.get("access_token")
        out["access_token_preview"] = (
            (account.get("access_token") or "")[:40] + "..."
            if account.get("access_token")
            else ""
        )
        out["account_copy_line"] = _account_line(account)
        out["totp_secret"] = account.get("totp_secret")
    return out


def _pool_row_by_email(spec, email: str) -> dict | None:
    return record_store.get_row_by(spec, "email", str(email or "").strip(), lower=True)


def _release_pool_email(spec, email: str, *, status: str, note: str | None = None, extra: dict | None = None) -> bool:
    row = _pool_row_by_email(spec, email)
    if row is None:
        return False
    if row.get("status") == "tombstone" or row.get("pool_deleted_at"):
        return False
    if row.get("status") == "pending_sync":
        return False
    if status == "available" and str(row.get("status") or "").strip().lower() == "replaced":
        return False
    changes = dict(extra or {})
    changes["status"] = status
    changes["used_at"] = None if status == "available" else row.get("used_at") or _now()
    if note is not None:
        changes["note"] = note
    changed = record_store.patch_row(spec, int(row["id"]), changes)
    kind = _POOL_EXPORT_KINDS.get(spec.name)
    if changed and kind:
        compat_export.schedule(kind)
    return changed


def delete_pool_emails(source: str, emails: list[str]) -> dict:
    """批量删除同一来源的邮箱：一次事务、按邮箱排序取行锁，减少逐条提交开销。"""
    spec = _POOL_SOURCE_SPECS.get(str(source or "").strip())
    if spec is None:
        return {"deleted": [], "skipped": [{"email": item, "reason": "不支持的邮箱来源"} for item in emails]}
    normalized: list[str] = []
    seen: set[str] = set()
    for raw in emails:
        email = str(raw or "").strip()
        key = email.lower()
        if not email or key in seen:
            continue
        seen.add(key)
        normalized.append(email)
    if not normalized:
        return {"deleted": [], "skipped": []}
    from core.email.derivation import parent_has_allocations
    from core.email.email_butler import service_facts
    from core.storage.email.ownership import pool_protection

    deleted: list[str] = []
    skipped: list[dict] = []
    changed = False
    with record_store.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT * FROM {postgres_store.qualified(spec.name)} "
                "WHERE lower(email) = ANY(%s) ORDER BY lower(email), id FOR UPDATE",
                ([item.lower() for item in normalized],),
            )
            rows = [record_store.merge_row(spec, row) for row in cur.fetchall()]
        by_email: dict[str, list[dict]] = {}
        for row in rows:
            by_email.setdefault(str(row.get("email") or "").lower(), []).append(row)
        for email in normalized:
            parents = by_email.get(email.lower(), [])
            if not parents:
                skipped.append({"email": email, "reason": "邮箱不存在", "reason_code": "email_not_found"})
                continue
            email_changed = False
            blocked_reason = ""
            for parent in parents:
                record_store.advisory_xact_lock(conn, "registered-account:" + str(parent["email"]).lower())
                if parent.get("status") == "tombstone":
                    email_changed = True
                    continue
                protected, reason_code, _account = pool_protection(parent, conn=conn)
                if protected:
                    blocked_reason = reason_code
                    continue
                if parent_has_allocations(source, int(parent["id"]), conn=conn):
                    policy = dict(parent.get("derivation_policy") or {})
                    policy["enabled"] = False
                    updated = record_store.patch_row(spec, int(parent["id"]), {
                        "archived": True, "status": "disabled", "derivation_policy": policy,
                        "pool_deleted_at": _now(),
                        "note": "母资源关联已有子地址，已停止新分配并保留历史恢复资料",
                    }, conn=conn)
                    email_changed = bool(updated) or email_changed
                else:
                    service_facts.enqueue_return(source, parent, conn=conn)
                    updated = record_store.patch_row(spec, int(parent["id"]), {
                        "status": "tombstone", "deleted_at": _now(), "pool_deleted_at": _now(),
                    }, conn=conn)
                    email_changed = bool(updated) or email_changed
            if email_changed:
                deleted.append(email)
                changed = True
            elif blocked_reason:
                skipped.append({
                    "email": email,
                    "reason": "邮箱仍关联本地账号，不能删除"
                    if blocked_reason == "email_account_linked"
                    else "邮箱已确认注册成功，不能删除",
                    "reason_code": blocked_reason,
                })
            else:
                skipped.append({"email": email, "reason": "邮箱不存在", "reason_code": "email_not_found"})
    kind = _POOL_EXPORT_KINDS.get(spec.name)
    if changed and kind:
        compat_export.schedule(kind)
    return {"deleted": deleted, "skipped": skipped}


def _delete_pool_email(spec, email: str) -> bool:
    source = next((name for name, candidate in _POOL_SOURCE_SPECS.items() if candidate.name == spec.name), None)
    from core.email.derivation import parent_has_allocations

    # 与派生领取争用同一母记录行锁；检查与删除不能跨事务，否则会删除刚被子地址引用的母资源。
    # 历史大小写重复行仍按完整邮箱一起处理，逐行保留被子地址引用的恢复资料。
    changed = False
    with record_store.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT * FROM {postgres_store.qualified(spec.name)} "
                "WHERE lower(email) = lower(%s) ORDER BY id FOR UPDATE",
                (str(email or "").strip(),),
            )
            parents = [record_store.merge_row(spec, row) for row in cur.fetchall()]
        for parent in parents:
            from core.storage.email.local_imports import pool_mutation_protected

            record_store.advisory_xact_lock(conn, "registered-account:" + str(parent["email"]).lower())
            if parent.get("status") == "tombstone":
                changed = True
                continue
            if pool_mutation_protected(parent, conn=conn):
                continue
            if source and parent_has_allocations(source, int(parent["id"]), conn=conn):
                policy = dict(parent.get("derivation_policy") or {})
                policy["enabled"] = False
                updated = record_store.patch_row(spec, int(parent["id"]), {
                    "archived": True, "status": "disabled", "derivation_policy": policy,
                    "pool_deleted_at": _now(),
                    "note": "母资源关联已有子地址，已停止新分配并保留历史恢复资料",
                }, conn=conn)
                changed = bool(updated) or changed
            else:
                from core.email.email_butler import service_facts

                if source:
                    service_facts.enqueue_return(source, parent, conn=conn)
                updated = record_store.patch_row(
                    spec, int(parent["id"]),
                    {"status": "tombstone", "deleted_at": _now(), "pool_deleted_at": _now()}, conn=conn,
                )
                changed = bool(updated) or changed
    kind = _POOL_EXPORT_KINDS.get(spec.name)
    if changed and kind:
        compat_export.schedule(kind)
    return bool(changed)


def _pool_summary(spec, statuses: tuple[str, ...]) -> dict:
    from psycopg.rows import dict_row

    result = {status: 0 for status in statuses}
    table = postgres_store.qualified(spec.name)
    record_store.init()
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT COALESCE(status, 'available') AS status, COUNT(*) AS count, "
            "COUNT(*) FILTER (WHERE data->>'email_invalid' = 'true') AS invalid_count "
            f"FROM {table} WHERE COALESCE(status,'')<>'tombstone' "
            "AND COALESCE(data->>'pool_deleted_at','')='' GROUP BY 1"
        )
        rows = cur.fetchall()
    for row in rows:
        result[str(row["status"])] = int(row["count"]) - (int(row["invalid_count"]) if row["status"] == "available" else 0)
    result["total"] = sum(int(row["count"]) for row in rows)
    result["email_invalid_count"] = sum(int(row["invalid_count"]) for row in rows)
    return result


def email_pool_secret(source: str, email: str, field: str) -> str:
    """按需读取一条邮箱素材的敏感字段；普通列表永不调用。"""
    spec = _POOL_SOURCE_SPECS.get(str(source or "").strip())
    if spec is None:
        raise ValueError("邮箱来源非法")
    row = _pool_row_by_email(spec, email)
    if row is None:
        raise LookupError("邮箱不存在")
    account = None
    if row.get("registered_account_id"):
        account = record_store.get_row(record_store.ACCOUNTS, int(row["registered_account_id"]))
    if account is None:
        account = record_store.get_row_by(record_store.ACCOUNTS, "email", row.get("email"), lower=True)
    key = str(field or "").strip()
    if key == "access_token":
        return str((account or {}).get("access_token") or row.get("access_token") or "")
    if key == "account_copy_line":
        return _account_line(account) if account else ""
    if key == "copy_line":
        if spec is record_store.OUTLOOK_POOL:
            return _outlook_line(row)
        if spec is record_store.GENERIC_API_POOL:
            line = _generic_api_email_line(row)
            return line + "----" + str(row["expires_at"]) if row.get("expires_at") else line
        return str(row.get("email") or "")
    if key in {"password", "client_id", "refresh_token", "code_url"}:
        return str(row.get(key) or "")
    raise ValueError("不支持的敏感字段")


# ============================================================
# outlook_pool
# ============================================================


def import_outlook_accounts(records: list[dict]) -> tuple[int, int]:
    """
    批量导入 Outlook 账号。
    records 元素：{email, password, client_id, refresh_token}
    返回 (新增数, 跳过数)。
    """
    from core.storage.email.local_imports import import_resources

    return import_resources(records, source="outlook")


def import_registered_email_accounts(
    records: list[dict],
    source: str | None,
    *,
    _service_fact_confirmed=False,
    _conn=None,
) -> tuple[int, int]:
    """
    把邮箱素材直接导入为“已注册成功账号”，用于跳过注册、直接在账号页补跑 Codex 授权。

    source:
      - outlook: records 元素 {email,password,client_id,refresh_token[,access_token,totp_secret]}
      - generic_api: records 元素 {email,code_url[,access_token,totp_secret]}

    返回 (已接收数, 跳过数)。中央永久事实确认前保留 pending_sync；确认后才新增账号并标记 used。
    """
    source = (source or "").strip().lower()
    if source not in ("outlook", "generic_api"):
        raise ValueError("source 必须显式传入 outlook / generic_api")
    if not _service_fact_confirmed:
        from core.storage.email.local_imports import import_resources

        return import_resources(records, source=source, _as_registered=True)

    record_store.init()
    inserted = skipped = 0
    generic_changed = False
    import_note = "导入为已注册账号，用于 Codex 授权"
    with (nullcontext(_conn) if _conn is not None else record_store.transaction()) as conn:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        for raw in records:
            email = (raw.get("email") or "").strip()
            if not email:
                skipped += 1
                continue

            # 账号唯一性与对应邮箱池的状态变更必须一起判定；事务级业务键锁住
            # 跨进程的“检查后插入”窗口，数据库 identity 负责生成新 ID。
            pool_spec = record_store.GENERIC_API_POOL if source == "generic_api" else record_store.OUTLOOK_POOL
            pool_row = _locked_row_by_email(conn, pool_spec, email)
            record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
            from core.storage.email import address_allocations as email_address_allocations

            if email_address_allocations.find_allocation(address=email, conn=conn) is not None:
                skipped += 1
                continue
            if _locked_row_by_email(conn, record_store.ACCOUNTS, email) is not None:
                skipped += 1
                continue

            now = _now()
            original_line = email
            if source == "generic_api":
                code_url = (raw.get("code_url") or raw.get("url") or "").strip()
                if not code_url:
                    skipped += 1
                    continue
                pool_changes = {
                    "code_url": code_url,
                    "status": "used",
                    "used_at": (pool_row or {}).get("used_at") or now,
                    "completed_at": (pool_row or {}).get("completed_at") or now,
                    "note": (pool_row or {}).get("note") or import_note,
                }
                if pool_row is None:
                    pool_payload = {"email": email, **pool_changes, "imported_at": now}
                    pool_id = record_store.insert_row(pool_spec, pool_payload, conn=conn)
                    pool_row = {**pool_payload, "id": pool_id}
                else:
                    pool_row = {**pool_row, **pool_changes}
                original_line = _generic_api_email_line(pool_row)
            else:
                password = (raw.get("password") or "").strip()
                client_id = (raw.get("client_id") or raw.get("clientId") or "").strip()
                refresh_token = (raw.get("refresh_token") or raw.get("refreshToken") or "").strip()
                if not (password and client_id and refresh_token):
                    skipped += 1
                    continue
                pool_changes = {
                    "password": password,
                    "client_id": client_id,
                    "refresh_token": refresh_token,
                    "status": "used",
                    "used_at": (pool_row or {}).get("used_at") or now,
                    "completed_at": (pool_row or {}).get("completed_at") or now,
                    "note": (pool_row or {}).get("note") or import_note,
                }
                if pool_row is None:
                    pool_payload = {"email": email, **pool_changes, "imported_at": now}
                    pool_id = record_store.insert_row(pool_spec, pool_payload, conn=conn)
                    pool_row = {**pool_payload, "id": pool_id}
                else:
                    pool_row = {**pool_row, **pool_changes}
                original_line = _outlook_line(pool_row)

            access_token = (raw.get("access_token") or raw.get("token") or "").strip()
            totp_secret = (raw.get("totp_secret") or raw.get("totp") or "").strip() or None
            account = {
                "email": email,
                "created_at": now,
                "access_token": access_token,
                "totp_secret": totp_secret,
                "user_id": raw.get("user_id"),
                "user_name": raw.get("user_name") or "Imported Account",
                "plan_type": raw.get("plan_type"),
                "expires_at": raw.get("expires_at"),
                "device_id": raw.get("device_id"),
                "proxy_used": raw.get("proxy_used"),
                "email_source": source,
                "extra_json": json.dumps({"imported_registered": True}, ensure_ascii=False),
                "codex_status": raw.get("codex_status") or "",
                "codex_error": raw.get("codex_error"),
                "updated_at": now,
                "original_email_line": original_line,
            }
            if source == "outlook":
                account.update({
                    "password": pool_row.get("password"),
                    "client_id": pool_row.get("client_id"),
                    "refresh_token": pool_row.get("refresh_token"),
                })
            email_facts = facts_for_address(email, source=source, conn=conn)
            if email_facts["email_invalid"]:
                account.update(email_facts)
            account_id = record_store.insert_row(record_store.ACCOUNTS, account, conn=conn)

            pool_changes.update({
                "registered_account_id": account_id,
                "access_token": access_token,
            })
            if totp_secret:
                pool_changes["totp_secret"] = totp_secret
            record_store.patch_row(pool_spec, int(pool_row["id"]), pool_changes, conn=conn)
            inserted += 1
            if source != "outlook":
                generic_changed = True

    if generic_changed:
        compat_export.schedule("generic_api_emails")
    return inserted, skipped


def claim_next_outlook() -> dict | None:
    """原子领取一个可用 Outlook 账号并标记为 used。"""
    row = record_store.claim_next_row(
        record_store.OUTLOOK_POOL,
        changes={"status": "used", "used_at": _now(), "note": None},
        where="status = %s AND COALESCE(data->>'email_invalid', 'false') <> 'true'",
        params=("available",),
    )
    return _decorate_outlook(row) if row else None


def release_outlook(email: str, status: str = "available", note: str | None = None) -> bool:
    """把账号状态改回 available，或标记为 used/failed/disabled。"""
    return _release_pool_email(record_store.OUTLOOK_POOL, email, status=status, note=note)


def release_unconsumed_outlook(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的 Outlook 邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.OUTLOOK_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    return bool(rows)


def delete_outlook(email: str) -> bool:
    """从邮箱池彻底删除一个邮箱（按 email 匹配）。返回是否删到。"""
    return _delete_pool_email(record_store.OUTLOOK_POOL, email)


def list_outlook_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出 Outlook 邮箱池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        account_by_email = {
            (a.get("email") or "").lower(): a
            for a in db_legacy._load_accounts()
        }
        rows = db_legacy._load_outlook()
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows = sorted(rows, key=lambda x: int(x.get("id") or 0), reverse=True)
        return [_decorate_outlook(r, account_by_email) for r in rows[:limit]]


def outlook_pool_summary() -> dict:
    """汇总 Outlook 邮箱池各状态数量。"""
    return _pool_summary(record_store.OUTLOOK_POOL, ("available", "used", "failed"))


def get_outlook_by_email(email: str) -> dict | None:
    """按邮箱读取 Outlook 池装饰记录。"""
    row = _pool_row_by_email(record_store.OUTLOOK_POOL, email)
    return _decorate_outlook(row) if row else None


# ============================================================
# generic_api email pool
# ============================================================


def import_generic_api_emails(records: list[dict]) -> tuple[int, int]:
    """
    批量导入通用 API 取码邮箱。
    records 元素：{email, code_url}
    返回 (新增数, 跳过数)。
    """
    from core.storage.email.local_imports import import_resources

    inserted, skipped = import_resources(records, source="generic_api")
    if inserted:
        compat_export.schedule("generic_api_emails")
    return inserted, skipped


def claim_next_generic_api_email() -> dict | None:
    """原子领取一个可用通用 API 邮箱并标记为 used。"""
    row = record_store.claim_next_row(
        record_store.GENERIC_API_POOL,
        changes={"status": "used", "used_at": _now(), "note": None},
        where="status = %s AND COALESCE(data->>'email_invalid', 'false') <> 'true'",
        params=("available",),
    )
    if row:
        compat_export.schedule("generic_api_emails")
    return _decorate_generic_api_email(row) if row else None


def release_generic_api_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """把通用 API 邮箱状态改回 available，或标记为 failed/used。"""
    return _release_pool_email(record_store.GENERIC_API_POOL, email, status=status, note=note)


def release_unconsumed_generic_api_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的通用 API 邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.GENERIC_API_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    if rows:
        compat_export.schedule("generic_api_emails")
    return bool(rows)


def delete_generic_api_email(email: str) -> bool:
    """从通用 API 邮箱池彻底删除一个邮箱。"""
    return _delete_pool_email(record_store.GENERIC_API_POOL, email)


def list_generic_api_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出通用 API 邮箱池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        account_by_email = {
            (a.get("email") or "").lower(): a
            for a in db_legacy._load_accounts()
        }
        rows = db_legacy._load_generic_api_emails()
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows = sorted(rows, key=lambda x: int(x.get("id") or 0), reverse=True)
        return [_decorate_generic_api_email(r, account_by_email) for r in rows[:limit]]


def generic_api_email_pool_summary() -> dict:
    """汇总通用 API 邮箱池各状态数量。"""
    return _pool_summary(record_store.GENERIC_API_POOL, ("available", "used", "failed"))


def get_generic_api_email_by_email(email: str) -> dict | None:
    """按邮箱读取通用 API 邮箱池装饰记录。"""
    row = _pool_row_by_email(record_store.GENERIC_API_POOL, email)
    return _decorate_generic_api_email(row) if row else None


# ============================================================
# Domain email pool（Cloudflare 域名邮箱跟踪）
# ============================================================


def _find_domain_email(rows: list[dict], email: str) -> dict | None:
    target = (email or "").lower()
    return next((r for r in rows if (r.get("email") or "").lower() == target), None)


def claim_next_domain_email(email: str) -> dict:
    """记录一个新生成的域名邮箱地址，并立即标记为当前任务已领取。"""
    target = str(email or "").strip()
    with record_store.transaction() as conn:
        from core.storage.email.validity import lock_email_validity

        lock_email_validity(conn, shared=True)
        existing = _locked_row_by_email(conn, record_store.DOMAIN_POOL, target)
        if existing:
            if existing.get("email_invalid") is True:
                raise ValueError("邮箱已标记失效，不能作为新任务的领取地址")
            return existing
        row_id = record_store.upsert_row_by(record_store.DOMAIN_POOL, "email", {
            "email": target,
            "status": "used",
            "used_at": _now(),
            "note": None,
            "created_at": _now(),
        }, conn=conn)
        row = record_store.get_row(record_store.DOMAIN_POOL, row_id, conn=conn) or {}
    compat_export.schedule("domain_emails")
    return row


def release_domain_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """更新域名邮箱状态。"""
    return _release_pool_email(record_store.DOMAIN_POOL, email, status=status, note=note)


def release_unconsumed_domain_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的域名邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.DOMAIN_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    if rows:
        compat_export.schedule("domain_emails")
    return bool(rows)


def get_domain_email_by_email(email: str) -> dict | None:
    """按邮箱读取域名邮箱池记录。"""
    return _pool_row_by_email(record_store.DOMAIN_POOL, email)


def list_domain_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出域名邮箱池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        rows = sorted(db_legacy._load_domain_pool(), key=lambda x: int(x.get("id") or 0), reverse=True)
        if status:
            rows = [r for r in rows if r.get("status") == status]
        return [dict(r) for r in rows[:limit]]


def domain_email_pool_summary() -> dict:
    """汇总域名邮箱池各状态数量。"""
    return _pool_summary(record_store.DOMAIN_POOL, ("available", "used", "failed"))


def delete_domain_email(email: str) -> bool:
    """从域名邮箱池删除一个邮箱。"""
    return _delete_pool_email(record_store.DOMAIN_POOL, email)


# ============================================================
# iCloud Hide My Email pool（本地状态镜像）
# ============================================================


def _find_icloud_hide_email(rows: list[dict], email: str) -> dict | None:
    target = (email or "").strip().lower()
    return next((r for r in rows if (r.get("email") or "").strip().lower() == target), None)


def sync_icloud_hide_aliases(aliases: list[dict], account_id: str, *, full_snapshot: bool = True) -> dict:
    """把 sidecar 返回的 HME 别名同步到本地池，保留本地领取/失败状态。"""
    record_store.init()
    account_key = str(account_id or "").strip()
    now = _now()
    inserted = updated = disabled = 0
    remote_emails: set[str] = set()
    with record_store.transaction() as conn:
        from core.storage.email.validity import lock_email_validity

        lock_email_validity(conn, shared=True)
        group_scope_key = f"icloud_account:{account_key}"
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT data->'email_invalid_scopes'->%s AS scope "
                f"FROM {postgres_store.qualified(record_store.ICLOUD_HIDE_POOL.name)} "
                "WHERE account_id=%s AND data->>'email_invalid'='true' "
                "AND data->'email_invalid_scopes' ? %s ORDER BY updated_at DESC, id DESC LIMIT 1",
                (group_scope_key, account_key, group_scope_key),
            )
            group_row = cur.fetchone()
        group_scope = (group_row or {}).get("scope")
        for raw in aliases or []:
            email = str(raw.get("email") or "").strip()
            if not email or "@" not in email:
                continue
            normalized_email = email.lower()
            remote_emails.add(normalized_email)
            active = bool(raw.get("active", True))

            # 与 insert_account 使用同一个业务键，避免同步恰好跨过账号创建提交
            # 时把已注册别名误判成 available。
            record_store.advisory_xact_lock(conn, f"registered-account:{normalized_email}")
            registered = record_store.get_row_by(
                record_store.ACCOUNTS, "email", email, lower=True, conn=conn,
            ) is not None
            row = _locked_row_by_email(conn, record_store.ICLOUD_HIDE_POOL, email)
            if row is None:
                status = "used" if registered else ("available" if active else "disabled")
                payload = {
                    "email": email,
                    "status": status,
                    "used_at": now if status == "used" else None,
                    "note": None,
                    "account_id": account_key,
                    "anonymous_id": str(raw.get("anonymousId") or raw.get("anonymous_id") or "").strip(),
                    "label": str(raw.get("label") or "").strip(),
                    "forward_to_email": str(raw.get("forwardToEmail") or raw.get("forward_to_email") or "").strip(),
                    "remote_created_at": str(raw.get("createdAt") or raw.get("created_at") or "").strip(),
                    "remote_active": active,
                    "synced_at": now,
                }
                # 只继承副号整体失效依据，单账号标记不向同副号新别名扩散。
                if isinstance(group_scope, dict):
                    payload.update({
                        "email_invalid": True,
                        "email_invalid_reason": group_scope.get("reason") or "",
                        "email_invalid_source": group_scope.get("source") or "manual",
                        "email_invalid_at": group_scope.get("at") or now,
                        "email_invalid_email": email,
                        "email_invalid_scopes": {group_scope_key: dict(group_scope)},
                    })
                row_id = record_store.insert_row(
                    record_store.ICLOUD_HIDE_POOL, payload, conn=conn,
                )
                row = {**payload, "id": row_id}
                from core.email.email_butler import service_facts

                service_facts.enqueue_import("icloud_hide", row, conn=conn, final_status=status)
                row["status"] = "pending_sync"
                inserted += 1
            else:
                updated += 1

            changes: dict[str, Any] = {
                "account_id": account_key,
                "anonymous_id": str(raw.get("anonymousId") or raw.get("anonymous_id") or "").strip(),
                "label": str(raw.get("label") or "").strip(),
                "forward_to_email": str(raw.get("forwardToEmail") or raw.get("forward_to_email") or "").strip(),
                "remote_created_at": str(raw.get("createdAt") or raw.get("created_at") or "").strip(),
                "remote_active": active,
                "synced_at": now,
            }
            remove_data_keys: tuple[str, ...] = ()
            if registered and row.get("status") != "pending_sync":
                changes.update({
                    "status": "used",
                    "used_at": row.get("used_at") or now,
                })
                remove_data_keys = ("disabled_reason",)
            elif not active and row.get("status") == "available":
                changes.update({
                    "status": "disabled",
                    "disabled_reason": "remote_inactive",
                })
                disabled += 1
            elif (
                active
                and row.get("status") == "disabled"
                and (
                    row.get("disabled_reason") in {"remote_inactive", "remote_missing"}
                    # Older forward-target compatibility checks disabled the
                    # row without recording a reason. Once the remote alias
                    # is active again, treat that legacy route-only state as
                    # recoverable; explicit/manual disables remain disabled.
                    or (not row.get("disabled_reason") and not row.get("note"))
                )
            ):
                changes.update({
                    "status": "available",
                    "used_at": None,
                })
                remove_data_keys = ("disabled_reason",)
            record_store.patch_row(
                record_store.ICLOUD_HIDE_POOL,
                int(row["id"]),
                changes,
                conn=conn,
                remove_data_keys=remove_data_keys,
            )

        if full_snapshot:
            existing_rows = record_store.list_rows(
                record_store.ICLOUD_HIDE_POOL,
                where='"account_id" = %s',
                params=(account_key,),
                order_by="id",
                conn=conn,
            )
            for row in existing_rows:
                if str(row.get("email") or "").strip().lower() in remote_emails:
                    continue
                if row.get("status") == "available":
                    record_store.patch_row(
                        record_store.ICLOUD_HIDE_POOL,
                        int(row["id"]),
                        {
                            "status": "disabled",
                            "disabled_reason": "remote_missing",
                            "remote_active": False,
                            "synced_at": now,
                        },
                        conn=conn,
                    )
                    disabled += 1

    return {
        "inserted": inserted,
        "updated": updated,
        "disabled": disabled,
        "total": record_store.count_rows(record_store.ICLOUD_HIDE_POOL),
    }


def claim_next_icloud_hide_email(
    account_id: str | None = None,
    *,
    account_ids: list[str] | None = None,
    batch_id: str | None = None,
    job_id: int | None = None,
    email_source: str | None = None,
) -> dict | None:
    """原子领取 HME 邮箱，并在同一事务写入可选的批次去重记录。"""
    if account_ids is not None:
        normalized_ids = [str(value or "").strip() for value in account_ids if str(value or "").strip()]
        if not normalized_ids:
            return None
    else:
        normalized_ids = None
    where = [
        "status = %s",
        "COALESCE(data->>'remote_active', 'true') <> 'false'",
        "COALESCE(data->>'email_invalid', 'false') <> 'true'",
    ]
    params: list[Any] = ["available"]
    if account_id:
        where.append("account_id = %s")
        params.append(str(account_id))
    if normalized_ids is not None:
        where.append("account_id = ANY(%s)")
        params.append(normalized_ids)
    normalized_batch = str(batch_id or "").strip()
    if normalized_batch:
        claims_table = postgres_store.qualified(
            record_store.REGISTRATION_BATCH_EMAIL_CLAIMS.name
        )
        jobs_table = postgres_store.qualified(record_store.JOBS.name)
        pool_name = postgres_store.quote_identifier(record_store.ICLOUD_HIDE_POOL.name)
        where.append(
            "NOT EXISTS ("
            f"SELECT 1 FROM {claims_table} AS claimed "
            "WHERE claimed.batch_id = %s "
            f"AND lower(claimed.email) = lower({pool_name}.email)"
            ")"
        )
        params.append(normalized_batch)
        # 兼容 registration_batch_email_claims 上线前已写入的批次任务。
        # 原子领取必须在选中池记录之前排除它们，不能依赖服务层二次登记。
        where.append(
            "NOT EXISTS ("
            f"SELECT 1 FROM {jobs_table} AS historical "
            "WHERE historical.batch_id = %s "
            f"AND lower(historical.email) = lower({pool_name}.email)"
            ")"
        )
        params.append(normalized_batch)
    changes = {"status": "used", "used_at": _now(), "note": None}
    if not normalized_batch:
        return record_store.claim_next_row(
            record_store.ICLOUD_HIDE_POOL,
            changes=changes,
            where=" AND ".join(where),
            params=params,
        )

    class _BatchClaimConflict(RuntimeError):
        pass

    # NOT EXISTS 与池行锁覆盖常规并发；极窄窗口内若另一事务的 claim 尚未
    # 可见，唯一键冲突会触发整笔回滚，再从下一个候选重新领取。
    from psycopg.errors import DeadlockDetected

    for _attempt in range(8):
        try:
            with record_store.transaction() as conn:
                row = record_store.claim_next_row(
                    record_store.ICLOUD_HIDE_POOL,
                    changes=changes,
                    where=" AND ".join(where),
                    params=params,
                    conn=conn,
                )
                if row is None:
                    return None
                address = str(row.get("email") or "").strip().lower()
                claimed_at = _now()
                claim_key = f"{normalized_batch}\x1f{address}"
                inserted = record_store.insert_row_if_absent(
                    record_store.REGISTRATION_BATCH_EMAIL_CLAIMS,
                    "claim_key",
                    {
                        "claim_key": claim_key,
                        "batch_id": normalized_batch,
                        "email": address,
                        "job_id": int(job_id) if job_id is not None else None,
                        "email_source": str(email_source or "icloud_hide").strip()
                        or "icloud_hide",
                        "claimed_at": claimed_at,
                    },
                    conn=conn,
                )
                if inserted is None:
                    raise _BatchClaimConflict(claim_key)
                return row
        except _BatchClaimConflict:
            continue
        except DeadlockDetected:
            # This transaction only claims an available mailbox and writes its
            # idempotent batch claim. Retrying a PostgreSQL deadlock is safe;
            # never apply this policy to password/OTP or remote registration
            # requests whose result may already be irreversible.
            if _attempt >= 2:
                raise
            delay = 0.05 * (_attempt + 1)
            logger.warning(
                "iCloud HME 批次邮箱领取遇到 deadlock，准备重试 (%s/2)",
                _attempt + 1,
            )
            time.sleep(delay)
    raise RuntimeError("iCloud HME 批次邮箱并发领取冲突次数过多，请稍后重试")


def release_icloud_hide_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """更新 HME 别名的本地池状态；不会停用或删除 Apple 侧地址。"""
    extra = {"disabled_reason": "manual" if status == "disabled" else None}
    return _release_pool_email(record_store.ICLOUD_HIDE_POOL, email, status=status, note=note, extra=extra)


def release_unconsumed_icloud_hide_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的 HME 别名。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.ICLOUD_HIDE_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                "AND COALESCE(data->>'remote_active', 'true') <> 'false' "
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    return bool(rows)


def get_icloud_hide_email_by_email(email: str) -> dict | None:
    """按邮箱读取 iCloud Hide My Email 别名池记录。"""
    return _pool_row_by_email(record_store.ICLOUD_HIDE_POOL, email)


def list_icloud_hide_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出 iCloud Hide My Email 别名池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        rows = sorted(db_legacy._load_icloud_hide_pool(), key=lambda x: int(x.get("id") or 0), reverse=True)
        if status:
            rows = [row for row in rows if row.get("status") == status]
        return [dict(row) for row in rows[:limit]]


def icloud_hide_email_pool_summary() -> dict:
    """汇总 iCloud Hide My Email 别名池各状态数量。"""
    return _pool_summary(record_store.ICLOUD_HIDE_POOL, ("available", "used", "failed", "disabled"))


def icloud_hide_email_pool_summary_by_account(account_ids: list[str] | None = None) -> list[dict]:
    """按 sidecar 账号汇总本地 HME 别名池状态。"""
    normalized_ids = None
    if account_ids is not None:
        normalized_ids = [str(value or "").strip() for value in account_ids if str(value or "").strip()]
        if not normalized_ids:
            return []

    table = postgres_store.qualified(record_store.ICLOUD_HIDE_POOL.name)
    from psycopg.rows import dict_row

    where = ""
    params: tuple[Any, ...] = ()
    if normalized_ids is not None:
        where = ' WHERE "account_id" = ANY(%s)'
        params = (normalized_ids,)
    record_store.init()
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f'''SELECT COALESCE("account_id", '') AS account_id,
                       COALESCE(status, 'available') AS status,
                       COUNT(*) AS count,
                       COUNT(*) FILTER (WHERE data->>'email_invalid' = 'true') AS invalid_count
                  FROM {table}{where}
                 GROUP BY 1, 2
                 ORDER BY 1, 2''',
            params,
        )
        rows = cur.fetchall()

    statuses = ("available", "used", "failed", "disabled")
    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        account_key = str(row["account_id"] or "")
        item = grouped.setdefault(
            account_key,
            {"account_id": account_key, **{status: 0 for status in statuses}, "total": 0, "email_invalid_count": 0},
        )
        status = str(row["status"] or "available")
        count = int(row["count"] or 0)
        if status not in item:
            item[status] = 0
        invalid_count = int(row["invalid_count"] or 0)
        item[status] += count - (invalid_count if status == "available" else 0)
        item["total"] += count
        item["email_invalid_count"] += invalid_count
    return [grouped[key] for key in sorted(grouped)]


def delete_icloud_hide_email(email: str) -> bool:
    """只删除 turb 的本地镜像；Apple 侧别名不受影响，下次同步可能重新出现。"""
    return _delete_pool_email(record_store.ICLOUD_HIDE_POOL, email)
