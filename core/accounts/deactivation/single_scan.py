"""从账号所属的邮箱来源扫描单个封号邮件信号。"""
from __future__ import annotations

from core.accounts.deactivation import settings
from core.accounts.deactivation.reporting import (
    _ReporterAdapter, _checkpoint, _provider_failure_code, logger,
)
from core.email.cloudflare.client import CFTempMailError
from core.email.cloudflare.client import scan_openai_deactivation as scan_cloudflare_deactivation
from core.email.email_butler.client import EmailButlerClientError, scan_openai_deactivation
from core.email.forward_imap import ForwardIMAPError
from core.email.forward_imap import scan_openai_deactivation_bulk as scan_hme_deactivation_bulk
from core.operations import task_gateway as account_task_store
from core.operations.diagnostics.adapters import accounts_health
from core.operations.runtime import OperationCancelled
from core.storage import accounts as db


_PERMANENT_EMAIL_BUTLER_SCAN_ERRORS = (
    ("http 404", "email account not found"),
    ("http 403", "email is not registered for openai"),
)


def _is_permanent_email_butler_scan_error(exc: BaseException) -> bool:
    """Return whether a Butler scan error cannot be fixed by retrying."""
    if not isinstance(exc, EmailButlerClientError):
        return False
    if getattr(exc, 'error_code', '') in {'signal_scan_unsupported', 'api_version_retired'}:
        return True
    message = str(exc).lower()
    return any(
        status_marker in message and error_marker in message
        for status_marker, error_marker in _PERMANENT_EMAIL_BUTLER_SCAN_ERRORS
    )


