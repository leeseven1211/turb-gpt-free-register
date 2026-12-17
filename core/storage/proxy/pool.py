"""独立代理库存与任务租约；容量和领取在 PostgreSQL 中原子协调。"""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
import threading
import time
import uuid
from sqlalchemy import bindparam, func, insert, select
from sqlalchemy.orm import aliased

from core.storage import postgres as postgres_store, records as record_store
from core.storage.proxy import leases as proxy_lease_store
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session
from core.storage.proxy.pool_leases import (
    _close_anchor, _has_children, _lease_object, _mark_reuse_exhausted, claim, mark_delivered, release,
)
from core.storage.proxy.pool_maintenance import (
    _anchor_is_active, _maintain_active, _maintain_terminal_history, _purge_old_terminal, _terminal_is_old, maintenance,
)

RESOURCES = record_store.PROXY_POOL_RESOURCES
LEASES = record_store.PROXY_LEASES
LIVE = ("fetching", "ready", "leased", "shared")
TERMINAL = ("failed", "retired", "expired")
_HISTORY_RETENTION_SECONDS = 7 * 24 * 60 * 60
_maintenance_lock = threading.Lock()
logger = logging.getLogger('core.proxy_pool_store')


def _stamp(seconds: float = 0) -> str:
    return (datetime.now() + timedelta(seconds=seconds)).isoformat(timespec="microseconds")


def _inventory_scope(profile_key: str, *, profile_keys: list[str] | None = None,
                     source_urls: list[str] | None = None, required_region: str | None = None) -> tuple[str, list]:
    """领取、补货与满池回收共用同源及实际国家条件。"""
    scope = "r.profile_key = %s"
    scope_params = [profile_key]
    if profile_keys is not None:
        from config.countries import ISO_3166_ALPHA2

        if not source_urls:
            raise ValueError("跨国家静态库存领取必须指定相同来源")
        regions = [required_region] if required_region else sorted(ISO_3166_ALPHA2)
        if required_region and required_region not in ISO_3166_ALPHA2:
            raise ValueError("静态库存目标国家必须为已知 ISO 3166-1 两位代码")
        # profile 键限定完整 URL 来源，锚点的 provider、URL 和实际国家再做 SQL 校验。
        scope = ("r.profile_key = ANY(%s) AND r.provider = 'proxy_pool' "
                 "AND r.data->>'region' = ANY(%s) AND EXISTS (SELECT 1 FROM "
                 + postgres_store.qualified(LEASES.name) + " candidate_anchor "
                 "WHERE candidate_anchor.lease_id = r.anchor_lease_id "
                 "AND candidate_anchor.provider = 'proxy_pool' AND candidate_anchor.proxy_url = ANY(%s) "
                 "AND candidate_anchor.region = r.data->>'region')")
        scope_params = [list(dict.fromkeys([profile_key, *profile_keys])), regions, source_urls]
    return scope, scope_params


def reserve_slot(profile_key: str, provider: str, *, max_size: int, timeout: float, reclaim_idle: bool = False) -> dict | None:
    """先占容量再访问供应商；多进程不会各自补满一份池。"""
    record_store.init()
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, "proxy-pool-capacity")
        return _reserve_slot(conn, profile_key, provider, max_size=max_size, timeout=timeout,
                             reclaim_idle=reclaim_idle)


def _reserve_slot(conn, profile_key: str, provider: str, *, max_size: int, timeout: float,
                  reclaim_idle: bool, protected_scope: tuple[str, list] | None = None) -> dict | None:
    """调用者持有容量事务锁，预留一个补货槽位。"""
    count = record_store.count_rows(RESOURCES, where='state = ANY(%s)', params=(list(LIVE),), conn=conn)
    if count >= max_size:
        # 有真实等待者时允许退役其他配置的空闲库存，避免旧地区占满全池。
        protected, protected_params = protected_scope or ("FALSE", [])
        model = aliased(record_model(RESOURCES), name='r')
        child = aliased(record_model(LEASES), name='child')
        occupied = select(child.id).where(child.data['pool_anchor_id'].astext == model.anchor_lease_id,
            child.state.in_(('shared_leased', 'pool_leased')), child.expires_at > _stamp()).exists()
        statement = select(model).where(bindparam('reclaim_idle', reclaim_idle), model.state == 'ready', model.profile_key != profile_key,
            trusted_clause(f'NOT ({protected})', protected_params), ~occupied).order_by(model.last_used_at).limit(1).with_for_update(
                of=model, skip_locked=True)
        with orm_session(conn) as session:
            entity = session.scalar(statement)
            raw = entity_row(RESOURCES, entity) if entity is not None else None
        if not raw or count > max_size:
            return None
        idle = record_store.merge_row(RESOURCES, raw)
        record_store.patch_row(RESOURCES, idle["id"], {"state": "retired"}, conn=conn)
        _close_anchor(conn, idle, reason="pool_rebalanced")
    row = _new_slot(profile_key, provider, timeout)
    row["id"] = record_store.insert_row(RESOURCES, row, conn=conn)
    return row


