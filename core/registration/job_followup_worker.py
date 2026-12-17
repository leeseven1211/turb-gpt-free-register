"""执行旧注册任务的 Codex 和 2FA 补跑。"""

import logging

from core import db
from core.codex import retry_service as codex_retry_service
from core.operations import task_gateway as account_task_store
from core.registration.admission import mark_execution_state
from core.registration.job_logs import _now_iso
from core.registration.registration_country import _normalize_registration_country

logger = logging.getLogger("core.registration_service")


def _claim_job_for_worker(job_id: int) -> bool:
    from core.registration.admission import verify_job_execution

    return verify_job_execution(job_id)


def _run_codex_retry_job(
    job_id: int,
    log_file: str,
    email: str,
    account_id: int,
    account_task_id: int | None = None,
) -> None:
    """把 Codex 补跑作为标准任务执行，并复用任务状态、日志和停止入口。"""
    from core.registration import service

    service._activate_job(job_id)
    try:
        current = db.get_job(job_id)
    except Exception:
        service._deactivate_job(job_id)
        raise
    if not current or current.get("status") == "cancelled":
        account_task_store.finish_task(
            account_task_id,
            status="cancelled",
            message="注册重试任务已取消，Codex 补跑未执行",
        )
        codex_retry_service.release(email)
        service._deactivate_job(job_id)
        return

    try:
        claimed = service._claim_job_for_worker(job_id)
    except Exception:
        service._deactivate_job(job_id)
        raise
    if not claimed:
        latest = db.get_job(job_id) or {}
        if latest.get("status") == "stopping":
            db.transition_job_status(
                job_id,
                ("stopping",),
                "stopped",
                completed_at=_now_iso(),
                error="用户手动停止",
            )
        account_task_store.finish_task(
            account_task_id,
            status="cancelled",
            message="注册重试任务未启动，已取消",
        )
        codex_retry_service.release(email)
        service._deactivate_job(job_id)
        return
    service._ensure_registration_run_context(db.get_job(job_id) or current)
    service._bind_progress_route_context((db.get_job(job_id) or current).get("route_attempt_no") or 1)
    for stage, _label in db.JOB_PROGRESS_STAGES:
        if stage not in {"codex", "complete"}:
            service._persist_job_progress(job_id, stage, state="skipped", detail="Codex 补跑任务")
    service._persist_job_progress(job_id, "codex", state="running", detail="正在补跑 Codex 授权")
    try:
        result = codex_retry_service.run_worker(
            email,
            clear_log=False,
            target_log_path=log_file,
            task_id=account_task_id,
            task_trigger="registration_job_retry",
        )
        from core.registration.progress_async import flush_job_progress

        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        now_iso = _now_iso()
        proxy_fields = {}
        if result.get("proxy_provider"):
            proxy_fields = {
                "proxy_provider": result.get("proxy_provider"),
                "proxy_region": result.get("proxy_region") or "-",
                "proxy_status": "released",
            }
        if service.is_stop_requested(job_id) or result.get("status") == "stopped":
            db.finish_job_progress(job_id, success=False, detail=str(result.get("message") or "用户手动停止")[:300], failure_state="stopped")
            db.update_job(job_id, status="stopped", email=email, account_id=account_id, error=str(result.get("message") or "用户手动停止")[:500], completed_at=now_iso, **proxy_fields)
        elif result.get("ok"):
            service._persist_job_progress(job_id, "codex", state="success", detail="Codex 补跑已确认完成", sync=True)
            db.finish_job_progress(job_id, success=True)
            db.update_job(
                job_id,
                status="success",
                email=email,
                account_id=account_id,
                completed_at=now_iso,
                **proxy_fields,
            )
        else:
            db.finish_job_progress(job_id, success=False, detail=str(result.get("message") or "Codex 补跑失败")[:300])
            db.update_job(
                job_id,
                status="failed",
                email=email,
                account_id=account_id,
                error=str(result.get("message") or "Codex 补跑失败")[:500],
                completed_at=now_iso,
                **proxy_fields,
            )
    except Exception as exc:
        from core.registration.progress_async import flush_job_progress

        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        db.finish_job_progress(job_id, success=False, detail=f"{type(exc).__name__}: {exc}"[:300])
        db.update_job(
            job_id,
            status="failed",
            error=f"{type(exc).__name__}: {exc}"[:500],
            completed_at=_now_iso(),
        )
        codex_retry_service.release(email)
        logger.exception("[Job %s] Codex 补跑异常", job_id)
    finally:
        mark_execution_state("cleaning")
        final_job = db.get_job(job_id) or {}
        final_status = str(final_job.get("status") or "failed").strip().lower()
        if final_status in {"queued", "running"} or final_status not in {
            "success", "partial_success", "failed", "stopped", "cancelled", "interrupted", "request_unknown", "manual_reconcile"
        }:
            final_status = "failed"
        service._finish_registration_run(
            final_status,
            error_message=str(final_job.get("error") or "")[:2000] or None,
            result_summary={"job_id": job_id, "action": "retry_codex", "status": final_status},
        )
        service._deactivate_job(job_id)


