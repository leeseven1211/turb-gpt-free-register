"""子地址生成、库存原子领取及业务归属绑定。"""
from __future__ import annotations

from typing import Any, Callable
from sqlalchemy import BigInteger, cast, func, select
from sqlalchemy.orm import aliased
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.email.allocation_contracts import (
    DEFAULT_MAX_CHILDREN,
    DEFAULT_TAG_LENGTH,
    EmailDerivationError,
)


from core.storage.email.allocation_binding import _bind_business


def allocate_address(*, source: str, acquisition_id: str, owner_kind: str, owner_id: Any,
                     parent_id: int | None = None, parent_ids: list[int] | None = None,
                     account_ids: list[str] | None = None, inbox_profile_id: int | None = None,
                     max_children: int = DEFAULT_MAX_CHILDREN, tag_length: int = DEFAULT_TAG_LENGTH,
                     job_id: int | None = None, attempt_id: int | None = None,
                     root_task_id: int | None = None,
                     profile_factory: Callable[[dict, Any], dict] | None = None,
                     generation_key: str | None = None, generation_request: dict | None = None,
                     failure: dict | None = None, profile_validator: Callable[[dict], bool] | None = None,
                     conn=None) -> dict | None:
    """兼容底层直接分配；人工生成传入 generation_key，只创建无归属库存。"""
    from core.storage.email import address_allocations as legacy

    if not generation_key and (not acquisition_id or not owner_kind or str(owner_id or "") == ""):
        raise ValueError("派生领取必须提供稳定领取身份和业务归属")
    if not 1 <= int(tag_length) <= 32 or int(max_children) < 0:
        raise ValueError("派生后缀长度或额度无效")
    table = legacy._parent_table(source)
    with legacy._connection(conn) as current:
        identity = f"generation:{generation_key}" if generation_key else f"acquisition:{acquisition_id}"
        record_store.advisory_xact_lock(current, f"email-address-{identity}")
        existing = (record_store.get_row_by(record_store.EMAIL_ADDRESS_ALLOCATIONS, "generation_key", generation_key, conn=current)
                    if generation_key else legacy.find_allocation(acquisition_id=acquisition_id, conn=current))
        if existing:
            if generation_key:
                return existing
            if (existing["source"], existing["owner_kind"], existing["owner_id"]) != (source, owner_kind, str(owner_id)):
                raise ValueError("领取身份已归属于其他业务")
            legacy._bind_business(existing, job_id=job_id, attempt_id=attempt_id, root_task_id=root_task_id, conn=current)
            return existing
        # SQL 先剔除配额已满的母资源，每次只锁一行；取得父锁后再次检查实际累计额度。
        conditions = ["COALESCE(status, 'available') IN ('available', 'used', 'replaced', 'reserved')",
                      "COALESCE(data->>'remote_active', 'true') <> 'false'",
                      "COALESCE(data->>'archived', 'false') <> 'true'",
                      "COALESCE(data->>'email_invalid', 'false') <> 'true'",
                      "COALESCE(data->>'disabled_reason', '') NOT IN ('remote_inactive', 'remote_missing', 'manual_disabled')",
                      "COALESCE(data->'derivation_policy'->>'enabled', 'true') <> 'false'",
                      "position('+' in split_part(p.email, '@', 1)) = 0"]
        args: list[Any] = []
        if source == "icloud_hide":
            conditions.append("NULLIF(BTRIM(p.account_id), '') IS NOT NULL")
        elif source == "outlook":
            conditions += ["COALESCE(NULLIF(BTRIM(p.data->>'client_id'), ''), NULLIF(BTRIM(p.data->>'clientId'), '')) IS NOT NULL",
                           "COALESCE(NULLIF(BTRIM(p.data->>'refresh_token'), ''), NULLIF(BTRIM(p.data->>'refreshToken'), '')) IS NOT NULL"]
        if parent_id is not None:
            conditions.append("p.id = %s")
            args.append(int(parent_id))
        if parent_ids is not None:
            conditions.append("p.id = ANY(%s)")
            args.append([int(item) for item in parent_ids])
        if account_ids is not None:
            if source != "icloud_hide":
                raise ValueError("仅 HME 母资源支持上游账号范围")
            conditions.append("p.account_id = ANY(%s)")
            args.append([str(item) for item in account_ids])
        if failure is not None:
            # 在取额前区分“没有健康母资源”和“母资源仍健康但历史额度耗尽”。
            model = aliased(record_model(table), name='p')
            statement = select(func.count()).select_from(model).where(trusted_clause(' AND '.join(conditions), args))
            with orm_session(current) as session:
                healthy = int(session.scalar(statement))
            failure.update({"reason_code": "email_derivation_capacity_exhausted" if healthy else "email_derivation_parent_unavailable",
                "reason": "合格母资源的累计生成额度已用完，请提高额度后发起新的生成请求" if healthy else "没有符合当前范围且健康可用的母邮箱，请检查母资源状态和来源范围"})
        last_id = 0
        while True:
            parent = aliased(record_model(table), name='p')
            allocation = record_model(record_store.EMAIL_ADDRESS_ALLOCATIONS)
            issued = select(allocation.parent_id, func.count().label('issued')).where(allocation.source == source).group_by(
                allocation.parent_id).subquery('issued')
            ceiling = func.coalesce(cast(parent.data['derivation_policy']['max_children'].astext, BigInteger), int(max_children))
            statement = select(parent.id).outerjoin(issued, issued.c.parent_id == parent.id).where(
                trusted_clause(' AND '.join(conditions), args), parent.id > last_id,
                func.coalesce(issued.c.issued, 0) < ceiling).order_by(parent.id).limit(1).with_for_update(of=parent)
            with orm_session(current) as session:
                selected = session.execute(statement).mappings().first()
            if not selected:
                break
            candidate_id = last_id = int(selected["id"])
            parent = record_store.get_row(table, candidate_id, conn=current)
            # 等待母资源行锁期间可能刚被标记失效，取得锁后再次确认。
            if parent.get("email_invalid"):
                continue
            policy = dict(parent.get("derivation_policy") or {})
            ceiling = int(policy.get("max_children", max_children))
            count = record_store.count_rows(record_store.EMAIL_ADDRESS_ALLOCATIONS, where="source = %s AND parent_id = %s", params=(source, candidate_id), conn=current)
            if count >= ceiling:
                continue
            profile_id = policy.get("inbox_profile_id") or inbox_profile_id
            profile = legacy.get_inbox_profile(int(profile_id), conn=current) if profile_id else None
            if not profile_id and profile_factory is not None:
                profile = profile_factory(parent, current)
                profile_id = profile.get("id") if profile else None
            if not profile_id or not profile or profile["state"] != "active" or (profile_validator is not None and not profile_validator(profile)):
                if failure is not None:
                    failure.update(reason_code="email_derivation_profile_unavailable", reason="母邮箱固定收件配置缺失或已停用，不能生成新的子地址")
                continue
            parent_address = str(parent["email"]).strip()
            for _ in range(5):
                try:
                    address, tag = legacy._new_address(parent_address, int(policy.get("tag_length", tag_length)))
                except ValueError:
                    if failure is not None:
                        failure.update(reason_code="email_derivation_address_invalid", reason="母邮箱格式或生成后的地址长度不符合邮箱限制")
                    break
                record_store.advisory_xact_lock(current, f"registered-account:{legacy.normalize_address(address)}")
                if legacy.address_is_taken(address, conn=current):
                    if failure is not None:
                        failure.update(reason_code="email_derivation_address_collision", reason="生成后缀连续与历史地址冲突，请重新发起生成请求")
                    continue
                allocation_id = record_store.insert_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, {
                    "address": address, "address_norm": legacy.normalize_address(address), "source": source,
                    "parent_kind": table.name, "parent_id": candidate_id, "parent_address": parent_address,
                    "inbox_profile_id": int(profile_id), "strategy": "plus_tag", "tag": tag,
                    "acquisition_id": None if generation_key else acquisition_id,
                    "owner_kind": None if generation_key else owner_kind, "owner_id": None if generation_key else str(owner_id),
                    "state": "available" if generation_key else "reserved", "generation_key": generation_key,
                    "policy_version": 1, "max_children_at_issue": ceiling,
                    **({"generation_request_id": generation_request["request_id"], "generation_request": generation_request}
                       if generation_request else {}),
                }, conn=current)
                if not policy.get("inbox_profile_id"):
                    # 首次成功分配即固定母资源路由，后续同母子地址不跟随全局收件箱切换。
                    record_store.patch_row(table, candidate_id, {
                        "derivation_policy": {**policy, "inbox_profile_id": int(profile_id)},
                    }, conn=current)
                allocation = legacy.get_allocation(allocation_id, conn=current)
                if not generation_key:
                    legacy._bind_business(allocation, job_id=job_id, attempt_id=attempt_id, root_task_id=root_task_id, conn=current)
                return allocation
        return None


