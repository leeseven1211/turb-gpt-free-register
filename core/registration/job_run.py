"""用当前作业身份和代理调用注册驱动，保留原有轮转顺序。"""

from contextlib import ExitStack

from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES
from core.registration.job_rotation import RouteRotation, create_coordinator, replace_proxy
from core.registration.job_state import RegistrationJob


def run_driver(job: RegistrationJob):
    from core.browser.roxy.profile_binding import account_profile_id
    from core.network.protocol_traffic import correlation_context
    from core.registration import service
    from core.registration.route_recovery import registration_route_recovery, result_route_failure

    current, job_id = job.current, job.job_id
    log_logger = job.logger
    proxy_correlation = job.proxy_correlation
    rotation = RouteRotation()
    rotation.route_coordinator = create_coordinator(job, rotation)
    roxy_route_state = None
    roxy_route_profile = ""

    def _rotate_current_route(failure, current_proxy):
        try:
            return rotation.route_coordinator(failure, current_proxy)
        finally:
            job.proxy_lease = rotation.route_coordinator.lease
            rotation.retry_attempt = rotation.route_coordinator.used
            job.proxy_transport_failure = rotation.route_coordinator.current_lease_transport_failure
            job.proxy_cf_failure = False

    while True:
        service.check_stop_requested()
        # A missing bound Profile may be replaced during the previous
        # attempt. Re-read the durable account row before a proxy
        # retry so the next attempt opens that replacement instead of
        # retrying the stale Profile ID.
        bound_profile_id = account_profile_id(service._account_for_job(current))
        if rotation.resume_rotation_profile_id:
            if bound_profile_id and str(bound_profile_id) != rotation.resume_rotation_profile_id:
                raise RuntimeError("request_unknown: 换线后的账号环境绑定已变化，保留原 Attempt")
            bound_profile_id = rotation.resume_rotation_profile_id
        if rotation.cf_rotation_profile_id:
            if bound_profile_id and str(bound_profile_id) != rotation.cf_rotation_profile_id:
                raise RuntimeError("request_unknown: CF换线后的账号环境绑定已变化，保留原 Attempt")
            bound_profile_id = rotation.cf_rotation_profile_id
        if roxy_route_profile:
            bound_profile_id = roxy_route_profile
        job.call_options = dict(service.registration_options_for_job(current))
        # 仅本轮调用使用；不能写回任务快照或全局配置，也不能继承用户输入。
        job.call_options.pop("_resume_proxy_rotation", None)
        job.call_options.pop("_roxy_cf_proxy_rotation", None)
        job.call_options.pop("_roxy_route_recovery", None)
        if roxy_route_state is not None:
            job.call_options["_roxy_route_recovery"] = roxy_route_state
            from core.storage import registration
            private = registration.get_private_resume_context(
                int(service.registration_fact_context()["attempt_id"]), email=job.email,
            )
            job.existing_password = private.get("password") or job.existing_password
        if str(current.get("job_type") or "") == "registration_resume":
            job.call_options["_resume_proxy_rotation"] = {
                **service.registration_fact_context(),
                "retry_available": rotation.retry_attempt < rotation.route_coordinator.limit,
                "reopen_profile_id": rotation.resume_rotation_profile_id,
            }
        if (service._job_uses_local_roxy_snapshot(current)
                and str(current.get("job_type") or "") in {"registration", "registration_resume"}):
            job.call_options["_roxy_cf_proxy_rotation"] = {
                **service.registration_fact_context(),
                "retry_available": rotation.retry_attempt < rotation.route_coordinator.limit,
                "reopen_profile_id": rotation.cf_rotation_profile_id,
                "previous_cf_temporary_profile_deleted": rotation.previous_cf_temporary_profile_deleted,
            }
        with correlation_context(**{**proxy_correlation,
                "proxy_lease_id": getattr(job.proxy_lease, "lease_id", None),
                "route_attempt_no": proxy_correlation["route_attempt_no"],
                "registration_attempt_id": getattr(service._THREAD_CTX, "attempt_id", None),
                "registration_run_id": getattr(service._THREAD_CTX, "run_id", None)}), ExitStack() as active_scopes:
            rotation.route_scopes = active_scopes
            try:
                roxy_budget_exhausted = (
                    job.call_options.get("registration_driver") == "roxy"
                    and rotation.route_coordinator.used >= rotation.route_coordinator.limit
                )
                with registration_route_recovery(None if roxy_budget_exhausted else _rotate_current_route):
                    result = job.run_registration(
                        email=job.email, name=job.name, birthday=job.birthday, proxy=job.proxy_lease.proxy_url,
                        existing_password=job.existing_password or None,
                        existing_totp_secret=job.existing_totp_secret or None,
                        profile_id=bound_profile_id or None,
                        registration_options=job.call_options, email_source=job.selected_source,
                    )
            finally:
                rotation.route_scopes = None
        rotation.route_coordinator.observe_result(result)
        current_failure = result_route_failure(result)
        if (current_failure is not None and isinstance(result, dict)
                and result.get("route_recovery_ready") is True
                and result.get("route_recovery_state") is not None):
            recovered_lease = _rotate_current_route(current_failure, job.proxy_lease.proxy_url)
            if recovered_lease is None:
                break
            roxy_route_state = result["route_recovery_state"]
            roxy_route_profile = str(result.get("route_recovery_profile_id") or "")
            continue
        job.proxy_transport_failure = (
            service._confirmed_registration_proxy_transport_failure(result)
            or rotation.route_coordinator.current_lease_transport_failure
        )
        job.proxy_cf_failure = service._confirmed_registration_cf_proxy_failure(
            result, current, email=job.email, fact_context=service.registration_fact_context(),
        )
        cf_retry_permitted = service._confirmed_registration_cf_proxy_rotation(
            result, current, email=job.email, fact_context=service.registration_fact_context(),
        )
        if (cf_retry_permitted and bound_profile_id
                and result["cf_proxy_rotation_profile_id"].strip() != str(bound_profile_id)):
            cf_retry_permitted = False
        if job.proxy_cf_failure:
            retry_with_new_proxy = cf_retry_permitted and rotation.retry_attempt < service._registration_proxy_retry_limit()
        elif str(current.get("job_type") or "") == "registration_resume":
            retry_with_new_proxy = service._should_retry_registration_resume_with_new_proxy(
                result, current, rotation.retry_attempt, existing_password=job.existing_password,
            )
        else:
            retry_with_new_proxy = service._should_retry_registration_with_new_proxy(result, job.proxy_lease, rotation.retry_attempt)
        retry_with_new_proxy = retry_with_new_proxy and rotation.retry_attempt < rotation.route_coordinator.limit
        if not retry_with_new_proxy:
            if isinstance(result, dict):
                from dataclasses import asdict
                failure = result_route_failure(result)
                if failure is not None:
                    job.unknown_facts.update({
                        "route_failure": asdict(failure),
                        **({"cause_code": result["cause_code"]}
                           if isinstance(result.get("cause_code"), str)
                           and result["cause_code"] in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES else {}),
                    })
            break

        if job.proxy_cf_failure:
            rotation.cf_previous_cause = {
                "cause_code": result.get("cause_code"),
                "cause_diagnostics": dict(result.get("cause_diagnostics") or {}),
            }
            exit_ip = str(getattr(job.proxy_lease, "exit_ip", "") or "").strip()
            if not exit_ip:
                result = service._cf_proxy_new_ip_unverified_result(
                    result, previous_ip_present=False, new_ip_present=False, repeated_ip=False,
                )
                log_logger.warning("[Job %s] CF旧出口IP未知，无法核验换线差异，停止本轮内部换线", job_id)
                break
            rotation.resume_rotation_profile_id = ""
            rotation.cf_rotation_profile_id = result["cf_proxy_rotation_profile_id"].strip()
            rotation.previous_cf_temporary_profile_deleted = not bool(rotation.cf_rotation_profile_id)
            rotation.cf_failed_exit_ips.add(exit_ip)
        else:
            # 重开许可只描述上一轮实际关闭的环境，不能混用更早的CF删除事实。
            rotation.cf_rotation_profile_id = ""
            rotation.previous_cf_temporary_profile_deleted = False
            if str(current.get("job_type") or "") == "registration_resume":
                rotation.resume_rotation_profile_id = result["resume_proxy_rotation_profile_id"].strip()

        failed_replacement = replace_proxy(job, rotation, result)
        if failed_replacement is not None:
            result = failed_replacement
            break
    return result