def _run_twofa_retry_job(
    job_id: int, log_file: str, email: str, account_id: int,
    account_task_id: int | None = None,
) -> None:
    """把升级前遗留的注册配置重跑迁交原生执行器，不伪造密码执行凭证。"""
    from core.registration import service

    service._activate_job(job_id)
    try:
        current = db.get_job(job_id)
        if not current or current.get("status") == "cancelled":
            account_task_store.finish_task(account_task_id, status="cancelled", message="注册配置重跑未启动")
            return
        if not service._claim_job_for_worker(job_id):
            latest = db.get_job(job_id) or {}
            if latest.get("status") == "stopping":
                db.transition_job_status(job_id, ("stopping",), "stopped",
                                         completed_at=_now_iso(), error="用户手动停止")
            account_task_store.finish_task(account_task_id, status="cancelled", message="注册配置重跑未获执行资格")
            return
        service._ensure_registration_run_context(db.get_job(job_id) or current)
        account = db.get_account(account_id)
        if not account:
            raise LookupError("原注册账号不存在，无法补齐配置")
        # 校验旧队列的冻结许可，不能先由当前配置补齐缺失国家。
        retry_snapshot = current.get("config_snapshot")
        if not isinstance(retry_snapshot, dict):
            retry_data = current.get("data")
            retry_snapshot = retry_data.get("config_snapshot") if isinstance(retry_data, dict) else None
        if isinstance(retry_snapshot, dict) and retry_snapshot.get("registration_driver") == "roxy":
            override = retry_snapshot.get("retry_proxy_country_override")
            if override is not None:
                from config.countries import ISO_3166_ALPHA2

                if (not isinstance(override, str) or override not in ISO_3166_ALPHA2
                        or override != _normalize_registration_country(retry_snapshot.get("proxy_country"))):
                    raise ValueError("重跑代理国家覆盖与本轮线路配置不一致")
        result = service._submit_registration_account_setup(
            current, account, service.registration_options_for_job(current),
            debug_enabled=bool(current.get("debug_enabled")),
        )
        if not result.get("ok"):
            raise RuntimeError(result.get("error") or result.get("message") or "账号配置未入队")
        status = "success" if result.get("ready") else "partial_success"
        message = str(result.get("message") or "账号配置已交给原生任务执行")
        db.finish_job_progress(job_id, success=bool(result.get("ready")), detail=message)
        db.update_job(job_id, status=status, email=email, account_id=account_id,
                      error=None if result.get("ready") else message, completed_at=_now_iso())
        account_task_store.finish_task(
            account_task_id, status=status, message=message,
            result_summary={"operation_task_id": result.get("operation_task_id"), "run_id": result.get("run_id")},
        )
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"[:500]
        db.finish_job_progress(job_id, success=False, detail=message)
        db.update_job(job_id, status="failed", error=message, completed_at=_now_iso())
        account_task_store.finish_task(account_task_id, status="failed", message=message)
        logger.exception("[Job %s] 原注册配置任务迁交失败", job_id)
    finally:
        codex_retry_service.release(email)
        mark_execution_state("cleaning")
        final_job = db.get_job(job_id) or {}
        final_status = str(final_job.get("status") or "failed")
        if final_status not in {"success", "partial_success", "failed", "cancelled", "stopped"}:
            final_status = "failed"
        service._finish_registration_run(final_status, error_message=final_job.get("error") or None,
                                 result_summary={"job_id": job_id, "action": "retry_twofa", "status": final_status})
        service._deactivate_job(job_id)