def inventory_eligibility(source: str, *, account_ids: list[str] | None = None) -> tuple[list[str], list]:
    """容量与领取共用健康条件；既有库存不再受生成额度或全局收件箱影响。"""
    conditions = ["a.source = %s", "a.state = 'available'", "a.acquisition_id IS NULL",
        "a.owner_kind IS NULL", "a.owner_id IS NULL", "a.account_id IS NULL",
        "COALESCE(p.status, 'available') IN ('available', 'used', 'replaced', 'reserved')",
        "COALESCE(p.data->>'remote_active', 'true') <> 'false'",
        "COALESCE(p.data->>'archived', 'false') <> 'true'",
        "COALESCE(p.data->>'email_invalid', 'false') <> 'true'",
        "COALESCE(p.data->>'disabled_reason', '') NOT IN ('remote_inactive', 'remote_missing', 'manual_disabled')",
        "COALESCE(p.data->'derivation_policy'->>'enabled', 'true') <> 'false'",
        "profile.state = 'active'", "profile.connector = ANY(%s)"]
    values: list[Any] = [source, ["forward_imap", "forward_butler"] if source == "icloud_hide" else ["outlook"]]
    if source == "icloud_hide":
        conditions.append("NULLIF(BTRIM(p.account_id), '') IS NOT NULL")
        if account_ids is not None:
            conditions.append("p.account_id = ANY(%s)")
            values.append(account_ids)
    elif source == "outlook":
        conditions += ["COALESCE(NULLIF(BTRIM(p.data->>'client_id'), ''), NULLIF(BTRIM(p.data->>'clientId'), '')) IS NOT NULL",
            "COALESCE(NULLIF(BTRIM(p.data->>'refresh_token'), ''), NULLIF(BTRIM(p.data->>'refreshToken'), '')) IS NOT NULL"]
    return conditions, values


