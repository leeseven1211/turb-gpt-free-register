"""单个注册作业的代理租约领取和进度记录。"""

from core.registration.job_state import RegistrationJob


def bind_proxy_lease(job: RegistrationJob, lease) -> None:
    from core.registration import service

    job_id = job.job_id
    attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
    if attempt_id is not None:
        metadata = getattr(lease, "metadata", None)
        if isinstance(metadata, dict):
            metadata["attempt_id"] = int(attempt_id)
    service.db.update_job(
        job_id,
        proxy_provider=lease.provider,
        proxy_status="leased",
        proxy_endpoint=job.mask_endpoint(lease.endpoint),
        proxy_exit_ip=job.mask_ip(lease.exit_ip) or "-",
        proxy_region=lease.region or "-",
        proxy_acquired_at=lease.acquired_at.isoformat(timespec="seconds"),
        proxy_expires_at=lease.expires_at.isoformat(timespec="seconds") if lease.expires_at else "-",
    )
    # 库存由独立池提前维护；本任务只记录领取租约的时间。
    service._persist_job_progress(
        job_id,
        "network",
        state="success",
        detail="网络线路已分配",
    )


def acquire_initial_proxy(job: RegistrationJob) -> None:
    from core.registration import service

    job_id = job.job_id
    log_logger = job.logger
    proxy_correlation = job.proxy_correlation
    initial_network_instance = job.initial_network_instance
    current = job.current
    proxy_batch_id = job.proxy_batch_id
    proxy_batch_size = job.proxy_batch_size
    proxy_batch_workers = job.proxy_batch_workers
    registration_country = job.registration_country

    log_logger.info(f"[Job {job_id}] 开始注册任务")
    service.db.update_job(job_id, proxy_status="acquiring")
    proxy_progress_route = int(proxy_correlation["route_attempt_no"] or 1)
    proxy_progress_run = proxy_correlation.get("operation_run_id")

    def _proxy_progress(
        detail: str,
        *,
        _route=proxy_progress_route,
        _run=proxy_progress_run,
        _instance=initial_network_instance,
    ) -> None:
        service._persist_job_progress(
            job_id, "network", state="running", detail=detail,
            route_attempt_no=_route, operation_run_id=_run,
            step_instance_id=_instance,
        )

    job.proxy_lease = service._acquire_registration_proxy_with_retries(
        acquire_proxy=job.acquire_registration_proxy,
        job_id=job_id,
        batch_id=proxy_batch_id,
        batch_size=proxy_batch_size,
        batch_workers=proxy_batch_workers,
        progress_callback=_proxy_progress,
        log_logger=log_logger,
        country=registration_country,
        timeout=service._job_proxy_wait_timeout(current),
        **proxy_correlation,
    )
    bind_proxy_lease(job, job.proxy_lease)
    service._persist_job_progress(job_id, "email", state="running", detail="正在领取或复用注册邮箱")
