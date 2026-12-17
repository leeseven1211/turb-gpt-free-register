"""代理池租约领取、交付、释放及锚点状态收口。"""
from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.storage.proxy import leases as proxy_lease_store
from sqlalchemy import select
from sqlalchemy.orm import aliased
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session


def _has_children(conn, anchor_id: str) -> bool:
    from core.storage.proxy import pool

    if anchor_id is None:
        return False
    child = record_model(pool.LEASES)
    statement = select(child.id).where(
        child.data['pool_anchor_id'].astext == anchor_id, child.state.in_(('shared_leased', 'pool_leased')),
        child.expires_at > pool._stamp()).limit(1)
    with orm_session(conn) as session:
        return session.scalar(statement) is not None


def _mark_reuse_exhausted(conn, resource: dict, anchor: dict) -> None:
    """复用次数耗尽：有活跃子租约时等它们结束，否则立即退役。"""
    from core.storage.proxy import pool

    children = _has_children(conn, anchor["lease_id"])
    state = "shared" if children else "retired"
    pool.record_store.patch_row(pool.RESOURCES, resource["id"], {
        "reuse_exhausted": True,
        "reuse_exhausted_at": pool._stamp(),
        "state": state,
    }, conn=conn)
    resource["reuse_exhausted"] = True
    resource["state"] = state
    pool.record_store.patch_row(
        pool.LEASES, anchor["id"], {"reuse_exhausted": True, "reuse_exhausted_at": pool._stamp()}, conn=conn,
    )
    if not children:
        pool._close_anchor(conn, resource, reason="reuse_exhausted")


def _close_anchor(conn, resource: dict, *, reason: str) -> None:
    """在资源终态事务中收口独占锚点，不触碰任务子租约。"""
    from core.storage.proxy import pool

    anchor_id = str(resource.get("anchor_lease_id") or "").strip()
    if not anchor_id:
        return
    anchor = pool.record_store.get_row_by(pool.LEASES, "lease_id", anchor_id, conn=conn, for_update=True)
    if not anchor:
        return
    # 只有资源直接指向的独占锚点可以在这里收口；共享领取的子租约
    # 通过 pool_anchor_id 反向指向它，不能被资源回收误释放。
    if anchor.get("pool_anchor_id"):
        return
    if anchor.get("state") not in {"pending", "leased", "recent"}:
        return
    desired_until = resource.get("expires_at")
    if anchor.get("state") == "recent" and str(anchor.get("recent_until") or "") == str(desired_until or ""):
        return
    pool.record_store.patch_row(pool.LEASES, anchor["id"], {
        "state": "recent",
        "recent_until": desired_until,
        # 已经进入 recent 的历史事实不因每轮维护被重新计时。
        "released_at": anchor.get("released_at") or pool._stamp(),
        "release_reason": str(reason or "pool_retired")[:120],
    }, conn=conn)


def _lease_object(row: dict, resource: dict, *, shared: bool):
    from core.storage.proxy import pool
    from core.proxy.provider import ProxyLease

    return ProxyLease(
        lease_id=row["lease_id"], provider=row["provider"], proxy_url=row["proxy_url"],
        endpoint=row["endpoint"], acquired_at=pool.datetime.fromisoformat(row["acquired_at"]),
        expires_at=pool.datetime.fromisoformat(row["expires_at"]), exit_ip=row.get("exit_ip"), region=row.get("region"),
        metadata={"pool_resource_id": resource["resource_id"], "pool_anchor_id": resource["anchor_lease_id"],
                  "persistent_lease": True, "allow_reuse": shared,
                  **{key: row.get(key) for key in ("purpose", "account_id", "operation_task_id", "operation_run_id",
                                                 "registration_job_id", "route_attempt_no")}},
    )