def _new_slot(profile_key: str, provider: str, timeout: float) -> dict:
    return {"resource_id": uuid.uuid4().hex, "profile_key": profile_key, "provider": provider,
            "state": "fetching", "owner_token": uuid.uuid4().hex, "expires_at": _stamp(timeout),
            "last_used_at": _stamp()}


def _reserve_profile(conn, profile_key, provider, *, wanted, max_size, timeout):
    """调用方持有容量锁，按本国剩余额度一次预留，不挤占别国库存。"""
    resource = record_model(RESOURCES)
    count = select(func.count()).select_from(resource).where(
        resource.profile_key == profile_key, resource.state.in_(LIVE))
    with orm_session(conn) as session:
        available = min(wanted, max_size - session.scalar(count))
        slots = []
        for offset in range(0, available, 500):
            group = [_new_slot(profile_key, provider, timeout) for _ in range(min(500, available - offset))]
            now = record_store._now()
            values = [dict(slot, created_at=now, updated_at=now, data={}) for slot in group]
            statement = insert(resource).values(values).returning(resource.resource_id, resource.id)
            ids = {row.resource_id: row.id for row in session.execute(statement)}
            slots.extend(dict(slot, id=ids[slot["resource_id"]]) for slot in group)
        return slots


def _available_statement(profile_key: str, *, min_ttl: float,
                         profile_keys: list[str] | None = None,
                         source_urls: list[str] | None = None, required_region: str | None = None):
    """与独占领取相同的准入条件；入库检查一次后只按剩余寿命判断。"""
    resource = aliased(record_model(RESOURCES), name='r')
    anchor = aliased(record_model(LEASES), name='anchor')
    child = aliased(record_model(LEASES), name='child')
    scope, scope_params = _inventory_scope(profile_key, profile_keys=profile_keys,
                                           source_urls=source_urls, required_region=required_region)
    fetching_at, resource_until, anchor_until, child_until = _stamp(), _stamp(min_ttl), _stamp(min_ttl), _stamp()
    # 未绑定池锚点的共享租约不占库存，必须在 NOT IN 前排除 NULL。
    owner = child.data['pool_anchor_id'].astext
    occupied = select(owner).where(owner.is_not(None), child.state.in_(('pool_leased', 'shared_leased')),
                                   child.expires_at > child_until)
    fetching = select(resource.state).where(resource.profile_key == profile_key, resource.state == 'fetching',
                                             resource.expires_at > fetching_at)
    ready = select(resource.state).join(anchor, anchor.lease_id == resource.anchor_lease_id).where(
        trusted_clause(scope, scope_params), resource.state == 'ready', resource.expires_at > resource_until,
        anchor.state == 'leased', anchor.endpoint_owner.is_(True), anchor.expires_at > anchor_until,
        func.coalesce(resource.data['reuse_exhausted'].astext, 'false') != 'true',
        resource.anchor_lease_id.not_in(occupied))
    return fetching.union_all(ready)


def availability(profile_key: str, *, min_ttl: float, conn=None,
                 profile_keys: list[str] | None = None, source_urls: list[str] | None = None,
                 required_region: str | None = None) -> dict[str, int]:
    """ready 只表示能立即独占领取的线路；fetching 仅抵扣重复补货。"""
    if conn is None:
        record_store.init()
        with postgres_store.connect() as connection:
            return availability(profile_key, min_ttl=min_ttl, conn=connection,
                                profile_keys=profile_keys, source_urls=source_urls, required_region=required_region)
    result = {"ready": 0, "fetching": 0}
    available = _available_statement(profile_key, min_ttl=min_ttl, profile_keys=profile_keys,
                                     source_urls=source_urls, required_region=required_region).subquery()
    statement = select(available.c.state, func.count()).group_by(available.c.state)
    with orm_session(conn) as session:
        result.update({state: count for state, count in session.execute(statement)})
    return result


