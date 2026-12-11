"""构造注册重跑受理和各类后处理结果。"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.storage.registration.retry_followups import RetryFollowup


def _created_retry_result(job_id: int, action: str, job: dict) -> dict:
    return {
        "ok": True,
        "created": True,
        "reused": False,
        "message": f"已创建重试任务 #{job['id']}（{ {'codex': 'Codex 补跑', 'twofa': '账号配置补跑', 'registration_resume': '继续邮箱验证'}.get(action, '完整注册') }）",
        "source_job_id": int(job_id),
        "retry_action": action,
        "job": job,
    }


def _reused_retry_result(
    job_id: int, action: str, job: dict, *, debug_enabled: bool | None,
    retry_country: str | None = None, registration_driver: str | None = None,
) -> dict:
    from core.registration import service

    if debug_enabled is not None and bool(job.get("debug_enabled", False)) != debug_enabled:
        return {"ok": False, "error": "同一 Attempt 已有不同调试设置的运行，不能中途切换抓包", "status": 409}
    if retry_country is not None:
        active_snapshot = job.get("config_snapshot")
        if not isinstance(active_snapshot, dict):
            active_data = job.get("data")
            active_snapshot = active_data.get("config_snapshot") if isinstance(active_data, dict) else None
        observed_country = service._normalize_registration_country(job.get("proxy_region"))
        if (not isinstance(active_snapshot, dict)
                or active_snapshot.get("registration_driver") != "roxy"
                or service._snapshot_registration_country(active_snapshot) != retry_country
                or active_snapshot.get("retry_proxy_country_override") != retry_country
                or (observed_country and observed_country != retry_country)):
            return {"ok": False, "error": "同一 Attempt 已有其他国家配置的任务，不能中途切换线路", "status": 409}
    if registration_driver == "roxy":
        active_snapshot = job.get("config_snapshot")
        if not isinstance(active_snapshot, dict):
            active_data = job.get("data")
            active_snapshot = active_data.get("config_snapshot") if isinstance(active_data, dict) else None
        if not isinstance(active_snapshot, dict) or active_snapshot.get("registration_driver") != "roxy":
            return {
                "ok": False,
                "error": "同一 Attempt 已有其他驱动的任务在排队或运行",
                "status": 409,
            }
        if action == "twofa" and active_snapshot.get("twofa_driver") != "browser":
            return {
                "ok": False,
                "error": "同一 Attempt 已有其他 2FA 驱动的任务在排队或运行",
                "status": 409,
            }
    return {
        "ok": True,
        "created": False,
        "reused": True,
        "message": f"已有重试任务 #{job['id']} 在排队或运行中",
        "source_job_id": int(job_id),
        "retry_action": action,
        "job": job,
    }


def _followup_retry_result(plan: "RetryFollowup", queued: dict, *, debug_enabled: bool | None = None) -> dict:
    source_id = int(plan.source["id"])
    action = plan.action
    if debug_enabled is None:
        debug_enabled = bool(plan.source.get("debug_enabled")) if action != "twofa" else bool(plan.data.get("debug_enabled"))
    debug_notice = ({
        "debug_enabled": False,
        "debug_warning": ("原生账号配置暂不支持完整网络抓包，已保留步骤日志" if action == "twofa"
                          else "此类补跑暂不支持完整网络抓包，已正常入队并保留步骤日志"),
    } if debug_enabled else {})
    accepted, busy = bool(queued.get("accepted")), bool(queued.get("busy"))
    if action == "plan_check":
        if not accepted and not busy:
            return {"ok": False, "error": queued.get("error") or "套餐查询入队失败",
                    "status": queued.get("status", 409)}
        return {"ok": True, "created": accepted, "reused": busy, "retry_action": action,
                "source_job_id": source_id, "operation_task_id": queued.get("task_id"),
                "run_id": queued.get("run_id"), "message": "套餐查询已入队" if accepted else "已有套餐查询正在执行",
                **debug_notice}
    if action == "codex":
        if not accepted:
            return {"ok": False, "error": queued.get("error") or "Codex 补跑入队失败",
                    **queued, **debug_notice}
        return {"ok": True, "created": True, "reused": False, "retry_action": action,
                "source_job_id": source_id, "operation_task_id": queued["task_id"], "run_id": queued["run_id"],
                "job": plan.source,
                "message": f"已创建 Codex 子任务 #{queued['task_id']}，attempt #{queued['run_id']}", **debug_notice}
    if busy and not accepted:
        return {**queued, "ok": False, "status": queued.get("status", 409),
                "source_job_id": source_id, "retry_action": action,
                "error": "账号已有其它操作正在执行，本次密码缺项尚未入队，可稍后重跑", **debug_notice}
    return {
        **queued, "ok": accepted or busy, "status": 200 if accepted or busy else queued.get("status", 409),
        "created": accepted and not bool(queued.get("reused")), "reused": busy or bool(queued.get("reused")),
        "source_job_id": source_id, "retry_action": action, "operation_task_id": queued.get("task_id"),
        "message": ("账号缺项已交给原生账号配置任务" if accepted else "已有账号配置任务正在执行" if busy
                    else queued.get("error") or "账号配置任务未入队"),
        "job": plan.source, **debug_notice,
    }
