"""应用单任务和整批注册的停止请求。"""

import logging

from core import db
from core.operations import run_log as task_run_log
from core.registration.job_logs import _now_iso

logger = logging.getLogger("core.registration_service")


def cancel_pending_jobs(*, batch_id: str | None = None) -> int:
    """
    把 status=pending 的任务批量改成 cancelled，避免它们被执行。
    如果传入 batch_id，只处理指定批次。
    已经在 running 的任务不动（线程池中无法中途打断）。
    返回成功取消的数量。
    """
    cancelled = db.cancel_pending_jobs(batch_id=batch_id)
    scope = f"批次 {batch_id}" if batch_id else "全部"
    logger.info("[Service] 已取消 %s 个排队任务（范围=%s）", cancelled, scope)
    return cancelled


def request_stop_job(job_id: int) -> dict:
    """手动停止单个注册任务。pending 直接取消；running 设置停止标记，运行线程会在检查点退出。"""
    from core.registration import service

    job = db.get_job(job_id)
    if not job:
        return {"ok": False, "error": "任务不存在", "status": 404}
    status = job.get("status")
    now_iso = _now_iso()
    if status == "pending":
        changed = db.transition_job_status(
            job_id,
            ("pending",),
            "cancelled",
            completed_at=now_iso,
            error_message="用户手动停止/取消排队",
        )
        if not changed:
            latest = db.get_job(job_id) or {}
            return request_stop_job(job_id) if latest.get("status") != status else {
                "ok": False,
                "error": "任务状态刚刚发生变化，请刷新后重试",
                "status": 409,
            }
        service._append_job_log(job_id, "用户手动停止：任务尚未运行，已取消排队。")
        return {"ok": True, "message": "排队任务已取消", "job_id": job_id, "state": "cancelled"}
    if status in ("success", "partial_success", "failed", "cancelled", "stopped", "interrupted"):
        return {"ok": True, "message": f"任务已结束：{status}", "job_id": job_id, "state": status}
    if status in ("running", "stopping"):
        with service._STOP_LOCK:
            active = int(job_id) in service._ACTIVE_JOBS
            ev = service._STOP_EVENTS.get(int(job_id)) if active else None
            if ev is not None:
                ev.set()
        if not active or ev is None:
            # Web 服务重启、线程异常退出、历史残留 stopping，或之前手动停止时只创建了 stop event
            # 但没有真实线程实例：直接落为 stopped，避免永远卡在“停止中”。
            with service._STOP_LOCK:
                service._STOP_EVENTS.pop(int(job_id), None)
                service._ACTIVE_JOBS.discard(int(job_id))
            changed = db.transition_job_status(
                job_id,
                ("running", "stopping"),
                to_status="stopped",
                completed_at=now_iso,
                error_message="用户手动停止（任务实例不存在）",
            )
            if not changed:
                latest = db.get_job(job_id) or {}
                return {
                    "ok": True,
                    "message": f"任务已结束：{latest.get('status') or 'unknown'}",
                    "job_id": job_id,
                    "state": latest.get("status") or "unknown",
                }
            service._retain_job_email(
                str(job.get("email") or "").strip() or None,
                "任务实例不存在，注册结果无法确认",
                source=str(job.get("email_source") or "") or None,
            )
            service._append_job_log(job_id, "用户手动停止：未找到运行中的任务实例，已直接标记为已停止。")
            logger.warning("[Service] 用户停止任务 #%s：任务实例不存在，已直接标记 stopped", job_id)
            return {"ok": True, "message": "任务实例不存在，已直接标记为已停止", "job_id": job_id, "state": "stopped"}
        changed = db.transition_job_status(
            job_id,
            ("running",),
            "stopping",
            error_message="用户手动停止中",
        )
        if not changed:
            latest = db.get_job(job_id) or {}
            if latest.get("status") in ("stopping", "stopped"):
                return {
                    "ok": True,
                    "message": f"任务已{('停止中' if latest.get('status') == 'stopping' else '停止')}",
                    "job_id": job_id,
                    "state": latest.get("status"),
                }
            return {
                "ok": False,
                "error": f"任务状态刚刚变为：{latest.get('status') or '未知'}",
                "status": 409,
            }
        service._append_job_log(job_id, "用户手动停止：已发送停止信号，任务会在当前步骤检查点退出。")
        logger.warning("[Service] 用户请求停止任务 #%s", job_id)
        return {"ok": True, "message": "已发送停止信号", "job_id": job_id, "state": "stopping"}
    return {"ok": False, "error": f"当前状态不支持停止：{status}", "status": 409}


def request_stop_batch(batch_id: str, *, cancel_pending: bool = False) -> dict:
    """在服务端一次处理整个注册批次，避免前端并发发出 N 个控制请求。"""
    from core.registration import service

    batch_key = str(batch_id or "").strip()
    if not batch_key:
        return {"ok": False, "error": "批次 ID 为空", "status": 400}

    from core.storage import records

    jobs = records.list_rows(records.JOBS, where="batch_id = %s", params=(batch_key,))
    if not jobs:
        return {"ok": False, "error": "批次不存在", "status": 404}

    cancelled = cancel_pending_jobs(batch_id=batch_key) if cancel_pending else 0
    from core.storage.registration.batch_stop import request_stops, retained_sources

    selected = [int(row["id"]) for row in jobs if row.get("status") in ("running", "stopping")]
    with service._STOP_LOCK:
        active = {ident for ident in selected if ident in service._ACTIVE_JOBS and service._STOP_EVENTS.get(ident) is not None}
        for ident in active:
            service._STOP_EVENTS[ident].set()
        for ident in set(selected) - active:
            service._STOP_EVENTS.pop(ident, None)
            service._ACTIVE_JOBS.discard(ident)
    outcomes = request_stops(selected, active_job_ids=active, now_iso=_now_iso())
    missing_sources = retained_sources([
        row.get("email") for row in outcomes.values()
        if row.get("_stop_changed") and row.get("status") == "stopped" and not row.get("email_source")
    ])
    stopping = 0
    stopped = 0
    completed = 0
    for ident in selected:
        row = outcomes.get(ident) or {}
        state = row.get("status")
        if state == "stopping":
            stopping += 1
        elif state == "stopped":
            stopped += 1
        elif state in ("success", "failed", "cancelled", "partial_success"):
            completed += 1
        if not row.get("_stop_changed"):
            continue
        if state == "stopped":
            service._retain_job_email(str(row.get("email") or "").strip() or None, "任务实例不存在，注册结果无法确认",
                              source=str(row.get("email_source") or missing_sources.get(
                                  str(row.get("email") or "").strip().lower()) or "") or None)
        message = ("用户手动停止：未找到运行中的任务实例，已直接标记为已停止。" if state == "stopped"
                   else "用户手动停止：已发送停止信号，任务会在当前步骤检查点退出。")
        task_run_log.append(row.get("log_file"), level="WARNING", message=message, task_id=ident,
                            stage="cancelling", event_type="run.cancel_requested")

    return {
        "ok": True,
        "batch_id": batch_key,
        "cancelled": cancelled,
        "stopping": stopping,
        "stopped": stopped,
        "completed": completed,
        "message": (
            f"已请求停止 {stopping} 个运行中任务"
            + (f"，取消 {cancelled} 个排队任务" if cancel_pending else "")
        ),
    }