def claim(profile_key: str, *, min_ttl: float, correlation: dict,
          allow_reuse: bool = False,
          reuse_limit: int = proxy_lease_store.REUSE_LIMIT_DEFAULT,
          profile_keys: list[str] | None = None, source_urls: list[str] | None = None,
          required_region: str | None = None, excluded_exit_ip: str | None = None,
          excluded_exit_ips: tuple[str, ...] | list[str] | set[str] | None = None):
    """只领取已检查且寿命足够的库存；此路径不执行任何网络操作。"""
    from core.storage.proxy import pool

    if allow_reuse and correlation.get("purpose") != "plan-check":
        raise ValueError("只有套餐查询允许共享代理")
    if allow_reuse or correlation.get("purpose") == "plan-check":
        reuse_limit = pool.proxy_lease_store.normalize_reuse_limit(reuse_limit)
    excluded = {
        str(value).strip()
        for value in [excluded_exit_ip, *(excluded_exit_ips or ())]
        if value is not None and str(value).strip()
    }
    pool.record_store.init()
    scope, scope_params = pool._inventory_scope(
        profile_key, profile_keys=profile_keys, source_urls=source_urls, required_region=required_region,
    )
    exhausted_exit_ip = None
    with pool.record_store.transaction() as conn, conn.cursor() as cur:
        states = ["ready", "shared"] if allow_reuse else ["ready"]
        seen_ids = []
        while True:
            # 每次只锁一个候选，其他并发领取仍可取得其余库存。
            model = aliased(record_model(pool.RESOURCES), name='r')
            statement = select(model).where(trusted_clause(scope, scope_params), model.state.in_(states),
                model.expires_at > pool._stamp(min_ttl), ~array_member(model.id, seen_ids)).order_by(model.expires_at, model.id).limit(
                    1).with_for_update(of=model, skip_locked=True)
            with orm_session(conn) as session:
                entity = session.scalar(statement)
                raw = entity_row(pool.RESOURCES, entity) if entity is not None else None
            if raw is None:
                break
            resource = pool.record_store.merge_row(pool.RESOURCES, raw)
            seen_ids.append(resource["id"])
            anchor = pool.record_store.get_row_by(
                pool.LEASES, "lease_id", resource["anchor_lease_id"], conn=conn, for_update=True,
            )
            if profile_keys is not None and anchor and (
                    anchor.get("provider") != "proxy_pool" or anchor.get("proxy_url") not in source_urls
                    or anchor.get("region") != resource.get("region")):
                continue
            if anchor and anchor["state"] == "recent":
                pool.record_store.patch_row(pool.RESOURCES, resource["id"], {"state": "retired"}, conn=conn)
                continue
            if (not anchor or not anchor.get("endpoint_owner", True) or anchor["state"] != "leased"
                    or str(anchor["expires_at"]) <= pool._stamp(min_ttl)):
                pool.record_store.patch_row(pool.RESOURCES, resource["id"], {"state": "expired"}, conn=conn)
                pool._close_anchor(conn, resource, reason="pool_anchor_stale")
                continue
            if not allow_reuse and _has_children(conn, anchor["lease_id"]):
                continue
            exit_ip = str(anchor.get("exit_ip") or "").strip()
            # 排除本次动作全部已失败出口；只跳过锁内候选，不改变库存或额外探测。
            if excluded and (not exit_ip or exit_ip in excluded):
                continue
            if correlation.get("purpose") == "plan-check" and anchor.get("exit_ip"):
                # 严格套餐查询也会计入后续共享上限；与共享领取共用同一出口锁，
                # 确保计数和插入之间不会被另一个进程穿插。
                pool.record_store.advisory_xact_lock(conn, f"proxy-exit-ip:{anchor['exit_ip']}")
            if allow_reuse and not exit_ip:
                raise ValueError("共享代理租约必须确认实际出口 IP")
            if (correlation.get("purpose") == "plan-check" and exit_ip
                    and pool.proxy_lease_store.plan_check_exit_ip_count(conn, exit_ip) >= reuse_limit):
                pool._mark_reuse_exhausted(conn, resource, anchor)
                exhausted_exit_ip = exit_ip
                continue
            allowed = {key: value for key, value in correlation.items() if key in {
                "job_id", "account_id", "purpose", "operation_task_id", "operation_run_id",
                "registration_job_id", "route_attempt_no"}}
            # 锚点负责跨池去重，任务租约单独保存；再次领取不能改写上次任务的关联。
            row = {key: anchor.get(key) for key in ("provider", "endpoint", "proxy_url", "exit_ip", "region", "expires_at")}
            row.update(allowed)
            row.update(
                lease_id=pool.uuid.uuid4().hex, state="shared_leased" if allow_reuse else "pool_leased",
                acquired_at=pool._stamp(), allow_reuse=allow_reuse, pool_resource_id=resource["resource_id"],
                pool_anchor_id=anchor["lease_id"], delivery_state="reserved", reuse_limit=reuse_limit,
                claim_min_ttl=min_ttl,
            )
            pool.record_store.insert_row(pool.LEASES, row, conn=conn)
            pool.record_store.patch_row(pool.RESOURCES, resource["id"], {
                "state": "shared" if allow_reuse else "leased",
                "last_used_at": pool._stamp(), "reuse_limit": reuse_limit,
            }, conn=conn)
            if correlation.get("purpose") == "plan-check" and anchor.get("exit_ip"):
                if pool.proxy_lease_store.plan_check_exit_ip_count(conn, anchor["exit_ip"]) >= reuse_limit:
                    pool._mark_reuse_exhausted(conn, resource, anchor)
            return pool._lease_object(row, resource, shared=allow_reuse)
    if exhausted_exit_ip:
        # 先提交耗尽的退役状态，再向调用方报告等待其他线路。
        raise pool.proxy_lease_store.ProxyReuseLimitError(exhausted_exit_ip, reuse_limit)
    return None


