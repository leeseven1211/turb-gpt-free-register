"""携带注册任务关联信息领取代理。"""

import logging

logger = logging.getLogger("core.registration_service")


def _registration_proxy_correlation(job_id: int, job: dict | None) -> dict[str, int | None]:
    """Resolve durable operation IDs without making them a runtime dependency."""
    from core.registration import service

    current = job if isinstance(job, dict) else {}
    raw_data = current.get("data")
    data = raw_data if isinstance(raw_data, dict) else {}
    account_id = current.get("account_id")
    if account_id is None:
        account_id = data.get("account_id")
    operation_task_id = current.get("operation_task_id")
    if operation_task_id is None:
        operation_task_id = data.get("operation_task_id")
    operation_run_id = current.get("operation_run_id")
    if operation_run_id is None:
        operation_run_id = data.get("operation_run_id")
    if operation_run_id is None:
        operation_run_id = getattr(service._THREAD_CTX, "operation_run_id", None)

    # Projection writes may lag the legacy job row. When the mapping is already
    # present, fill the correlation from its durable task/current run; a
    # compatibility-only schema simply keeps these fields nullable.
    if operation_task_id is None:
        try:
            from core import operation_task_store

            root_job_id = int(current.get("root_job_id") or job_id)
            raw_task_type = str(current.get("job_type") or "registration").strip().lower()
            task_type = raw_task_type if raw_task_type in {
                "registration", "registration_resume", "codex_retry", "twofa_retry",
            } else "registration"
            operation_task = operation_task_store.find_task_by_source(
                "registration_chains", f"{root_job_id}:{task_type}"
            )
            if operation_task:
                operation_task_id = operation_task.get("id")
                if operation_run_id is None:
                    operation_run_id = operation_task.get("last_run_id")
                if account_id is None:
                    account_id = operation_task.get("account_id")
        except Exception:
            logger.debug("[Job %s] operation proxy correlation unavailable", job_id, exc_info=True)

    def optional_int(value: object) -> int | None:
        if value is None or str(value).strip() == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    return {
        "account_id": optional_int(account_id),
        "operation_task_id": optional_int(operation_task_id),
        "operation_run_id": optional_int(operation_run_id),
    }


def _acquire_registration_proxy_with_retries(
    *,
    acquire_proxy,
    job_id: int,
    batch_id: str | None,
    batch_size: int,
    batch_workers: int,
    progress_callback,
    log_logger: logging.Logger,
    account_id: int | None = None,
    purpose: str | None = "registration",
    operation_task_id: int | None = None,
    operation_run_id: int | None = None,
    registration_job_id: int | None = None,
    route_attempt_no: int | None = None,
    country: str | None = None,
    retry_kind: str = "proxy_acquisition",
    excluded_exit_ip: str | None = None,
    timeout: float | None = None,
):
    """兼容调用入口；供应商重试由独立池维护，任务只等待一次领取。"""
    from core.registration import service

    service.check_stop_requested()
    correlation = {
        "account_id": account_id, "purpose": purpose,
        "operation_task_id": operation_task_id, "operation_run_id": operation_run_id,
        "registration_job_id": registration_job_id if registration_job_id is not None else job_id,
        "route_attempt_no": route_attempt_no,
    }
    acquire_kwargs = {
        "job_id": job_id,
        "progress_callback": progress_callback,
        "cancel": service.check_stop_requested,
        **{key: value for key, value in correlation.items() if value is not None},
    }
    if country:
        acquire_kwargs["country"] = country
    if excluded_exit_ip:
        acquire_kwargs["excluded_exit_ip"] = excluded_exit_ip
    if timeout is not None:
        seconds = float(timeout)
        # 批次的 0 表示无限等待，不能直接传成代理池的立即到期预算。
        acquire_kwargs["timeout"] = float("inf") if seconds == 0 else seconds
    return acquire_proxy(**acquire_kwargs)
