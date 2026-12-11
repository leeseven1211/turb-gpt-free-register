"""冻结注册批次配置后持久化作业并唤醒派发。"""

import logging
import uuid

from core.registration import local_executor
from core.registration.local_executor import validate_registration_workers
from core.registration.registration_options import (
    _apply_registration_driver_snapshot,
    validate_registration_driver,
)
from datetime import datetime

logger = logging.getLogger("core.registration_service")


def submit_registration(
    count: int = 1,
    email_source: str | None = None,
    workers: int | None = None,
    *,
    debug_enabled: bool = False,
    registration_driver: str | None = None,
    proxy_wait_timeout: int | float | None = None,
) -> list[dict]:
    """
    创建 N 个持久排队任务，执行器只在共享许可允许时启动。
    email_source 会写入每个任务，任务执行时严格使用该来源，不跨平台兜底。

    Returns:
        N 个新创建的 job dict
    """
    from core.registration import service

    if workers is not None:
        workers = validate_registration_workers(workers)
    selected_driver = (
        validate_registration_driver(registration_driver)
        if registration_driver is not None
        else None
    )
    if email_source is None:
        from config import email as _email_cfg
        from core.email.provider import parse_email_sources
        email_source = parse_email_sources(_email_cfg.EMAIL_SOURCE)[0]
    from core.email.provider import validate_email_source
    email_source = validate_email_source(email_source)

    # 批次快照与请求并发一起冻结；不把整批任务压入线程池等待。
    with local_executor._executor_lock:
        # 同一批任务共享入队瞬间的国家快照；即使配置在提交循环期间热加载，
        # 也不能让同一批排队任务分裂到不同的默认国家。
        registration_snapshot = service.registration_config_snapshot(proxy_wait_timeout=proxy_wait_timeout)
        if selected_driver is not None:
            _apply_registration_driver_snapshot(registration_snapshot, selected_driver)
        service.require_registration_deployment(registration_snapshot)
        effective_workers = service.configure_submission_workers(workers)
        batch_id = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
        from core.storage.registration import bulk_submission

        jobs = bulk_submission.create_jobs(
            count=count, email_source=email_source, batch_id=batch_id, workers=effective_workers,
            config_snapshot=registration_snapshot, debug_enabled=debug_enabled,
        )
        if jobs:
            service.start_dispatcher()
            service.notify_dispatch()
    logger.info(
        "[Service] 已提交 %s 个注册任务，源=%s，driver=%s，workers=%s，debug=%s",
        count,
        email_source,
        selected_driver or registration_snapshot.get("registration_driver"),
        effective_workers,
        bool(debug_enabled),
    )
    return jobs
