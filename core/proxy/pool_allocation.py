"""代理库存等待、领取和交付确认。"""
from __future__ import annotations

import time


def acquire(*, provider: str = "1024proxy", progress_callback=None, cancel=None, timeout: float | None = None,
            allow_reuse: bool = False, reuse_limit: int | None = None,
            excluded_exit_ip: str | None = None,
            excluded_exit_ips: tuple[str, ...] | list[str] | set[str] | None = None,
            static_urls: list[str] | None = None, _source_resolver=None,
            _claim_scope: dict | None = None, **kwargs):
    """任务只等待已校验库存；默认持续等待，可显式限制领取期限。"""
    from core.proxy import pool
    from core.runtime.execution_access import require_execution_component
    require_execution_component()
    from core.operations.runtime import check_cancelled

    policy = pool.settings()
    if _source_resolver is not None:
        provider, options, claim_scope = _source_resolver()
    elif pool.is_supply_source(provider):
        options = pool._provider_options(provider, **kwargs)
        claim_scope = {}
    else:
        options = {"urls": list(static_urls or [])}
        # 只有调用方明确提供目标国家时才分裂静态池 profile；保持注册和
        # 单国家旧路径的 key 与候选选择不变。
        selected_region = str(kwargs.get("region") or "").strip().upper()
        if selected_region:
            options["region"] = selected_region
        claim_scope = _claim_scope or pool._static_claim_scope(options)
    if pool.is_supply_source(provider) and not str(options["api_url"] or "").strip():
        raise ValueError(f"代理池缺少 {pool.get_source(provider).label} 提取配置")
    if provider == "proxy_pool" and not options["urls"]:
        raise ValueError("静态代理池为空")
    pool._validate_lifetime(provider, options, policy)
    profile = pool._profile(provider, options)
    if _source_resolver is None and provider == "proxy_pool":
        claim_scope = _claim_scope or pool._static_claim_scope(options)
    purpose = str(kwargs.get("purpose") or "registration")
    if allow_reuse and purpose != "plan-check":
        raise ValueError("仅套餐查询允许复用代理")
    if allow_reuse:
        from config import proxy as cfg
        reuse_limit = int(getattr(cfg, "PLAN_CHECK_PROXY_REUSE_LIMIT", 3) if reuse_limit is None else reuse_limit)
        if not 1 <= reuse_limit <= 100:
            raise ValueError("套餐查询每 IP 最多查询次数必须为 1 到 100")
    correlation = {key: kwargs.get(key) for key in ("job_id", "account_id", "operation_task_id", "operation_run_id", "registration_job_id", "route_attempt_no")}
    correlation["purpose"] = purpose
    started = time.monotonic()
    budget = max(0, float(policy["wait_timeout"] if timeout is None else timeout))
    # 配置为 0 表示持续等待；调用方显式传 timeout=0 仍表示立即到期。
    deadline = started + budget if timeout is not None or budget > 0 else None
    next_notice = started
    exhausted_message = None

    def checkpoint() -> None:
        check_cancelled("任务在等待代理线路时收到取消请求")
        if cancel:
            cancel()

    def report(message: str) -> None:
        if progress_callback:
            progress_callback(message)
        else:
            pool.logger.info("%s", message)

    with pool._lock:
        profile.waiting += 1

    def switch_profile(next_provider: str, next_options: dict, next_scope: dict) -> None:
        """校验并完成等待计数的原子迁移，失败时保留原 profile 计数。"""
        nonlocal provider, options, claim_scope, profile
        pool._validate_lifetime(next_provider, next_options, policy)
        next_profile = pool._profile(next_provider, next_options)
        if next_profile.key == profile.key:
            return
        with pool._lock:
            profile.waiting -= 1
            next_profile.waiting += 1
        provider, options, claim_scope, profile = next_provider, next_options, next_scope, next_profile

    try:
        pool.start()
        report("正在从代理池申请已校验线路")
        while True:
            checkpoint()
            if _source_resolver is not None:
                # 来源热切换只影响后续实际领取；原 deadline 与关联信息保持不变。
                next_provider, next_options, next_scope = _source_resolver()
                next_key = pool._profile_key(next_provider, next_options)
                if next_key != profile.key:
                    switch_profile(next_provider, next_options, next_scope)
            if pool._stop.is_set():
                raise pool.ProxyPoolTimeout("代理池已停止，未分配线路")
            if deadline is not None and time.monotonic() >= deadline:
                raise pool.ProxyPoolTimeout(exhausted_message or "代理池暂时没有符合要求的可用线路，领取等待超时")
            try:
                lease = pool.store.claim(profile.key, min_ttl=policy["min_ttl"],
                                    correlation=correlation, allow_reuse=allow_reuse,
                                    **({"excluded_exit_ip": excluded_exit_ip} if excluded_exit_ip else {}),
                                    **({"excluded_exit_ips": excluded_exit_ips} if excluded_exit_ips else {}),
                                    **claim_scope,
                                    **({"reuse_limit": reuse_limit} if allow_reuse else {}))
            except pool.proxy_lease_store.ProxyReuseLimitError as exc:
                # 次数耗尽后仍等待其他库存；所有轮次共用原来的领取期限。
                message = str(exc)
                if message != exhausted_message:
                    report(message)
                exhausted_message = message
                lease = None
            if lease:
                confirming_delivery = False
                lease_returned = False
                try:
                    # 配置可能在数据库领取期间切换；解析异常也必须经过
                    # 下面的补偿路径，不能让已领取租约悬空。
                    if _source_resolver is not None:
                        next_provider, next_options, next_scope = _source_resolver()
                        if pool._profile_key(next_provider, next_options) != profile.key:
                            pool.store.release(lease, reason="allocation_cancelled", cooldown=0,
                                          before_delivery=True)
                            lease_returned = True
                            switch_profile(next_provider, next_options, next_scope)
                            continue
                    checkpoint()
                    if pool._stop.is_set() or (deadline is not None and time.monotonic() >= deadline):
                        raise pool.ProxyPoolTimeout("代理池领取已超时或停止，晚到线路已归还")
                    metadata = getattr(lease, "metadata", {})
                    if isinstance(metadata, dict) and metadata.get("pool_resource_id"):
                        confirming_delivery = True
                        if not pool.store.mark_delivered(lease):
                            raise pool.ProxyPoolTimeout("代理池租约已经结束，未交付线路")
                        # 确认事务也可能等待锁或提交；返回调用方前再次检查原期限和取消。
                        checkpoint()
                        if pool._stop.is_set() or (deadline is not None and time.monotonic() >= deadline):
                            raise pool.ProxyPoolTimeout("代理池领取已超时或停止，晚到线路已归还")
                except BaseException:
                    # 事务确认已提交但尚未返回的线路也可补偿；真实交付后的普通释放不返还次数。
                    if not lease_returned:
                        pool.store.release(lease, reason="allocation_cancelled", cooldown=0,
                                      **({"before_delivery": True} if confirming_delivery else {}))
                    raise
                return lease
            if pool._stop.is_set():
                raise pool.ProxyPoolTimeout("代理池已停止，未分配线路")
            now = time.monotonic()
            if now >= next_notice:
                report(f"代理池暂无符合要求的可用线路，等待后台补货或线路释放（已等待 {int(now - started)} 秒）")
                next_notice = now + 30
            pool._stop.wait(0.2 if deadline is None else min(0.2, max(0, deadline - time.monotonic())))
    finally:
        with pool._lock:
            profile.waiting -= 1
            profile.touched = time.monotonic()
