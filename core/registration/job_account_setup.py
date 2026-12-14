"""将注册后的账号缺项交给持久配置任务。"""

from typing import TYPE_CHECKING

from core import db
from core.registration.account_field_facts import (
    _account_plan_ready,
    _account_twofa_ready,
)

if TYPE_CHECKING:
    from core.storage.registration.retry_followups import RetryFollowup


def _submit_registration_account_setup(
    source: dict, account: dict, snapshot: dict, *, debug_enabled: bool = False,
    _followups: list["RetryFollowup"] | None = None,
    _root: dict | None = None, _attempt: dict | None = None,
) -> dict | None:
    """原注册缺项交给原生账号 Run，执行器负责真实账号租约和重启恢复。"""
    from config.account import completion_settings
    from core.accounts.password_evidence import password_is_confirmed
    from core.operations import task_gateway
    from core import operation_task_store
    from core.runtime.capabilities import account_setup_unavailable

    base_settings = completion_settings()
    setting_keys = {
        "password_enabled", "twofa_enabled", "plan_check_enabled", "password_driver",
        "twofa_driver", "plan_check_driver", "password_proxy_mode", "twofa_proxy_mode",
        "plan_check_proxy_mode", "twofa_browser_fallback_enabled", "twofa_protocol_reauth_enabled",
        "protocol_version", "auth_password_email_fallback", "auth_raw_context_enabled",
    }
    settings = {key: value for key, value in base_settings.items() if key in setting_keys}
    driver = str(snapshot.get("registration_driver") or "protocol_oss_2")
    protocol_account = driver in {"protocol_oss_2", "sentinel_rs"}
    password_required = protocol_account or bool(snapshot.get("password_enabled", True))
    twofa_required = bool(snapshot.get("twofa_enabled", True))
    plan_required = bool(snapshot.get("plan_check_enabled", True))
    settings.update(
        password_enabled=password_required, twofa_enabled=twofa_required,
        plan_check_enabled=plan_required,
        password_driver="protocol" if protocol_account else "roxy",
        twofa_driver="protocol" if protocol_account else str(snapshot.get("twofa_driver") or "browser"),
    )
    steps = set()
    if password_required and not password_is_confirmed(account):
        steps.add("password")
    if twofa_required and not _account_twofa_ready(account):
        steps.add("twofa")
    if plan_required and not _account_plan_ready(account):
        steps.add("plan_check")
    if not steps:
        return {"ok": True, "created": False, "reused": True, "ready": True,
                "source_job_id": int(source["id"]), "retry_action": "twofa",
                "message": "账号已满足原注册密码、套餐和 2FA 要求", "job": source}
    unavailable = account_setup_unavailable(steps, settings)
    if unavailable:
        return {"ok": False, "status": 503, **unavailable}
    source_id = f"registration-account-setup:{int(source['id'])}"
    data = {
        "steps": sorted(steps), "required_steps": sorted(steps),
        "task_trigger": "registration_job_retry", "source_job_id": int(source["id"]),
        "registration_attempt_id": source.get("attempt_id"), "debug_enabled": bool(debug_enabled),
        "proxy_country_override": snapshot.get("retry_proxy_country_override") if driver == "roxy" else None,
    }
    captured = task_gateway.normalize_config_snapshot(settings, allowlist=tuple(settings))
    if _followups is not None:
        from core.storage.registration.retry_followups import RetryFollowup

        _followups.append(RetryFollowup(
            source=source, account=account, action="twofa", config_snapshot=captured,
            config_allowlist=tuple(captured), data=data, trigger="registration_job_retry",
            root=_root, attempt=_attempt,
        ))
        return None
    existing = operation_task_store.find_task_by_source("webui_runtime", source_id)
    parent = operation_task_store.find_task_by_source(
        "registration_jobs", str(source["id"]), include_runs=True,
    )
    if existing:
        existing = operation_task_store.get_task(int(existing["id"]), include_events=False) or existing
        if existing.get("status") in {"queued", "running", "cancelling", "settling", "waiting"}:
            runs = existing.get("runs") or []
            run_data = (runs[-1].get("data") or {}) if runs else existing.get("data") or {}
            active_settings = run_data.get("config_snapshot") or {}
            if (active_settings.get("password_driver") != settings["password_driver"]
                    or active_settings.get("twofa_driver") != settings["twofa_driver"]
                    or run_data.get("proxy_country_override") != data["proxy_country_override"]):
                return {"ok": False, "status": 409, "error": "原账号已有其他驱动或国家的配置任务，不能中途切换"}
            queued = {"accepted": True, "task_id": existing["id"], "run_id": existing.get("last_run_id"), "reused": True}
        else:
            try:
                run = operation_task_store.retry_runtime_task(
                    int(existing["id"]), trigger="registration_job_retry",
                    data={**data, "config_snapshot": captured},
                    expected_previous_run_id=existing.get("last_run_id"),
                )
            except (LookupError, ValueError) as exc:
                return {"ok": False, "status": 409, "error": str(exc)}
            except Exception as exc:
                if getattr(exc, "sqlstate", None) == "23505":
                    return {"ok": False, "accepted": False, "busy": True, "status": 409,
                            "error": "账号已有其它操作正在执行，本次密码缺项尚未入队，可稍后重跑"}
                raise
            if run.get("dependency_stale"):
                return {"ok": False, "status": 409, "error": "原账号配置执行已更新，请读取当前任务后重跑"}
            task_gateway.notify_dispatch()
            queued = {"accepted": True, "task_id": existing["id"], "run_id": run["id"], "reused": False}
    else:
        queued = task_gateway.submit_durable_operation(
            task_type="account_setup_retry", account_id=int(account["id"]),
            email=str(account.get("email") or source.get("email") or ""),
            trigger="registration_job_retry", source_system="webui_runtime",
            source_id=source_id, idempotency_key=source_id,
            parent_task_id=int(parent["id"]) if parent else None,
            resource_family="openai_interactive", data=data,
            config_snapshot=captured, config_allowlist=tuple(captured),
        )
        if queued.get("busy") and not queued.get("accepted"):
            return {**queued, "ok": False, "status": 409,
                    "source_job_id": int(source["id"]), "retry_action": "twofa",
                    "error": "账号已有其它操作正在执行，本次密码缺项尚未入队，可稍后重跑"}
    accepted = bool(queued.get("accepted"))
    busy = bool(queued.get("busy"))
    if accepted and queued.get("task_id"):
        if parent and existing and not existing.get("parent_task_id"):
            operation_task_store.link_registration_setup_parent(
                task_id=int(queued["task_id"]), job_id=int(source["id"]), parent_task_id=int(parent["id"]),
            )
        from core.storage.registration.job_commands import link_account_setup_task

        link_account_setup_task(int(source["id"]), task_id=int(queued["task_id"]), repository=db)
    return {
        **queued, "ok": accepted or busy, "status": 200 if accepted or busy else 409,
        "created": accepted and not bool(queued.get("reused")),
        "reused": busy or bool(queued.get("reused")),
        "source_job_id": int(source["id"]), "retry_action": "twofa",
        "operation_task_id": queued.get("task_id"),
        "message": ("账号缺项已交给原生账号配置任务" if accepted
                    else "已有账号配置任务正在执行" if busy else queued.get("error") or "账号配置任务未入队"),
        "job": source,
        **({"debug_enabled": False, "debug_warning": "原生账号配置暂不支持完整网络抓包，已保留步骤日志"}
           if debug_enabled else {}),
    }