def mark_delivered(lease) -> bool:
    """原子确认任务已收到预留，迟到确认不能复活已取消租约。"""
    from core.storage.proxy import pool

    with pool.record_store.transaction() as conn:
        row = pool.record_store.get_row_by(pool.LEASES, "lease_id", lease.lease_id, conn=conn, for_update=True)
        if (not row or row["state"] not in {"pool_leased", "shared_leased"}
                or str(row.get("expires_at") or "") <= pool._stamp()):
            return False
        state = row.get("delivery_state", "delivered")
        if state == "not_delivered":
            return False
        if state == "reserved":
            return pool.record_store.patch_row(pool.LEASES, row["id"], {"delivery_state": "delivered"}, conn=conn)
        return state == "delivered"


def release(lease, *, reason: str, fault: bool = False, cooldown: float = 0,
            before_delivery: bool = False) -> None:
    """任务释放只改变本租约；确定未交付的预留取消才返还额度。"""
    from core.storage.proxy import pool

    with pool.record_store.transaction() as conn:
        resource = pool.record_store.get_row_by(
            pool.RESOURCES, "resource_id", lease.metadata["pool_resource_id"], conn=conn, for_update=True,
        )
        row = pool.record_store.get_row_by(pool.LEASES, "lease_id", lease.lease_id, conn=conn, for_update=True)
        if not row or row["state"] not in {"pool_leased", "shared_leased"}:
            return
        shared = row["state"] == "shared_leased"
        # before_delivery 仅由 acquire 返回前的异常路径明确声明，用于确认事务迟到的补偿。
        refundable = row.get("delivery_state") == "reserved" or (
            before_delivery and row.get("delivery_state") == "delivered")
        refund = refundable and reason in {
            "allocation_cancelled", "cancelled_before_delivery", "cancelled", "canceled"}
        current_anchor = None
        if resource and resource.get("anchor_lease_id") == row.get("pool_anchor_id"):
            current_anchor = pool.record_store.get_row_by(
                pool.LEASES, "lease_id", resource["anchor_lease_id"], conn=conn, for_update=True,
            )
        if row.get("exit_ip") and row.get("purpose") == "plan-check":
            pool.record_store.advisory_xact_lock(conn, f"proxy-exit-ip:{row['exit_ip']}")
        pool.record_store.patch_row(pool.LEASES, row["id"], {
            "state": "released", "released_at": pool._stamp(), "release_reason": reason[:120],
            "delivery_state": "not_delivered" if refund else row.get("delivery_state", "delivered"),
        }, conn=conn)
        # 旧任务的迟到释放只更新自己的历史，不能隔离或发布当前代。
        if not resource or resource.get("anchor_lease_id") != row.get("pool_anchor_id"):
            return
        if refund and resource.get("reuse_exhausted") and row.get("exit_ip"):
            count = pool.proxy_lease_store.plan_check_exit_ip_count(conn, row["exit_ip"])
            if count < int(row.get("reuse_limit") or pool.proxy_lease_store.REUSE_LIMIT_DEFAULT):
                pool.record_store.patch_row(pool.RESOURCES, resource["id"], {"reuse_exhausted": False,
                    "reuse_exhausted_at": None}, conn=conn)
                resource["reuse_exhausted"] = False
                if current_anchor:
                    pool.record_store.patch_row(pool.LEASES, current_anchor["id"], {"reuse_exhausted": False,
                        "reuse_exhausted_at": None}, conn=conn)
        if fault and not refund:
            pool.record_store.patch_row(
                pool.RESOURCES, resource["id"],
                {"state": "quarantine", "last_error_code": "transport_failure"}, conn=conn,
            )
            pool._close_anchor(conn, resource, reason="pool_fault")
        elif resource["state"] in {"leased", "shared"} and not _has_children(conn, resource["anchor_lease_id"]):
            if resource.get("reuse_exhausted"):
                pool.record_store.patch_row(pool.RESOURCES, resource["id"], {"state": "retired"}, conn=conn)
                pool._close_anchor(conn, resource, reason="reuse_exhausted")
            elif refund and str(resource["expires_at"]) <= pool._stamp(float(row.get("claim_min_ttl") or 0)):
                pool.record_store.patch_row(pool.RESOURCES, resource["id"], {"state": "retired"}, conn=conn)
                pool._close_anchor(conn, resource, reason="pool_insufficient_ttl")
            else:
                pool.record_store.patch_row(pool.RESOURCES, resource["id"], {
                    "state": "cooldown" if not shared and cooldown and not refund else "ready",
                    "cooldown_until": pool._stamp(cooldown), "last_used_at": pool._stamp(),
                }, conn=conn)
