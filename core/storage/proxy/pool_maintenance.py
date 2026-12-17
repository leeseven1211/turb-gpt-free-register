"""代理池活动库存维护与终态历史回收。"""
from __future__ import annotations
from sqlalchemy import and_, func, literal, or_, select
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session


def _terminal_is_old(row: dict) -> bool:
    from core.storage.proxy import pool

    value = row.get("updated_at") or row.get("expires_at") or row.get("created_at")
    return bool(value and str(value) <= pool._stamp(-pool._HISTORY_RETENTION_SECONDS))


def _anchor_is_active(anchor: dict | None) -> bool:
    from core.storage.proxy import pool

    if not anchor:
        return False
    state = str(anchor.get("state") or "")
    if state == "recent":
        return bool(anchor.get("recent_until") and str(anchor["recent_until"]) > pool._stamp())
    return state in {"pending", "leased", "shared_pending", "shared_leased", "pool_leased"} and (
        not anchor.get("expires_at") or str(anchor["expires_at"]) > pool._stamp()
    )


def _purge_old_terminal(conn, resource: dict) -> bool:
    """有界清理已保留足够久且没有活跃关联的资源历史。"""
    from core.storage.proxy import pool

    anchor_id = str(resource.get("anchor_lease_id") or "").strip()
    if anchor_id and pool._has_children(conn, anchor_id):
        return False
    anchor = pool.record_store.get_row_by(pool.LEASES, "lease_id", anchor_id, conn=conn, for_update=True) if anchor_id else None
    if pool._anchor_is_active(anchor):
        return False
    if anchor:
        pool.record_store.delete_rows(pool.LEASES, [anchor["id"]], conn=conn)
    return bool(pool.record_store.delete_rows(pool.RESOURCES, [resource["id"]], conn=conn))


def maintenance(*, max_idle: float, min_ready: int, min_ttl: float = 0,
                max_size: int | None = None, warm_profiles: set[str] | None = None) -> list[dict]:
    """回收过期/空闲库存，并恢复中断的检查；绝不将失联任务租约再次分配。"""
    from core.storage.proxy import pool

    # 直接调用存储维护也先合并，避免同进程的重复调用先借连接再竞争锁。
    if not pool._maintenance_lock.acquire(blocking=False):
        return []
    try:
        pool.record_store.init()
        retired = pool._maintain_active(
            max_idle=max_idle, min_ready=min_ready, min_ttl=min_ttl,
            max_size=max_size, warm_profiles=warm_profiles,
        )
        try:
            pool._maintain_terminal_history()
        except Exception as exc:
            # 活动状态已提交；历史整理失败留待下一轮，仍交付本轮的内存索引收口。
            pool.logger.warning("代理池历史维护失败：code=proxy_pool_history_maintenance_failed error=%s", type(exc).__name__)
        return retired
    finally:
        pool._maintenance_lock.release()


def _locked_inventory(conn, pool):
    """资源先锁，锚点按主键顺序锁。忙碌锚点与缺失锚点分别处理。"""
    model, lease = record_model(pool.RESOURCES), record_model(pool.LEASES)
    now = pool._stamp()
    statement = select(model).where(
        model.state.in_(('fetching', 'checking', 'ready', 'leased', 'shared', 'rotation_wait', 'cooldown', 'quarantine')),
        or_(model.expires_at <= now, model.state.in_(('checking', 'ready', 'shared', 'quarantine')),
            and_(model.state == 'cooldown', func.coalesce(model.data['cooldown_until'].astext, '') <= now)),
    ).order_by(model.id.desc()).with_for_update(skip_locked=True)
    with orm_session(conn) as session:
        rows = [pool.record_store.merge_row(pool.RESOURCES, entity_row(pool.RESOURCES, entity))
                for entity in session.scalars(statement)]
        wanted = {row["anchor_lease_id"] for row in rows if row.get("anchor_lease_id")}
        if not wanted:
            return rows, {}
        fields = (lease.lease_id, lease.state, lease.endpoint_owner, lease.expires_at)
        matches = array_member(lease.lease_id, wanted)
        anchors = select(*fields).where(matches).order_by(lease.id).with_for_update(skip_locked=True).cte("locked")
        # 全部命中时只扫一次租约。未命中时在同一语句快照内查漏，禁止再尝试加锁。
        incomplete = select(func.count()).select_from(anchors).scalar_subquery() < len(wanted)
        busy_query = select(*fields, literal(False)).where(
            incomplete, matches, lease.lease_id.not_in(select(anchors.c.lease_id)))
        result = select(anchors, literal(True).label('acquired')).union_all(busy_query)
        locked, busy = {}, set()
        for row in session.execute(result):
            if row.acquired:
                locked[row.lease_id] = row
            else:
                busy.add(row.lease_id)
        rows = [row for row in rows if row.get("anchor_lease_id") not in busy]
        return rows, locked


