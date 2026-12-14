"""注册重试后处理的资格复核、候选与复用回执。"""
from __future__ import annotations


def _prepare(
    cur, specs: list[RetryFollowup], *, locked_parent_contexts: dict[int, int] | None = None,
) -> PreparedFollowups:
    sources, accounts, parents, existing, latest, active, attempts, busy_accounts = owner._read(
        cur, specs, locked_parent_contexts=locked_parent_contexts,
    )
    output, rows, references, repairs = {}, [], [], []
    for spec in specs:
        source_id, account_id = int(spec.source["id"]), int(spec.account["id"])
        source, account = sources.get(source_id), accounts.get(account_id)
        parent = parents.get(source_id) if spec.action != "plan_check" else None
        source_name = f"registration-account-setup:{source_id}"
        task = existing.get(source_name) if spec.action == "twofa" else None
        previous = latest.get(task["id"]) if task else None
        if account_id in busy_accounts or parent and not parent["__lock_acquired"]:
            output[source_id] = owner._error("原账号或父任务正在更新，请刷新后重试", busy=True)
            continue
        if not source or not account:
            output[source_id] = owner._error("原注册任务或账号不存在", status=404)
            continue
        linked_attempt = attempts.get(int(source["attempt_id"])) if source.get("attempt_id") else None
        root = sources.get(int(source.get("root_job_id") or source_id))
        dispatch_root = root or source
        dispatch_attempt = (attempts.get(int(dispatch_root["attempt_id"])) if dispatch_root.get("attempt_id")
                            else linked_attempt)
        if str((dispatch_attempt or {}).get("target_status") or "").lower() == "deactivated":
            output[source_id] = {**owner._error("原注册 Attempt 已废号，不能重跑"), "deactivated": True}
            continue
        if (spec.root is not None and dispatch_root != spec.root
                or spec.attempt is not None and dispatch_attempt != spec.attempt):
            output[source_id] = owner._error("原注册任务状态或身份已变化，请刷新后重试")
            continue
        if source.get("attempt_id"):
            from core.storage.registration.account_links import registration_account_link

            identity = registration_account_link(source, root, linked_attempt)
            if identity is None or identity != (owner._email(account.get("email")), account_id):
                output[source_id] = owner._error("原注册 Attempt 与账号身份不一致")
                continue
        if (source.get("status") not in owner._TERMINAL or any(
                source.get(key) != spec.source.get(key)
                for key in ("status", "email", "email_source", "account_id", "attempt_id", "root_job_id", "updated_at")
            ) or owner._email(account.get("email")) != owner._email(spec.account.get("email"))
                or account.get("updated_at") != spec.account.get("updated_at")
                or source.get("account_id") not in (None, account_id)
                or owner._email(source.get("email")) not in ("", owner._email(account.get("email")))):
            output[source_id] = owner._error("原注册任务状态或账号身份已变化，请刷新后重试")
            continue
        if owner.common._account_is_deactivated(account):
            output[source_id] = {**owner._error("账号已废号，不能重跑"), "deactivated": True}
            continue
        if spec.action == "plan_check" and not str(account.get("access_token") or "").strip():
            output[source_id] = owner._error("账号缺少 access_token")
            continue
        if spec.action == "plan_check" and not account["__plan_available"]:
            output[source_id] = owner._error("该账号正在查询套餐", busy=True)
            continue
        if parent and parent.get("account_id") not in (None, account_id):
            output[source_id] = owner._error("原注册父任务与账号身份不一致")
            continue
        if task and (task.get("account_id") != account_id or task.get("task_type") != "account_setup_retry"):
            output[source_id] = owner._error("原账号配置任务与注册来源不一致")
            continue
        if task and not task["__lock_acquired"]:
            output[source_id] = owner._error("原账号配置正在更新，请刷新后重试", busy=True)
            continue
        if task and not task["__parent_lock_acquired"]:
            output[source_id] = owner._error("原配置父任务正在更新，请刷新后重试", busy=True)
            continue
        if task and not previous:
            output[source_id] = owner._error("原账号配置执行缺失，请刷新后重试")
            continue
        payload = dict(spec.data)
        payload["source_job_id"] = source_id
        payload["config_snapshot"] = owner.task_gateway.normalize_config_snapshot(
            spec.config_snapshot, allowlist=spec.config_allowlist,
        )
        if task and previous.get("current_status") in owner._SETUP_REUSABLE:
            old_data = previous.get("data") or {}
            old_settings, settings = old_data.get("config_snapshot") or {}, payload["config_snapshot"]
            if (any(old_settings.get(key) != settings.get(key) for key in ("password_driver", "twofa_driver"))
                    or old_data.get("proxy_country_override") != payload.get("proxy_country_override")):
                output[source_id] = owner._error("原账号已有其他驱动或国家的配置任务，不能中途切换")
                continue
            reused = {"task_id": task["id"], "run_id": previous["current_run_id"], "account_id": account_id,
                      "email": account["email"], "state": previous["current_status"]}
            output[source_id] = owner._receipt(reused, reused=True)
            references.append({"source_job_id": source_id, **reused})
            if parent and not task.get("parent_task_id"):
                repairs.append({"task_id": task["id"], "parent_task_id": parent["id"],
                                "root_task_id": parent.get("root_task_id") or parent["id"]})
            continue
        if task and (task.get("status") in owner.common._ACTIVE_RUN_STATUSES
                     or previous.get("current_status") in owner.common._ACTIVE_RUN_STATUSES):
            output[source_id] = owner._error("任务仍在执行", busy=True)
            continue
        if task:
            summary = previous.get("result_summary") or {}
            summary_statuses = {str(summary.get(key) or "").strip().lower()
                                for key in ("status", "requested_status")}
            if (str(task.get("status") or "").lower() == "deactivated"
                    or str(task.get("target_status") or "").lower() in {"deactivated", "account_deactivated"}
                    or "deactivated" in summary_statuses):
                output[source_id] = {**owner._error("账号已废号，禁止重跑"), "deactivated": True}
                continue
        if account_id in active:
            blocker = active.get(account_id)
            output[source_id] = {**owner._error("账号已有其它操作正在执行，本次缺项尚未入队，可稍后重跑", busy=True),
                "task_id": blocker["task_id"], "run_id": blocker["id"]}
            continue
        task_type, source_system, default_trigger = owner._ACTIONS[spec.action]
        data = dict(previous.get("data") or {}) if previous else {}
        data.update(task.get("data") or {} if task else {})
        data.update(payload)
        if task:
            data.update(retry_trigger=spec.trigger or default_trigger)
            data.pop("remote_intent", None)
            data.pop("remote_receipt", None)
        task_uuid = str(task["task_uuid"]) if task else owner.uuid.uuid4().hex
        run_uuid = owner.uuid.uuid4().hex
        effective_parent = task.get("parent_task_id") if task else None
        effective_parent = effective_parent or (parent["id"] if parent else None)
        rows.append({
            "source_job_id": source_id, "action": spec.action, "task_type": task_type,
            "source_system": source_system, "source_id": source_name if spec.action == "twofa" else (
                f"maintenance:plan_check:{account_id}:{owner.uuid.uuid4().hex}" if spec.action == "plan_check" else owner.uuid.uuid4().hex),
            "task_id": task["id"] if task else None, "task_uuid": task_uuid,
            "parent_task_id": effective_parent,
            "reconcile_parent": bool(task and effective_parent),
            "root_task_id": task.get("root_task_id") if task and task.get("parent_task_id") else (
                (parent.get("root_task_id") or parent["id"]) if parent else None),
            "account_id": account_id, "email": str(account["email"]),
            "trigger": spec.trigger or default_trigger, "data": owner.common._scrub(data),
            "run_no": int(previous.get("run_no") or 0) + 1 if previous else 1,
            "run_uuid": run_uuid, "event_uuid": owner.uuid.uuid4().hex,
            "resource_family": str(previous.get("resource_family") or "openai_interactive") if previous else "openai_interactive",
            "batch_id": previous.get("batch_id") if previous else None,
            "cancellation_token": owner.uuid.uuid4().hex,
            "log_file": str(owner.run_log.build_path(task_uuid=task_uuid, run_no=int(previous.get("run_no") or 0) + 1 if previous else 1, run_uuid=run_uuid)),
            "new_task": task is None,
        })
    return owner.PreparedFollowups(rows, output, references, repairs)


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.registration.retry_followups as owner
PreparedFollowups = owner.PreparedFollowups
RetryFollowup = owner.RetryFollowup