def claim_address(*, source: str, acquisition_id: str, owner_kind: str, owner_id: Any,
                  job_id=None, attempt_id=None, root_task_id=None, account_ids=None,
                  profile_validator: Callable[[dict], bool] | None = None, conn=None) -> dict | None:
    """同一意图恢复原记录，新意图仅原子领取预生成库存。"""
    from core.storage.email import address_allocations as legacy

    if not acquisition_id or not owner_kind or owner_id is None:
        raise EmailDerivationError("email_derivation_identity_conflict", "子地址领取缺少稳定业务身份")
    table = legacy._parent_table(source)
    with legacy._connection(conn) as current:
        record_store.advisory_xact_lock(current, f"email-address-acquisition:{acquisition_id}")
        previous = legacy.find_allocation(acquisition_id=acquisition_id, conn=current)
        if previous:
            if (previous["source"], previous["owner_kind"], str(previous["owner_id"])) != (source, owner_kind, str(owner_id)):
                raise EmailDerivationError("email_derivation_identity_conflict", "领取身份已归属于其他业务")
            if previous["state"] in {"retired", "replaced"}:
                raise EmailDerivationError("email_derivation_identity_conflict", "原子地址已退役或被换出，请沿原账号记录恢复")
            legacy._bind_business(previous, job_id=job_id, attempt_id=attempt_id, root_task_id=root_task_id, conn=current)
            return previous
        conditions, values = legacy.inventory_eligibility(source, account_ids=account_ids)
        joins = f"FROM {postgres_store.qualified(record_store.EMAIL_ADDRESS_ALLOCATIONS.name)} a JOIN {postgres_store.qualified(table.name)} p ON p.id = a.parent_id JOIN {postgres_store.qualified(record_store.EMAIL_INBOX_PROFILES.name)} profile ON profile.id = a.inbox_profile_id"
        last_id = 0
        allocation = aliased(record_model(record_store.EMAIL_ADDRESS_ALLOCATIONS), name='a')
        parent = aliased(record_model(table), name='p')
        profile = aliased(record_model(record_store.EMAIL_INBOX_PROFILES), name='profile')
        while True:
            with current.cursor() as cur:
                # 候选校验失败时撤销本轮行锁，不能持有多个母资源锁继续扫描。
                cur.execute("SAVEPOINT email_inventory_candidate")
            statement = select(allocation.id, allocation.parent_id).join(parent, parent.id == allocation.parent_id).join(profile,
                profile.id == allocation.inbox_profile_id).where(trusted_clause(' AND '.join(conditions), values),
                    allocation.id > last_id).order_by(allocation.id).limit(1).with_for_update(of=allocation, skip_locked=True)
            with orm_session(current) as session:
                selected = session.execute(statement).mappings().first()
            if not selected:
                with current.cursor() as cur:
                    cur.execute("RELEASE SAVEPOINT email_inventory_candidate")
                return None
            last_id = int(selected["id"])
            # 母资源更新、删除也锁同一父行，取锁后重读，避免等待期间健康状态变化。
            record_store.get_row(table, int(selected["parent_id"]), conn=current, for_update=True)
            allocation = aliased(record_model(record_store.EMAIL_ADDRESS_ALLOCATIONS), name='a')
            parent = aliased(record_model(table), name='p')
            profile = aliased(record_model(record_store.EMAIL_INBOX_PROFILES), name='profile')
            statement = select(allocation.id).join(parent, parent.id == allocation.parent_id).join(profile,
                profile.id == allocation.inbox_profile_id).where(trusted_clause(' AND '.join(conditions), values), allocation.id == last_id)
            with orm_session(current) as session:
                eligible = session.scalar(statement) is not None
            if eligible and profile_validator is not None:
                allocation = legacy.get_allocation(last_id, conn=current)
                eligible = profile_validator(legacy.get_inbox_profile(int(allocation["inbox_profile_id"]), conn=current))
            if not eligible:
                with current.cursor() as cur:
                    cur.execute("ROLLBACK TO SAVEPOINT email_inventory_candidate")
                    cur.execute("RELEASE SAVEPOINT email_inventory_candidate")
                continue
            record_store.patch_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, last_id, {
                "state": "reserved", "acquisition_id": acquisition_id,
                "owner_kind": owner_kind, "owner_id": str(owner_id), "claimed_at": legacy._now(),
            }, conn=current)
            allocation = legacy.get_allocation(last_id, conn=current)
            legacy._bind_business(allocation, job_id=job_id, attempt_id=attempt_id, root_task_id=root_task_id, conn=current)
            with current.cursor() as cur:
                cur.execute("RELEASE SAVEPOINT email_inventory_candidate")
            return allocation