def _child_deadlines(conn, pool, rows, idle_at, over_capacity):
    """资源与锚点锁内一次取出最晚子租约到期时间，消费时再核实时效。"""
    check_ready = over_capacity or any(row['state'] in ('ready', 'shared')
                                       and row['last_used_at'] < idle_at for row in rows)
    states = {'shared', 'quarantine'}
    if check_ready:
        states.update(('ready', 'cooldown'))
    wanted = {row['anchor_lease_id'] for row in rows if row['state'] in states and row.get('anchor_lease_id') is not None}
    if not wanted:
        return {}
    lease = record_model(pool.LEASES)
    owner = lease.data['pool_anchor_id'].astext
    statement = select(owner, func.max(lease.expires_at)).where(
        lease.state.in_(('shared_leased', 'pool_leased')), lease.expires_at > pool._stamp(),
        array_member(owner, wanted),
    ).group_by(owner)
    with orm_session(conn) as session:
        return {key: until for key, until in session.execute(statement)}


def _maintain_active(*, max_idle: float, min_ready: int, min_ttl: float,
                     max_size: int | None, warm_profiles: set[str] | None) -> list[dict]:
    """容量状态使用短事务；忙碌的重复维护不等待容量锁或业务资源行锁。"""
    from core.storage.proxy import pool

    retired = []
    started = pool.time.monotonic()
    with pool.record_store.transaction() as conn:
        connected = pool.time.monotonic()
        if not pool.record_store.try_advisory_xact_lock(conn, "proxy-pool-capacity"):
            return retired
        locked = pool.time.monotonic()
        rows, anchors = _locked_inventory(conn, pool)
        # 被其他任务锁定的资源仍计入容量，跳过维护不允许产生额外槽位。
        live_count = 0 if max_size is None else pool.record_store.count_rows(
            pool.RESOURCES, where=lambda resource: resource.state.in_(pool.LIVE), conn=conn)
        idle_at = pool._stamp(-max_idle)
        deadlines = _child_deadlines(conn, pool, rows, idle_at, max_size is not None and live_count > max_size)
        ready_by_profile: dict[str, list[dict]] = {}
        closed_ready_ids: set[int] = set()
        anchor_resource_ids: dict[str, set[int]] = {}
        for row in rows:
            if row.get("anchor_lease_id"):
                anchor_resource_ids.setdefault(row["anchor_lease_id"], set()).add(row["id"])

        def remove_closed(row):
            ids = anchor_resource_ids.get(row.get("anchor_lease_id"), {row["id"]})
            closed_ready_ids.update(ids)

        def occupied(row):
            return deadlines.get(row["anchor_lease_id"], "") > pool._stamp()

        def ready_rows(profile):
            cutoff = pool._stamp(min_ttl)
            for item in rows:
                anchor = anchors.get(item["anchor_lease_id"])
                if (item["state"] == "ready" and item["profile_key"] == profile
                        and item["expires_at"] > cutoff and item.get("reuse_exhausted") is not True
                        and item.get("reuse_exhausted") != "true"
                        and anchor and anchor.state == "leased" and anchor.endpoint_owner
                        and (anchor.expires_at or "") > cutoff and not occupied(item)):
                    yield {**item, "anchor_expires_at": anchor.expires_at}

        for row in rows:
            expired = row["expires_at"] <= pool._stamp()
            if row["state"] in {"cooldown", "quarantine"}:
                if expired:
                    pool.record_store.patch_row(pool.RESOURCES, row["id"], {"state": "expired"}, conn=conn)
                    pool._close_anchor(conn, row, reason="pool_expired")
                    remove_closed(row)
                    retired.append(row)
                elif row["state"] == "quarantine" and not occupied(row):
                    pool.record_store.patch_row(pool.RESOURCES, row["id"], {"state": "retired"}, conn=conn)
                    pool._close_anchor(conn, row, reason="quarantine_retired")
                    remove_closed(row)
                    retired.append(row)
                    live_count -= 1
                elif row["state"] == "cooldown" and row.get("cooldown_until", "") <= pool._stamp():
                    state = "ready" if max_size is None or live_count < max_size else "retired"
                    pool.record_store.patch_row(pool.RESOURCES, row["id"], {"state": state}, conn=conn)
                    if state == "ready":
                        live_count += 1
                        row["state"] = "ready"
                        ready_by_profile.pop(row["profile_key"], None)
                    else:
                        pool._close_anchor(conn, row, reason="pool_capacity_retired")
                        remove_closed(row)
                        retired.append(row)
                continue
            if row["state"] == "shared" and not occupied(row) and not expired:
                # 子租约仅在显式释放后结束；进程失联仍保留至自然到期。
                if row.get("reuse_exhausted"):
                    pool.record_store.patch_row(pool.RESOURCES, row["id"], {"state": "retired"}, conn=conn)
                    pool._close_anchor(conn, row, reason="reuse_exhausted")
                    remove_closed(row)
                    retired.append(row)
                    row["state"] = "retired"
                    live_count -= 1
                    continue
                else:
                    pool.record_store.patch_row(pool.RESOURCES, row["id"], {"state": "ready"}, conn=conn)
                    row["state"] = "ready"
                    ready_by_profile.pop(row["profile_key"], None)
            if row["state"] == "checking":
                pool.record_store.patch_row(pool.RESOURCES, row["id"], {"state": "retired", "owner_token": None}, conn=conn)
                pool._close_anchor(conn, row, reason="check_retired")
                remove_closed(row)
                retired.append(row)
                row["state"] = "retired"
                live_count -= 1
                continue
            idle = row["state"] == "ready" and row["last_used_at"] < idle_at
            if idle:
                if row["profile_key"] not in ready_by_profile:
                    ready_by_profile[row["profile_key"]] = list(ready_rows(row["profile_key"]))
                ttl_cutoff = pool._stamp(min_ttl)
                ready = ready_by_profile[row["profile_key"]]
                recoverable = {item["id"] for item in ready if item["id"] not in closed_ready_ids
                               and item["expires_at"] > ttl_cutoff and item["anchor_expires_at"] > ttl_cutoff}
                minimum = min_ready if warm_profiles is None or row["profile_key"] in warm_profiles else 0
                idle = len(recoverable) > minimum
            too_short = row["state"] == "ready" and row["expires_at"] <= pool._stamp(min_ttl)
            over_capacity = (max_size is not None and live_count > max_size
                             and row["state"] == "ready"
                             and not occupied(row))
            if expired or idle or too_short or over_capacity:
                state = "expired" if expired else "retired"
                pool.record_store.patch_row(pool.RESOURCES, row["id"], {"state": state, "owner_token": None}, conn=conn)
                pool._close_anchor(conn, row, reason="pool_expired" if expired else "pool_retired")
                # 同锚点的库存同时失去准入；在本轮集合中扣除，避免逐行重复查询。
                remove_closed(row)
                retired.append(row)
                live_count -= 1
    finished = pool.time.monotonic()
    pool.logger.debug("代理池活动维护：资源=%s 连接等待=%.2fms 容量锁获取=%.2fms 持锁及提交=%.2fms",
                 len(rows), (connected - started) * 1000, (locked - connected) * 1000, (finished - locked) * 1000)
    return retired


