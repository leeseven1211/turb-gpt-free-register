"""各邮箱池共用的状态读取、退还和删除事务。"""
from __future__ import annotations
from sqlalchemy import Text, func, select
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session

from core.storage.email.service_fact_work import publication_work

from core.storage import (
    compat_export,
)
from core.storage import (
    postgres as postgres_store,
)
from core.storage import (
    records as record_store,
)
from core.storage._common import (
    _POOL_SOURCE_SPECS,
    _now,
)

_POOL_EXPORT_KINDS = {
    record_store.GENERIC_API_POOL.name: "generic_api_emails",
    record_store.DOMAIN_POOL.name: "domain_emails",
}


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
    from core.storage.email.allocation_reads import parent_has_allocations
    from core.email.email_butler import service_facts
    from core.storage.email.ownership import pool_protection

    deleted: list[str] = []
    skipped: list[dict] = []
    changed = False
    with record_store.transaction() as conn:
        model = record_model(spec)
        statement = select(model).where(array_member(func.lower(model.email), [item.lower() for item in normalized], Text())).order_by(
            func.lower(model.email), model.id).with_for_update()
        with orm_session(conn) as session:
            rows = [record_store.merge_row(spec, entity_row(spec, row)) for row in session.scalars(statement)]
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
                    service_facts.enqueue_return(source, parent, conn=publication_work(conn))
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
    from core.storage.email.allocation_reads import parent_has_allocations

    # 与派生领取争用同一母记录行锁；检查与删除不能跨事务，否则会删除刚被子地址引用的母资源。
    # 历史大小写重复行仍按完整邮箱一起处理，逐行保留被子地址引用的恢复资料。
    changed = False
    with record_store.transaction() as conn:
        model = record_model(spec)
        statement = select(model).where(func.lower(model.email) == func.lower(str(email or '').strip())).order_by(
            model.id).with_for_update()
        with orm_session(conn) as session:
            parents = [record_store.merge_row(spec, entity_row(spec, row)) for row in session.scalars(statement)]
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
                    service_facts.enqueue_return(source, parent, conn=publication_work(conn))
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
    from sqlalchemy import func, select
    from core.storage.orm.record_entities import record_model
    from core.storage.orm.session import orm_session

    result = {status: 0 for status in statuses}
    model = record_model(spec)
    record_store.init()
    status = func.coalesce(model.status, 'available')
    statement = select(status.label('status'), func.count().label('count'),
        func.count().filter(model.data['email_invalid'].astext == 'true').label('invalid_count')).where(
            func.coalesce(model.status, '') != 'tombstone',
            func.coalesce(model.data['pool_deleted_at'].astext, '') == '').group_by(status)
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        rows = session.execute(statement).mappings().all()
    for row in rows:
        result[str(row["status"])] = int(row["count"]) - (int(row["invalid_count"]) if row["status"] == "available" else 0)
    result["total"] = sum(int(row["count"]) for row in rows)
    result["email_invalid_count"] = sum(int(row["invalid_count"]) for row in rows)
    return result
