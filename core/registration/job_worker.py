"""认领一个排队注册作业并编排执行和收尾。"""

import logging

from core import db
from core.email.remail.client import RemailOrderUncertain
from core.registration.job_logs import _now_iso

logger = logging.getLogger("core.registration_service")


def _run_one_job(job_id: int, log_file: str) -> None:
    """单任务入口（线程池里跑这个）。"""
    from core.registration import service

    log_logger = logger
    service._activate_job(job_id)

    # 取消检查：用户可能在任务排队期间点了"取消排队"，把 status 改成了 cancelled。
    # 因为 Future 已经 submit 进线程池无法撤回，只能在真正执行前自检一下，跳过 cancelled 的。
    try:
        current = db.get_job(job_id)
    except Exception:
        service._deactivate_job(job_id)
        raise
    if not current:
        log_logger.info(f"[Job {job_id}] 任务记录已删除，跳过执行")
        service._deactivate_job(job_id)
        return
    batch_id = str(current.get("batch_id") or "").strip()
    try:
        batch_size = max(1, int(current.get("batch_size") or 1))
    except (TypeError, ValueError):
        batch_size = 1
    try:
        batch_workers = max(1, int(current.get("batch_workers") or 1))
    except (TypeError, ValueError):
        batch_workers = 1
    # 重试子任务要继续挂在原批次下，供 UI/统计合并展示；但它是一个新的
    # 独立执行，不应再次加入原批次的代理预取和隔离状态。
    is_retry_job = current.get("parent_job_id") is not None
    proxy_batch_id = batch_id if batch_id and batch_size > 1 and not is_retry_job else None
    proxy_batch_size = batch_size if proxy_batch_id else 1
    proxy_batch_workers = batch_workers if proxy_batch_id else 1
    if current.get("status") == "cancelled":
        log_logger.info(f"[Job {job_id}] 已被用户取消，跳过执行")
        if proxy_batch_id:
            try:
                from core.proxy.provider import finalize_registration_proxy_batch

                finalize_registration_proxy_batch(proxy_batch_id)
            except Exception:
                logger.exception("[Job %s] 收口已取消注册批次失败", job_id)
        service._deactivate_job(job_id)
        return

    try:
        claimed = service._claim_job_for_worker(job_id)
    except Exception:
        service._deactivate_job(job_id)
        raise
    if not claimed:
        # 停止/取消可能发生在工作线程刚从线程池取出任务、尚未开始执行的窗口。
        # 条件抢占失败表示数据库状态已经被控制接口改变，不能再把它启动回来。
        latest = db.get_job(job_id) or {}
        if latest.get("status") == "stopping":
            db.transition_job_status(
                job_id,
                ("stopping",),
                "stopped",
                completed_at=_now_iso(),
                error="用户手动停止",
            )
        service._deactivate_job(job_id)
        return
    service._ensure_registration_run_context(db.get_job(job_id) or current)
    # Run 初始化可能补齐 Attempt，之后的线程绑定、投影关联读取和冻结国家共用同一份启动快照。
    bound_job = db.get_job(job_id) or current
    service._bind_progress_route_context(bound_job.get("route_attempt_no") or 1)
    proxy_correlation = service._registration_proxy_correlation(job_id, bound_job)
    service._THREAD_CTX.operation_run_id = proxy_correlation.get("operation_run_id")
    service._bind_progress_route_context(bound_job.get("route_attempt_no") or 1)
    try:
        initial_route_attempt_no = max(1, int(current.get("route_attempt_no") or 1))
    except (TypeError, ValueError):
        initial_route_attempt_no = 1
    proxy_correlation.update({
        "registration_job_id": job_id,
        "route_attempt_no": initial_route_attempt_no,
    })
    registration_country = service._registration_proxy_country_for_job(bound_job)
    service._bind_progress_route_context(initial_route_attempt_no)
    service._persist_job_progress(job_id, "network", state="running", detail="正在申请或分配网络线路")
    # 代理申请回调可能由供应商适配层的其他线程触发；提前捕获步骤实例，
    # 回调不依赖目标线程的 thread-local 状态。
    initial_network_instance = service._progress_step_instance("network", "running")

    from core.registration.job_result import finish_job
    from core.registration.job_state import RegistrationJob

    job = RegistrationJob(
        job_id=job_id, current=current, logger=log_logger, batch_id=batch_id, is_retry_job=is_retry_job,
        proxy_batch_id=proxy_batch_id, proxy_batch_size=proxy_batch_size, proxy_batch_workers=proxy_batch_workers,
        proxy_correlation=proxy_correlation, registration_country=registration_country,
        initial_network_instance=initial_network_instance,
    )
    try:
        with service._JobLogContext(log_file, task_id=job_id):
            from core.registration.dispatcher import run_registration
            from core.proxy.provider import acquire_registration_proxy, mask_endpoint, mask_ip, release_proxy

            from core.registration.job_identity import prepare_identity
            from core.registration.job_proxy import acquire_initial_proxy
            from core.registration.job_run import run_driver
            from core.registration.job_result import record_result

            job.run_registration = run_registration
            job.acquire_registration_proxy = acquire_registration_proxy
            job.mask_endpoint = mask_endpoint
            job.mask_ip = mask_ip
            job.release_proxy = release_proxy
            acquire_initial_proxy(job)
            prepare_identity(job)
            result = run_driver(job)
            record_result(job, result)
    except RemailOrderUncertain as exc:
        job.diagnostic_error = exc
        # 邮箱供应商可能已经扣款；即使尚未取得地址，也不能按普通失败重新下单。
        message = "Remail 邮箱订单结果待核验，请先核对原订单，禁止直接重试下单"
        safe_details = exc.safe_details()
        job.unknown_facts = {
            "outcome": "request_unknown",
            "cause_code": "remail_order_request_unknown",
            "safe_details": safe_details,
        }
        from core.registration.progress_async import flush_job_progress

        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        db.finish_job_progress(job_id, success=False, detail=message)
        db.update_job(
            job_id,
            status="request_unknown",
            error=f"request_unknown: {message}",
            completed_at=_now_iso(),
        )
        log_logger.warning("[Job %s] %s", job_id, message)
    except service.StopRequested as exc:
        from core.registration.progress_async import flush_job_progress

        service._retain_job_email(job.email, str(exc), source=str(current.get("email_source") or "") or None)
        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        db.finish_job_progress(job_id, success=False, detail="用户手动停止", failure_state="stopped")
        log_logger.warning(f"[Job {job_id}] 已停止: {exc}")
        db.update_job(
            job_id,
            status="stopped",
            error="用户手动停止",
            completed_at=_now_iso(),
        )
    except Exception as exc:
        job.diagnostic_error = exc
        err_text = f"{type(exc).__name__}: {exc}"
        try:
            from core.registration.debug import capture_current_failure
            capture_current_failure(err_text[:1000])
        except Exception:
            logger.exception("[Job %s] 保存失败诊断现场失败", job_id)
        service._retain_job_email(job.email, err_text, source=str(current.get("email_source") or "") or None)
        from core.registration.progress_async import flush_job_progress

        if getattr(exc, "request_unknown", False):
            flush_job_progress(job_id, drop_running=True, timeout=3.0)
            db.finish_job_progress(job_id, success=False, detail="Butler 邮箱领取结果待核验，保留原领取意图")
            db.update_job(job_id, status="request_unknown", error=err_text[:500], completed_at=_now_iso())
            return
        if service.is_stop_requested(job_id):
            log_logger.warning(f"[Job {job_id}] 停止中捕获异常，按停止处理: {type(exc).__name__}: {exc}")
            flush_job_progress(job_id, drop_running=True, timeout=3.0)
            db.finish_job_progress(job_id, success=False, detail="用户手动停止", failure_state="stopped")
            db.update_job(
                job_id,
                status="stopped",
                error="用户手动停止",
                completed_at=_now_iso(),
            )
            return
        log_logger.exception(f"[Job {job_id}] 异常")
        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        db.finish_job_progress(job_id, success=False, detail=err_text[:300])
        db.update_job(
            job_id,
            status="failed",
            proxy_status="failed" if job.proxy_lease is None else "leased",
            error=f"{type(exc).__name__}: {exc}"[:500],
            completed_at=_now_iso(),
        )
    finally:
        finish_job(job)