def _maintain_terminal_history() -> None:
    """历史修复与清理独立于容量锁，有界处理且保留活跃子租约。"""
    from core.storage.proxy import pool

    with pool.record_store.transaction() as conn:
        if not pool.record_store.try_advisory_xact_lock(conn, "proxy-pool-history"):
            return
        model, lease = record_model(pool.RESOURCES), record_model(pool.LEASES)
        terminal = select(model.id).where(model.state.in_(pool.TERMINAL))
        active = select(lease.lease_id).where(lease.state.in_(("pending", "leased")))
        repair = terminal.where(model.anchor_lease_id.in_(active)).order_by(model.id).limit(200)
        cleanup = terminal.where(model.updated_at <= pool._stamp(-pool._HISTORY_RETENTION_SECONDS)).order_by(
            model.updated_at, model.id).limit(200)
        with orm_session(conn) as session:
            ids = list(session.scalars(repair.union(cleanup)))
        if not ids:
            return
        statement = select(model).where(array_member(model.id, ids), model.state.in_(('failed', 'retired', 'expired'))).order_by(
            model.id).with_for_update(skip_locked=True)
        with orm_session(conn) as session:
            rows = [pool.record_store.merge_row(pool.RESOURCES, entity_row(pool.RESOURCES, entity)) for entity in session.scalars(statement)]
        for row in rows:
            pool._close_anchor(conn, row, reason="pool_terminal_reconcile")
            if pool._terminal_is_old(row):
                pool._purge_old_terminal(conn, row)
