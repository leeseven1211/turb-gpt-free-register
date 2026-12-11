"""受理注册任务的套餐查询和 Codex 后处理重跑。"""


def submit_plan_retry(
    job_id, source, account, email, account_id, root_job, attempt, debug_notice, *, followups,
):
    action = "plan_check"
    if not email or account_id is None:
        return {"ok": False, "error": "已保存账号信息不完整，无法查询套餐", "status": 409}
    if followups is not None:
        from core.accounts.plans import service as plan_service
        from core.operations import task_gateway
        from core.storage.registration.retry_followups import RetryFollowup

        if not str((account or {}).get("access_token") or "").strip():
            return {"ok": False, "error": "账号缺少 access_token", "status": 409}
        snapshot = task_gateway.normalize_config_snapshot(
            plan_service.get_config_snapshot(), allowlist=plan_service.PLAN_CONFIG_ALLOWLIST,
        )
        followups.append(RetryFollowup(
            source=source, account=account, action=action, config_snapshot=snapshot,
            config_allowlist=tuple(snapshot), trigger="registration_retry_plan_check",
            data={"timezone_offset_min": "-", "proxy_source": plan_service._captured_proxy_source("plan-check")},
            root=root_job, attempt=attempt,
        ))
        return None
    try:
        from core.accounts.plans.service import enqueue_account_plan_check

        queued = enqueue_account_plan_check(
            account_id=account_id,
            email=email,
            access_token=str((account or {}).get("access_token") or ""),
            trigger="registration_retry_plan_check",
            source_job_id=int(job_id),
        )
    except Exception as exc:
        return {"ok": False, "error": f"套餐查询入队异常：{type(exc).__name__}: {exc}", "status": 503}
    if not queued.get("accepted") and not queued.get("busy"):
        return {"ok": False, "error": queued.get("error") or "套餐查询入队失败", "status": 409}
    return {
        "ok": True,
        "created": bool(queued.get("accepted")),
        "reused": bool(queued.get("busy")),
        "retry_action": action,
        "source_job_id": int(job_id),
        "operation_task_id": queued.get("task_id"),
        "run_id": queued.get("run_id"),
        "message": "套餐查询已入队" if queued.get("accepted") else "已有套餐查询正在执行",
        **debug_notice,
    }


def submit_codex_retry(
    job_id, source, account, email, root_job, attempt, debug_notice, *, followups,
):
    action = "codex"
    # 注册任务只提供父上下文；Codex 补跑本身由原生 operation run 执行，
    # 不再额外创建 registration_job + account_action_task 两份重复记录。
    from core.codex import operation_service as codex_operation_service
    from core import operation_task_store

    if followups is not None:
        from core.storage.registration.retry_followups import RetryFollowup

        snapshot = codex_operation_service._config_snapshot()
        unavailable = codex_operation_service._deployment_unavailable(snapshot)
        if unavailable:
            return {"ok": False, "status": 503 if unavailable.get("unavailable") else 409, **unavailable}
        enabled, reason = codex_operation_service._feature_ready(snapshot)
        if not enabled:
            return {"ok": False, "status": 503, "feature": "codex_retry", "error": reason, "unavailable": True}
        followups.append(RetryFollowup(
            source=source, account=account, action=action, config_snapshot=snapshot,
            config_allowlist=tuple(snapshot), data={}, trigger="registration_job_retry",
            root=root_job, attempt=attempt,
        ))
        return None
    parent = operation_task_store.find_task_by_source(
        "registration_jobs", str(job_id), include_runs=True,
    )
    queued = codex_operation_service.submit(
        email,
        trigger="registration_job_retry",
        parent_task_id=int(parent["id"]) if parent else None,
        source_job_id=int(job_id),
    )
    if not queued.get("accepted"):
        return {
            "ok": False,
            "error": queued.get("error") or "Codex 补跑入队失败",
            "status": 503 if queued.get("unavailable") else 409,
            **queued,
        }
    return {
        "ok": True,
        "created": True,
        "reused": False,
        "message": f"已创建 Codex 子任务 #{queued['task_id']}，attempt #{queued['run_id']}",
        "source_job_id": int(job_id),
        "retry_action": action,
        "operation_task_id": queued["task_id"],
        "run_id": queued["run_id"],
        "job": source,
        **debug_notice,
    }
