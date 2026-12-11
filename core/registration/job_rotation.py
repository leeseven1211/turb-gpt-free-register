"""注册驱动换线与作业层重试共用的代理租约和轮转额度。"""

import time
from contextlib import ExitStack
from dataclasses import dataclass, field

from core.registration.job_proxy import bind_proxy_lease
from core.registration.job_state import RegistrationJob
from core.registration.route_recovery import RegistrationRouteCoordinator


@dataclass(repr=False)
class RouteRotation:
    """同一个作业在各次线路尝试间延续的状态。"""

    route_scopes: ExitStack | None = None
    resume_rotation_profile_id: str = ""
    cf_rotation_profile_id: str = ""
    previous_cf_temporary_profile_deleted: bool = False
    cf_failed_exit_ips: set[str] = field(default_factory=set)
    cf_previous_cause: dict | None = None
    retry_attempt: int = 0
    route_coordinator: RegistrationRouteCoordinator | None = None


def create_coordinator(job: RegistrationJob, rotation: RouteRotation) -> RegistrationRouteCoordinator:
    from core.network.protocol_traffic import correlation_context
    from core.registration import service

    job_id, current = job.job_id, job.current
    log_logger = job.logger
    proxy_correlation = job.proxy_correlation
    registration_country = job.registration_country

    def _begin_recovery_route(reason):
        next_route_no = service.db.begin_job_route_attempt(
            job_id, retry_kind="proxy_rotation", retry_reason=reason,
        )
        proxy_correlation["route_attempt_no"] = int(next_route_no)
        service._bind_progress_route_context(next_route_no)
        service.db.update_job(job_id, proxy_status="acquiring", error=f"线路恢复：{reason}")
        service._persist_job_progress(job_id, "network", state="running", detail=f"{reason}，正在更换线路")
        return next_route_no

    def _acquire_recovery_route(*, excluded_exit_ip, route_attempt_no):
        return service._acquire_registration_proxy_with_retries(
            acquire_proxy=job.acquire_registration_proxy, job_id=job_id, batch_id=None,
            batch_size=1, batch_workers=1, country=registration_country,
            progress_callback=lambda detail: service._persist_job_progress(
                job_id, "network", state="running", detail=detail,
                route_attempt_no=route_attempt_no,
            ),
            log_logger=log_logger, excluded_exit_ip=excluded_exit_ip,
            timeout=service._job_proxy_wait_timeout(current),
            **proxy_correlation,
        )

    def _recovery_lease_ready(lease, route_no):
        bind_proxy_lease(job, lease)
        facts = service.registration_fact_context()
        from core.storage import registration

        registration.authorize_route_resume(
            int(facts["attempt_id"]), email=job.email, run_id=int(facts["run_id"]),
            execution_id=facts["execution_id"],
            previous_route_no=int(route_no) - 1, route_attempt_no=int(route_no),
        )
        if rotation.route_scopes is not None:
            rotation.route_scopes.enter_context(correlation_context(
                **proxy_correlation, proxy_lease_id=lease.lease_id,
                registration_attempt_id=facts["attempt_id"], registration_run_id=facts["run_id"],
            ))

    return RegistrationRouteCoordinator(
        job.proxy_lease, limit=service._registration_proxy_retry_limit(), delay=service._registration_proxy_retry_delay(),
        acquire=_acquire_recovery_route, release=job.release_proxy, check_stop=service.check_stop_requested,
        begin_route=_begin_recovery_route, on_lease=_recovery_lease_ready,
    )


