"""复用注册任务线路同步查询套餐并报告原执行结果。"""
from __future__ import annotations


def capture_native_plan_reference(account_id: int, access_token: str):
    """Capture the credential fence immediately before a native plan request.

    The Rust bridge may supply these references in ``_request_references``
    after the request returns. Keeping the capture at the request boundary
    prevents a later token replacement from being mistaken for the token that
    the native request actually used.
    """
    from core.accounts.plans import service as plan_service
    from core.storage.accounts.credential_results import capture_reference

    owner = plan_service._REPORTING_OWNER
    return capture_reference(
        owner.db.get_account(int(account_id)),
        account_id=int(account_id),
        expected_token=str(access_token or "").strip(),
    )


def _execute_registration_plan_job(
    owner,
    *,
    account_id: int,
    email: str,
    proxy: str,
    trigger: str,
    start_message: str,
    network_message: str,
    plan_message: str,
    fetch_result,
) -> dict:
    account_id = int(account_id)
    email = str(email or "").strip()
    trigger = str(trigger or "registration_auto")
    if not owner.db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
        return {"ok": False, "busy": True, "error": "该账号正在查询套餐"}
    task_id = owner.account_task_store.create_task(
        task_type="plan_check", account_id=account_id, email=email, trigger=trigger,
    )
    reporter = owner.TaskReporter(task_id)
    preflight_open = True
    writeback_diagnostic = {}
    try:
        if not owner.db.mark_account_plan_check_running(account_id):
            reporter.finish(
                status="cancelled",
                message="账号已删除或套餐查询状态已被重置",
                diagnostic=owner.accounts_health.stopped("preflight", "plan_check"),
            )
            return {"ok": False, "error": "账号已删除或套餐查询状态已被重置"}
        reporter.start(message=start_message)
        reporter.stage("preflight", "success", "注册后套餐查询预检通过")
        preflight_open = False
        reporter.stage("network", "success", network_message)
        reporter.stage("plan_check", "running", plan_message)
        result = fetch_result()
        owner._record_promotion_queries(reporter, result)
        owner._observe_plan_writeback(
            lambda: owner.db.update_account_plan_check(acc_id=account_id, result=result),
            result=result, diagnostic=writeback_diagnostic,
        )
        owner._log_plan_result(email, trigger, result)
        ok = bool(result.get("ok"))
        reporter.stage(
            "plan_check", "success" if ok else "failed",
            "注册后套餐查询成功" if ok else "注册后套餐查询失败",
            level="INFO" if ok else "ERROR",
            detail={
                "http_status": result.get("http_status"),
                "current_plan_type": result.get("current_plan_type"),
                "plus_promo_kind": result.get("plus_promo_kind"),
                "account_promotions": result.get("account_promotions"),
            },
        )
        summary = owner._plan_result_summary(result)
        status = "success" if ok else "failed"
        reporter.finish(
            status=status,
            message="注册后套餐查询成功" if ok else "注册后套餐查询失败",
            error=result.get("error") if not ok else None,
            result_summary=summary,
            diagnostic=owner.accounts_health.plan_observation(
                result, summary=summary, status=status, writeback=writeback_diagnostic,
            ),
            route={"network_route": "registration_proxy", "proxy_used": proxy},
            validation_method="access_token",
        )
        return result
    except Exception as exc:
        from core.storage.accounts.credential_results import bind_exception

        result = bind_exception({
            "ok": False,
            "checked_at": owner.datetime.now().isoformat(timespec="seconds"),
            "error": f"{type(exc).__name__}: {str(exc)[:180]}",
        }, exc)
        try:
            owner.db.update_account_plan_check(acc_id=account_id, result=result)
        except Exception:
            owner.logger.exception("[Plan] 写入同步查询异常状态失败: account_id=%s", account_id)
        owner.logger.exception("[Plan] 注册代理同步查询异常: %s", email)
        reporter.stage(
            "preflight" if preflight_open else "plan_check", "failed",
            "注册后套餐查询预检失败" if preflight_open else "注册后套餐查询异常",
            level="ERROR", detail={"error": result["error"]},
        )
        reporter.finish(
            status="failed",
            message="注册后套餐查询异常",
            error=result["error"],
            diagnostic=owner.accounts_health.plan_observation(
                writeback_diagnostic.get("result", result), summary={}, status="failed",
                stage="preflight" if preflight_open else "plan_check", exception=exc, writeback=writeback_diagnostic,
            ),
            route={"network_route": "registration_proxy", "proxy_used": proxy},
            validation_method="access_token",
        )
        return result