def reserve_refill_slots(profile_key: str, provider: str, *, target: int, max_size: int,
                         min_ttl: float, limit: int, timeout: float,
                         reclaim_idle: bool = False, profile_keys: list[str] | None = None,
                         source_urls: list[str] | None = None, required_region: str | None = None,
                         profile_scope: bool = False) -> list[dict]:
    """在同一容量事务内计算缺口并预留，多个 worker 不会重复补同一份库存。"""
    record_store.init()
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, "proxy-pool-capacity")
        prepared = availability(profile_key, min_ttl=min_ttl, conn=conn,
                                profile_keys=profile_keys, source_urls=source_urls, required_region=required_region)
        deficit = min(limit, min(target, max_size) - sum(prepared.values()))
        if deficit <= 0:
            return []
        if profile_scope:
            return _reserve_profile(conn, profile_key, provider, wanted=deficit, max_size=max_size, timeout=timeout)
        protected_scope = _inventory_scope(profile_key, profile_keys=profile_keys,
                                            source_urls=source_urls, required_region=required_region) if profile_keys is not None else None
        slots = []
        for _ in range(deficit):
            slot = _reserve_slot(conn, profile_key, provider, max_size=max_size, timeout=timeout,
                                 reclaim_idle=reclaim_idle, protected_scope=protected_scope)
            if slot is None:
                break
            slots.append(slot)
        return slots


def publish(slot: dict, lease) -> bool:
    """晚到结果只能填充自己仍有效的槽位。"""
    with record_store.transaction() as conn:
        row = record_store.get_row_by(RESOURCES, "resource_id", slot["resource_id"], conn=conn, for_update=True)
        if not row or row["state"] != "fetching" or row["owner_token"] != slot["owner_token"]:
            return False
        if str(row["expires_at"]) <= _stamp() or not lease.expires_at:
            return False
        return record_store.patch_row(RESOURCES, row["id"], {
            "state": "ready", "owner_token": None, "anchor_lease_id": lease.lease_id,
            "checked_at": _stamp(), "expires_at": lease.expires_at.isoformat(timespec="microseconds"),
            "last_used_at": _stamp(), "region": lease.region, "endpoint": lease.endpoint,
            "exit_ip": lease.exit_ip, "last_error_code": None,
        }, conn=conn)


def fail_slot(slot: dict, code: str) -> None:
    with record_store.transaction() as conn:
        row = record_store.get_row_by(RESOURCES, "resource_id", slot["resource_id"], conn=conn, for_update=True)
        if row and row.get("owner_token") == slot.get("owner_token") and row["state"] == "fetching":
            record_store.patch_row(RESOURCES, row["id"], {"state": "failed", "owner_token": None,
                                                       "last_error_code": code[:80]}, conn=conn)


def counts(profile_key: str | None = None) -> dict[str, int]:
    record_store.init()
    model = record_model(RESOURCES)
    statement = select(model.state, func.count()).group_by(model.state)
    if profile_key:
        statement = statement.where(model.profile_key == profile_key)
    with postgres_store.connect() as conn, orm_session(conn) as session:
        return {state: int(count) for state, count in session.execute(statement)}


def public_items(limit: int = 200) -> list[dict]:
    from core.proxy.provider import mask_endpoint, mask_ip
    return [{"resource_id": row["resource_id"], "provider": row["provider"], "state": row["state"],
             "region": row.get("region"), "endpoint": mask_endpoint(row.get("endpoint")), "exit_ip": mask_ip(row.get("exit_ip")),
             "checked_at": row.get("checked_at"), "expires_at": row["expires_at"],
             "cooldown_until": row.get("cooldown_until"),
             "last_error_code": row.get("last_error_code")} for row in record_store.list_rows(RESOURCES, limit=min(500, max(1, limit)))]