def update_inventory_status(ids: list[int], state: str, *, conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    if state not in {"available", "disabled"}:
        raise EmailDerivationError("email_derivation_request_conflict", "库存操作仅支持停用或恢复可领取")
    results = []
    with legacy._connection(conn) as current:
        # 多个批量操作先按统一顺序取锁，避免选择顺序相反时互相等待。
        model = record_model(record_store.EMAIL_ADDRESS_ALLOCATIONS)
        statement = select(model.id).where(array_member(model.id, list(dict.fromkeys(ids)))).order_by(model.id).with_for_update()
        with orm_session(current) as session:
            session.scalars(statement).all()
        for allocation_id in dict.fromkeys(ids):
            row = record_store.get_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, int(allocation_id), conn=current, for_update=True)
            reason_code, reason = "", ""
            if not row:
                reason_code, reason = "email_derivation_inventory_missing", "子地址库存不存在"
            elif row["state"] not in {"available", "disabled"} or any(row.get(key) is not None for key in ("acquisition_id", "owner_kind", "owner_id", "account_id")):
                reason_code, reason = "email_derivation_inventory_assigned", "子地址已领取或绑定，不能重新投入库存"
            elif row["state"] == state:
                reason_code, reason = "email_derivation_inventory_unchanged", "库存已处于目标状态"
            else:
                record_store.patch_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, int(allocation_id), {"state": state}, conn=current)
            results.append({"id": int(allocation_id), "ok": not reason_code, "reason_code": reason_code, "reason": reason})
    updated = sum(item["ok"] for item in results)
    return {"updated": updated, "skipped": len(results) - updated, "results": results}