def replace_proxy(job: RegistrationJob, rotation: RouteRotation, result):
    from core.registration import service

    job_id, current = job.job_id, job.current
    log_logger = job.logger
    proxy_correlation = job.proxy_correlation
    registration_country = job.registration_country

    rotation.retry_attempt += 1
    rotation.route_coordinator.used = rotation.retry_attempt
    retry_label = "Cloudflare挑战" if job.proxy_cf_failure else "代理线路瞬时失败"
    retry_error = "auth_cloudflare_challenge: 邮箱认证入口遭Cloudflare挑战" if job.proxy_cf_failure else str((result or {}).get("error") or "代理线路瞬时失败")[:220]
    log_logger.warning(
        "[Job %s] 注册遇到%s，释放旧线路并换线重试 (%s/%s): %s",
        job_id,
        retry_label,
        rotation.retry_attempt,
        service._registration_proxy_retry_limit(),
        retry_error,
    )
    previous_exit_ip = str(getattr(job.proxy_lease, "exit_ip", "") or "").strip()
    job.release_proxy(
        job.proxy_lease, reason="auth_cloudflare_challenge" if job.proxy_cf_failure else f"registration_proxy_retry_{rotation.retry_attempt}",
        fault=job.proxy_cf_failure or job.proxy_transport_failure,
    )
    job.proxy_lease = None
    rotation.route_coordinator.lease = None
    job.proxy_transport_failure = False
    job.proxy_cf_failure = False
    service.db.update_job(
        job_id,
        proxy_status="acquiring",
        error=f"{retry_label}，准备换线重试: {retry_error}",
    )
    next_route_no = service.db.begin_job_route_attempt(
        job_id,
        retry_kind="proxy_rotation",
        retry_reason=retry_error,
    )
    service._bind_progress_route_context(next_route_no)
    service._persist_job_progress(
        job_id,
        "network",
        state="running",
        detail=f"{retry_label}，正在更换代理重试 ({rotation.retry_attempt}/{service._registration_proxy_retry_limit()})",
    )
    retry_network_instance = service._progress_step_instance("network", "running")
    retry_delay = service._registration_proxy_retry_delay()
    if retry_delay:
        time.sleep(retry_delay)
    service.check_stop_requested()
    retry_proxy_correlation = dict(proxy_correlation)
    retry_proxy_correlation["route_attempt_no"] = int(next_route_no)
    proxy_correlation["route_attempt_no"] = int(next_route_no)
    proxy_progress_route = int(next_route_no)
    proxy_progress_run = proxy_correlation.get("operation_run_id")

    def _retry_proxy_progress(
        detail: str,
        *,
        _route=proxy_progress_route,
        _run=proxy_progress_run,
        _instance=retry_network_instance,
    ) -> None:
        service._persist_job_progress(
            job_id, "network", state="running", detail=detail,
            route_attempt_no=_route, operation_run_id=_run,
            step_instance_id=_instance,
        )

    job.proxy_lease = service._acquire_registration_proxy_with_retries(
        acquire_proxy=job.acquire_registration_proxy,
        job_id=job_id,
        # 换线仍向同一个独立池申请，供应商细节不进入任务循环。
        batch_id=None,
        batch_size=1,
        batch_workers=1,
        progress_callback=_retry_proxy_progress,
        log_logger=log_logger,
        retry_kind="proxy_rotation_acquisition",
        country=registration_country,
        excluded_exit_ip=previous_exit_ip,
        timeout=service._job_proxy_wait_timeout(current),
        **retry_proxy_correlation,
    )
    if rotation.cf_failed_exit_ips:
        new_exit_ip = str(getattr(job.proxy_lease, "exit_ip", "") or "").strip()
        if not new_exit_ip or new_exit_ip in rotation.cf_failed_exit_ips:
            job.release_proxy(job.proxy_lease, reason="auth_cloudflare_challenge", fault=True)
            job.proxy_lease = None
            service.db.update_job(job_id, proxy_status="released")
            result = service._cf_proxy_new_ip_unverified_result(
                result, previous_ip_present=True, new_ip_present=bool(new_exit_ip),
                repeated_ip=new_exit_ip in rotation.cf_failed_exit_ips,
                previous_cause=rotation.cf_previous_cause,
            )
            log_logger.warning("[Job %s] CF换线未获得可核验的新出口IP，停止本轮内部换线", job_id)
            return result
    bind_proxy_lease(job, job.proxy_lease)
    rotation.route_coordinator.lease = job.proxy_lease
    service._persist_job_progress(
        job_id,
        "email",
        state="running",
        detail="新线路已就绪，将继续使用原注册邮箱",
    )
    if not job.existing_password:
        service._persist_job_progress(
            job_id,
            "email",
            state="success",
            detail="换线重试继续使用原注册邮箱，不会改领新邮箱",
        )
    else:
        service._persist_job_progress(
            job_id,
            "email",
            state="success",
            detail="换线重试继续使用已保存账号邮箱",
        )
