"""校验并受理同一注册身份的重跑。"""

import logging
from typing import TYPE_CHECKING

from core import db
from core.registration.retry_followups import submit_codex_retry, submit_plan_retry
from core.registration.retry_policy import (
    _ATTEMPT_READ_FAILED_RETRY_REASON,
    _DEACTIVATED_ATTEMPT_RETRY_REASON,
    _build_retry_info,
)
from core.registration.retry_results import _created_retry_result, _reused_retry_result

if TYPE_CHECKING:
    from core.registration.retry_reads import _RetryFacts
    from core.storage.registration.bulk_retry import RetryAdmission
    from core.storage.registration.retry_followups import RetryFollowup


logger = logging.getLogger("core.registration_service")


def retry_job(
    job_id: int,
    workers: int | None = None,
    *,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    registration_driver: str | None = None,
    debug_enabled: bool | None = None,
    proxy_country: str | None = None,
    _admissions: list["RetryAdmission"] | None = None,
    _facts: "_RetryFacts | None" = None,
    _followups: list["RetryFollowup"] | None = None,
) -> dict | None:
    """按原身份重跑终态任务，显式驱动或国家覆盖只冻结到新子任务。"""
    from core.registration import service

    if workers is not None:
        try:
            workers = service.validate_registration_workers(workers)
        except ValueError as exc:
            return {"ok": False, "error": str(exc), "status": 400}
    if registration_driver is not None and registration_driver not in {"roxy", "protocol_oss_2"}:
        return {"ok": False, "error": "单任务驱动覆盖仅支持 roxy 或 protocol_oss_2", "status": 400}
    if debug_enabled is not None and type(debug_enabled) is not bool:
        return {"ok": False, "error": "debug_enabled 必须是布尔值", "status": 400}
    retry_country = None
    if proxy_country is not None:
        if not isinstance(proxy_country, str) or not service._normalize_registration_country(proxy_country):
            return {"ok": False, "error": "proxy_country 必须是有效的两位国家码", "status": 400}
        retry_country = service._normalize_registration_country(proxy_country)
    source = _facts.source if _facts is not None else db.get_job(job_id)
    if source is None:
        return {"ok": False, "error": "任务不存在", "status": 404}
    # 终态会先于 worker 的代理、调试记录器及浏览器资源收口写入数据库。
    # 等原 worker 完成退出后才能重跑，避免旧清理动作关闭新任务复用的现场。
    if service.is_job_worker_active(job_id):
        return {"ok": False, "error": "原任务仍在收口，暂不能重跑", "status": 409}

    if _facts is None:
        account = service._enrich_account_registration_state(service._account_for_job(source))
        retry_info = service.get_retry_info(source, account_override=account)
    else:
        account = _facts.account
        retry_info = _build_retry_info(
            source, account=account if _facts.successful is None else None,
            successful_retry=_facts.successful, attempt=_facts.source_attempt,
            attempt_read_failed=(service._attempt_id_for_job(source) is not None and _facts.source_attempt is None),
            root_job=_facts.root,
        )
    if not retry_info["retryable"]:
        reason = retry_info.get("retry_reason") or f"当前状态不支持重试：{source.get('status')}"
        return {"ok": False, "error": reason, "status": 409}

    action = str(retry_info["retry_action"])
    if retry_country is not None:
        retry_driver = registration_driver or service.registration_options_for_job(source).get("registration_driver")
        if retry_driver != "roxy" or action not in {"registration", "registration_resume", "twofa"}:
            return {"ok": False, "error": "国家覆盖仅支持 Roxy 注册、续跑或账号配置重跑", "status": 409}
    retry_debug_enabled = bool(source.get("debug_enabled", False)) if debug_enabled is None else debug_enabled
    debug_notice = ({
        "debug_enabled": False,
        "debug_warning": "此类补跑暂不支持完整网络抓包，已正常入队并保留步骤日志",
    } if retry_debug_enabled and action in {"codex", "plan_check"} else {})
    root_id = int(source.get("root_job_id") or source.get("id") or job_id)
    root_record = _facts.root if _facts is not None else db.get_job(root_id)
    root_job = root_record or source
    attempt_job = root_job if service._attempt_id_for_job(root_job) is not None else source
    if _facts is None:
        attempt, attempt_read_failed = service._read_linked_attempt_for_job(attempt_job)
    else:
        attempt = _facts.root_attempt if attempt_job is root_job else _facts.source_attempt
        attempt_read_failed = service._attempt_id_for_job(attempt_job) is not None and attempt is None
    if attempt_read_failed:
        return {"ok": False, "error": _ATTEMPT_READ_FAILED_RETRY_REASON, "status": 409}
    if service._attempt_is_deactivated(attempt):
        return {"ok": False, "error": _DEACTIVATED_ATTEMPT_RETRY_REASON, "status": 409}
    if action == "registration_resume" and not (
        service._roxy_resume_facts_match(source, root_job, account, attempt, root_id=root_id)
        or (account is None and service._pre_account_resume_facts_match(source, root_job, attempt))
    ):
        return {
            "ok": False,
            "error": "续跑仅适用于原邮箱、保存密码及注册 Attempt 均可核验的待验证账号",
            "status": 409,
        }
    if registration_driver == "roxy":
        if action not in {"registration", "registration_resume", "twofa"}:
            return {
                "ok": False,
                "error": "Roxy 驱动覆盖仅适用于注册、继续邮箱验证或账号配置重跑",
                "status": 409,
            }
    if batch_id is None:
        batch_id = str(root_job.get("batch_id") or source.get("batch_id") or "") or None
        batch_index = int(root_job.get("batch_index") or source.get("batch_index") or 1)
        batch_size = int(root_job.get("batch_size") or source.get("batch_size") or 1)
        # 同一批次的重跑沿用原额度，不能借入口 workers 覆盖历史批次限制。
        workers = max(1, int(root_job.get("batch_workers") or source.get("batch_workers") or 1))
    elif workers is None:
        workers = max(1, int(root_job.get("batch_workers") or source.get("batch_workers") or 1))
    source_email = str(source.get("email") or "").strip()
    root_email = str(root_job.get("email") or "").strip()
    email = str((account or {}).get("email") or source_email or "").strip()
    account_id = int(account["id"]) if account and account.get("id") is not None else None
    if action == "registration":
        # 普通注册重跑属于同一根任务链；根任务保存的地址才是不可替换的原邮箱。
        # 仅为兼容根记录尚未回填邮箱的历史链，才退回当前失败任务自身的快照。
        email = root_email or source_email or service._registration_identity_email(source, root_job, attempt)
    elif action == "registration_resume" and not email:
        email = service._registration_identity_email(source, root_job, attempt)
    if action == "registration":
        if root_record is None and root_id != int(source.get("id") or 0):
            return {
                "ok": False,
                "error": "原注册根任务不存在，无法确认原邮箱来源",
                "status": 409,
            }
        try:
            from core.email.provider import validate_email_source

            retry_email_source = validate_email_source(str(root_job.get("email_source") or ""))
        except ValueError:
            return {
                "ok": False,
                "error": "原邮箱来源缺失或不明确，不能切换来源或邮箱重跑",
                "status": 409,
            }
    else:
        retry_email_source = str(source.get("email_source") or root_job.get("email_source") or "outlook")
    if action == "plan_check":
        return submit_plan_retry(
            job_id, source, account, email, account_id, root_job, attempt, debug_notice, followups=_followups,
        )
    if action == "codex":
        return submit_codex_retry(
            job_id, source, account, email, root_job, attempt, debug_notice, followups=_followups,
        )
    retry_snapshot = service.registration_options_for_job(source)
    # 国家可沿任务链冻结；强制换线许可只属于本次明确请求，不能跨重跑继承。
    retry_snapshot.pop("retry_proxy_country_override", None)
    if registration_driver == "roxy":
        retry_snapshot["registration_driver"] = "roxy"
        if action == "twofa":
            retry_snapshot["twofa_driver"] = "browser"
    elif registration_driver == "protocol_oss_2":
        if action != "registration_resume":
            return {"ok": False, "error": "protocol_oss_2 覆盖仅支持继续注册", "status": 409}
        retry_snapshot["registration_driver"] = "protocol_oss_2"
    elif action == "registration_resume" and retry_snapshot.get("registration_driver") == "sentinel_rs":
        # Rust 内核没有续跑入口：复用已保存密码，交给支持原身份续跑的协议内核。
        retry_snapshot["registration_driver"] = "protocol_oss_2"
        logger.info("[Job %s] 续跑驱动自动切换：sentinel_rs -> protocol_oss_2", job_id)
    if (
        action == "registration"
        and retry_snapshot.get("registration_driver") == "sentinel_rs"
        and service._attempt_has_saved_password(attempt)
    ):
        # Rust 内核没有续跑入口：带已保存密码的重跑必须在准入前就切到协议内核，
        # 否则并发许可类型与所选驱动不一致，会秒失败。
        retry_snapshot["registration_driver"] = "protocol_oss_2"
        logger.info("[Job %s] 带已保存密码重跑，驱动自动切换：sentinel_rs -> protocol_oss_2", job_id)
    if retry_country is not None:
        retry_snapshot["proxy_country"] = retry_country
        retry_snapshot["retry_proxy_country_override"] = retry_country
    if action == "twofa":
        if not email or account_id is None:
            return {"ok": False, "error": "已保存账号信息不完整，无法执行账号补跑", "status": 409}
        return service._submit_registration_account_setup(
            source, account, retry_snapshot, debug_enabled=retry_debug_enabled,
            _followups=_followups, _root=root_job, _attempt=attempt,
        )
    unavailable = service.registration_deployment_unavailable(retry_snapshot)
    if unavailable:
        return {"ok": False, "status": 503, **unavailable}

    if _admissions is not None and action in {"registration", "registration_resume"}:
        from core.storage.registration.bulk_retry import RetryAdmission

        _admissions.append(RetryAdmission(
            source=source, root=root_job, attempt=attempt, action=action,
            email=email or None, email_source=retry_email_source,
            account=account if action == "registration_resume" else None,
            batch_id=batch_id, batch_index=batch_index, batch_size=batch_size,
            workers=workers, config_snapshot=retry_snapshot,
            debug_enabled=retry_debug_enabled,
        ))
        return None

    try:
        job_type = "registration_resume" if action == "registration_resume" else "registration"
        job, created = db.create_retry_job(
            int(job_id),
            job_type=job_type,
            email_source=retry_email_source,
            email=(email or None) if action in {"registration_resume", "registration"} else None,
            account_id=account_id if action == "registration_resume" else None,
            batch_id=batch_id,
            batch_index=batch_index,
            batch_size=batch_size,
            batch_workers=workers,
            data={"config_snapshot": retry_snapshot, "registration_dispatch_ready": False},
        )
    except LookupError as exc:
        return {"ok": False, "error": str(exc), "status": 404}
    except ValueError as exc:
        return {"ok": False, "error": str(exc), "status": 409}

    if not created:
        return _reused_retry_result(
            job_id, action, job, debug_enabled=debug_enabled,
            retry_country=retry_country, registration_driver=registration_driver,
        )

    try:
        if retry_debug_enabled and action in {"registration", "registration_resume"}:
            from core.registration.debug import patch_job
            if not patch_job(
                int(job["id"]),
                debug_enabled=True,
                debug_state="pending",
                debug_policy=dict(source.get("debug_policy") or {
                    "capture_network": True,
                    "hold_on_failure": True,
                    "preserve_success_browser": False,
                }),
            ):
                raise RuntimeError("重试任务调试设置保存失败")
            debug_job = db.get_job(int(job["id"]))
            if not debug_job or debug_job.get("debug_enabled") is not True:
                raise RuntimeError("重试任务调试设置未确认保存成功")
            job = debug_job

        service.configure_submission_workers(workers)
        service._enqueue_job(int(job["id"]), account_task_id=None)
    except Exception as exc:
        db.update_job(
            int(job["id"]),
            status="failed",
            error=f"队列提交失败：{type(exc).__name__}: {exc}"[:500],
            completed_at=service._now_iso(),
        )
        logger.exception("[Service] 重试任务 #%s 提交线程池失败", job["id"])
        return {"ok": False, "error": "重试任务创建成功，但提交执行失败", "status": 500, "job": db.get_job(int(job["id"]))}

    return _created_retry_result(job_id, action, job)