def check_registration_account_plan(
    owner,
    *,
    account_id: int,
    email: str,
    access_token: str,
    proxy: str,
    session=None,
    timezone_offset_min: str = "-",
    trigger: str = "registration_auto",
    config_snapshot: dict | None = None,
) -> dict:
    """用注册任务的同一代理同步查询套餐，返回后调用方才可释放代理租约。"""
    query_kwargs = {
        "account_id": int(account_id),
        "email": str(email or "").strip(),
        "access_token": str(access_token or "").strip(),
        "trigger": str(trigger or "registration_auto"),
        "proxy": str(proxy or "").strip(),
        "timezone_offset_min": str(timezone_offset_min or "-"),
    }
    if session is not None:
        query_kwargs["session"] = session
    if config_snapshot is not None:
        query_kwargs["config_snapshot"] = config_snapshot
    return _execute_registration_plan_job(
        owner,
        account_id=int(account_id),
        email=email,
        proxy=proxy,
        trigger=trigger,
        start_message="注册完成，开始自动查询套餐",
        network_message="复用注册任务网络线路",
        plan_message="复用注册线路请求套餐接口",
        fetch_result=lambda: owner._query_account_plan(**query_kwargs),
    )


def persist_native_registration_plan_check(
    owner=None,
    *,
    account_id: int,
    email: str,
    access_token: str,
    proxy: str,
    native_plan: dict | None,
    trigger: str = "registration_auto",
) -> dict:
    """持久化 Rust 注册内查套餐的原始结果（零 HTTP，复用既有任务、占锁与投影管道）。"""
    from core.accounts.plans import service as plan_service
    from core.kernels.rust.sentinel_rs.plan_projection import (
        attempt_has_request,
        project_native_plan_attempt,
        project_native_plan_check,
    )
    from core.storage.accounts.credential_results import bind_result
    from core.storage.accounts.credentials import CredentialReference

    owner = owner or plan_service._REPORTING_OWNER

    def fetch_native() -> dict:
        raw_result = project_native_plan_check(native_plan, access_token=access_token, proxy=proxy)
        observations = []
        assigned_references = native_plan.get("_request_references") if isinstance(native_plan, dict) else None
        # The references are private Python fences captured before each Rust
        # request. A child event is JSON data and must never be able to provide
        # a forged account/revision/observation tuple. ``registration.py``
        # attaches these as a tuple after the native process returns.
        trusted_references = (
            assigned_references
            if isinstance(assigned_references, tuple)
            and all(
                isinstance(reference, CredentialReference)
                and reference.account_id == int(account_id)
                and reference.expected_token == str(access_token or "").strip()
                and reference.observation_id > 0
                for reference in assigned_references
            )
            else ()
        )

        def assigned_reference(phase: str, index: int):
            if index < len(trusted_references):
                return trusted_references[index]
            return None

        if isinstance(native_plan, dict):
            for index, phase in enumerate(("initial", "recheck")):
                attempt = native_plan.get(phase)
                if not isinstance(attempt, dict):
                    continue
                # An attempt that never dispatched a request is still shown in
                # the task result, but must not become credential evidence.
                if not attempt_has_request(attempt):
                    continue
                if index < len(trusted_references):
                    reference = assigned_reference(phase, index)
                else:
                    # Missing the request-boundary fence is deliberately
                    # non-authoritative. Capturing one after the response
                    # would make an untrusted or legacy event look like the
                    # credential used by Rust.
                    reference = None
                observations.append((
                    reference,
                    project_native_plan_attempt(
                        attempt, access_token=access_token, proxy=proxy,
                    ),
                ))
        if not observations:
            # CredentialResult treats a ``None`` reference as a non-authoritative
            # result. This preserves plan failure/diagnostics without changing
            # token liveness when no HTTP request was sent.
            return bind_result(raw_result, None, observations=[(None, raw_result)])
        return bind_result(raw_result, observations[-1][0], observations=observations)

    return _execute_registration_plan_job(
        owner,
        account_id=int(account_id),
        email=email,
        proxy=proxy,
        trigger=trigger,
        start_message="注册完成，开始保存 Rust 内核查询的套餐结果",
        network_message="已复用 Rust 注册内网络会话",
        plan_message="正在投影并写入 Rust 套餐查询结果",
        fetch_result=fetch_native,
    )