def _scan(
    account_id: int,
    trigger: str,
    task_id: int | None = None,
    operation_context=None,
    config_snapshot: dict | None = None,
) -> None:
    reporter = _ReporterAdapter(task_id, operation_context)
    source = ""
    active_stage = "preflight"
    failure_code = None
    lookback_days = settings._snapshot_lookback_days(config_snapshot)
    try:
        _checkpoint(operation_context)
        reporter.start(message="校验封号邮件扫描账号与邮箱来源")
        account = db.get_account(account_id)
        if not account:
            reporter.note("账号已删除，取消封号邮件扫描", stage="preflight", detail={"cancelled": True})
            reporter.finish(
                status="cancelled",
                message="账号已删除，取消封号邮件扫描",
                diagnostic=accounts_health.scan_observation(status="cancelled", stage=active_stage, source=source),
            )
            return
        source = str(account.get("email_source") or "").strip().lower()
        if source not in settings._SUPPORTED_SOURCES:
            db.update_account_deactivation_mail(account_id, {
                "status": "unsupported",
                "trigger": trigger,
                "preserve_checked_at": True,
                "error": "该账号邮箱来源暂不支持封号邮件扫描",
            })
            reporter.stage("preflight", "skipped", "该账号邮箱来源暂不支持封号邮件扫描")
            reporter.finish(
                status="unsupported",
                message="该账号邮箱来源暂不支持封号邮件扫描",
                result_summary={"email_source": source},
                diagnostic=accounts_health.scan_observation(
                    status="unsupported", stage=active_stage, source=source, code="mailbox_scan_unsupported",
                ),
                validation_method="mailbox_cache",
            )
            return
        email = str(account.get("email") or "").strip()
        if "@" not in email:
            failure_code = "mailbox_scan_target_invalid"
            raise ValueError("封号邮件扫描缺少有效邮箱")
        db.update_account_deactivation_mail(account_id, {"status": "running", "trigger": trigger})
        _checkpoint(operation_context, "封号邮件扫描预检完成前检查取消状态")
        reporter.stage(
            "preflight", "success", "封号邮件扫描预检通过",
            detail={"email_source": source, "lookback_days": lookback_days},
        )
        active_stage = "mailbox_scan"
        reporter.stage(
            "mailbox_scan", "running",
            message=f"读取 {source} 邮箱缓存，回溯 {lookback_days} 天",
            detail={"email_source": source, "lookback_days": lookback_days},
        )
        _checkpoint(operation_context, "读取邮箱缓存前检查取消状态")
        if source == "email_butler":
            result = scan_openai_deactivation(account.get("email") or "", lookback_days=lookback_days)
        elif source == "icloud_hide":
            email = str(account.get("email") or "").strip().lower()
            result = scan_hme_deactivation_bulk([email], lookback_days=lookback_days).get(email)
            if not isinstance(result, dict):
                failure_code = "mailbox_scan_response_missing"
                raise ForwardIMAPError(f"批量封号邮件扫描未返回账号结果: {account_id}")
        else:
            result = scan_cloudflare_deactivation(account.get("email") or "", lookback_days=lookback_days)
        if not isinstance(result, dict):
            failure_code = "mailbox_scan_response_invalid"
            raise ForwardIMAPError("邮件信号扫描未返回有效结果")
        if result.get("ok", True) is False:
            failure_code = _provider_failure_code(result.get("error_code"))
            raise ForwardIMAPError(str(result.get("error") or result.get("error_code") or "邮件信号扫描未返回有效结果"))
        _checkpoint(operation_context, "邮箱扫描完成后确认取消状态")
        failure_code = "mailbox_scan_local_commit_failed"
        db.update_account_deactivation_mail(account_id, {
            "status": "success",
            "trigger": trigger,
            **result,
        })
        failure_code = None
        reporter.stage(
            "mailbox_scan", "success",
            "发现高置信度封号邮件" if result.get("detected") else "未发现封号邮件",
            detail={"detected": bool(result.get("detected")), "email_source": source},
        )
        reporter.finish(
            status="success",
            message="发现高置信度封号邮件" if result.get("detected") else "未发现封号邮件",
            result_summary={
                "detected": bool(result.get("detected")),
                "checked_at": result.get("checked_at"),
                "received_at": result.get("received_at"),
                "subject": result.get("subject"),
                "sender": result.get("sender"),
                "confidence": result.get("confidence"),
                "email_source": source,
            },
            diagnostic=accounts_health.scan_observation(status="success", stage=active_stage, source=source),
            validation_method="mailbox_cache",
        )
    except account_task_store.OperationLeaseLost:
        # Let the gateway preserve the attempt as request_unknown when a lease
        # heartbeat/fence is lost while the mailbox client may still be active.
        raise
    except OperationCancelled as exc:
        error = str(exc) or "封号邮件扫描任务已取消"
        db.update_account_deactivation_mail(account_id, {
            "status": "cancelled", "trigger": trigger, "error": error,
        })
        reporter.note(error, stage=active_stage, level="WARNING", detail={"cancelled": True})
        reporter.finish(status="cancelled", message="封号邮件扫描任务已取消", error=error,
                        diagnostic=accounts_health.scan_observation(status="cancelled", stage=active_stage, source=source))
    except (EmailButlerClientError, CFTempMailError, ForwardIMAPError) as exc:
        if _is_permanent_email_butler_scan_error(exc) or 'signal_scan_unsupported' in str(exc):
            error = str(exc)
            db.update_account_deactivation_mail(account_id, {
                "status": "unsupported", "trigger": trigger, "error": error, "preserve_checked_at": True,
            })
            logger.info(
                "[DeactivationMail] account=%s Butler mailbox is unavailable; scan unsupported: %s",
                account_id, exc,
            )
            reporter.stage(
                "mailbox_scan", "skipped", "Email Butler 当前不支持该邮件扫描",
                level="WARNING", detail={"error": error, "permanent": True},
            )
            reporter.finish(
                status="unsupported",
                message="Email Butler 当前不支持该邮件扫描",
                error=error,
                result_summary={
                    "email_source": source,
                    "permanent": True,
                },
                diagnostic=accounts_health.scan_observation(
                    status="unsupported", stage=active_stage, source=source, code="mailbox_scan_unsupported", exception=exc,
                ),
                validation_method="mailbox_cache",
            )
            return
        db.update_account_deactivation_mail(account_id, {
            "status": "failed", "trigger": trigger, "error": str(exc),
        })
        logger.warning("[DeactivationMail] account=%s scan failed: %s", account_id, exc)
        reporter.stage(active_stage, "failed", "封号邮件扫描失败", level="ERROR", detail={"error": str(exc)})
        reporter.finish(
            status="failed",
            message="封号邮件扫描失败",
            error=str(exc),
            diagnostic=accounts_health.scan_observation(
                status="failed", stage=active_stage, source=source,
                code=failure_code or _provider_failure_code(getattr(exc, "error_code", None)), exception=exc,
            ),
            validation_method="mailbox_cache",
        )
    except (account_task_store.OperationSettlementPending, account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
        raise
    except Exception as exc:
        db.update_account_deactivation_mail(account_id, {
            "status": "failed",
            "trigger": trigger,
            "error": f"{type(exc).__name__}: {exc}",
        })
        logger.exception("[DeactivationMail] account=%s unexpected failure", account_id)
        reporter.stage(
            active_stage, "failed", "封号邮件扫描预检失败" if active_stage == "preflight" else "封号邮件扫描异常",
            level="ERROR", detail={"error": f"{type(exc).__name__}: {exc}"},
        )
        reporter.finish(
            status="failed",
            message="封号邮件扫描异常",
            error=f"{type(exc).__name__}: {exc}",
            diagnostic=accounts_health.scan_observation(
                status="failed", stage=active_stage, source=source,
                code=failure_code or "task_failure_diagnostics_missing", exception=exc,
            ),
            validation_method="mailbox_cache",
        )
