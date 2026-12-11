"""邮箱换绑 worker 的租约、异常处理和清理顺序。"""
from __future__ import annotations

import logging
from contextlib import ExitStack
from dataclasses import dataclass
from typing import Any, Mapping

from core.accounts.email_change.actor import _EmailChangeCleanup
from core.accounts.email_change.execution import execute_change
from core.accounts.email_change.followup import finish_success
from core.accounts.email_change import mailbox
from core.accounts.email_change.reauth import _safe_remote_error_detail
from core.accounts.email_change.remote_errors import (
    LocalRequestPrepareError,
    RemoteRequestRejected,
    RemoteRequestUnknown,
    _safe_local_failure_message,
)
from core.accounts.email_change.settings import (
    EMAIL_CHANGE_CONFIG_ALLOWLIST,
    EMAIL_CHANGE_RESOURCE_FAMILY,
    EMAIL_CHANGE_SOURCE_SYSTEM,
    EMAIL_CHANGE_TASK_TYPE,
)
from core.email import provider as email_provider
from core.email.remail.client import RemailOrderUncertain
from core.operations import task_gateway
from core.operations.diagnostics.adapters.account_setup import email_change_diagnostic
from core.operations.runtime import OperationCancelled
from core.storage import accounts as db

logger = logging.getLogger('core.email_change_service')


@dataclass
class _EmailChangeRun:
    new_email: str = ""
    route: Any = None
    session: Any = None
    account_claimed: bool = False
    remote_accepted: bool = False
    writeback_confirmed: bool = False
    closeout_boundary: str | None = None
    verify_request_id: str | None = None
    email_closeout: dict[str, str] | None = None
    target_auth: Any = None
    active_stage: str = "email"


def _handle_email_change(context):
    from core.storage.email.address_allocations import OtpLeaseBusy

    if context.account_id is None:
        return task_gateway.OperationResult.failed("邮箱换绑缺少账号")
    data = context.run.get("data") if isinstance(context.run.get("data"), dict) else {}
    snapshot = context.config_snapshot if isinstance(context.config_snapshot, Mapping) else {}
    if snapshot.get("email_change_enabled") is False:
        return task_gateway.OperationResult.failed("协议邮箱换绑已被配置关闭")
    account_id = int(context.account_id)
    account = db.get_account(account_id)
    if not account:
        return task_gateway.OperationResult.failed("账号不存在")
    current_email = str(account.get("email") or context.email or "").strip()
    token = str(account.get("access_token") or "").strip()
    if not current_email or not token:
        return task_gateway.OperationResult.failed("账号缺少当前邮箱或 access_token")
    try:
        source = email_provider.validate_email_source(data.get("email_source") or "")
    except ValueError as exc:
        return task_gateway.OperationResult.failed(str(exc))
    try:
        from core.browser import traffic as browser_traffic

        browser_traffic.record_unavailable(
            summary_key=f"email-change-protocol:{int(context.run_id)}",
            source="email_change",
            method="protocol",
            reason="protocol_no_browser_observation",
            account_id=account_id,
            purpose="email_change",
            operation_task_id=int(context.task_id),
            operation_run_id=int(context.run_id),
        )
    except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception:
        logger.exception("邮箱换绑协议流量标记写入失败；业务流程继续: account_id=%s", account_id)
    state = _EmailChangeRun()
    target_auth_stack = ExitStack()
    actor_cleanup = _EmailChangeCleanup(domain=getattr(context, "settlement_domain", None))
    actor_cleanup.auth_stack = target_auth_stack
    context.register_cleanup(actor_cleanup, key=f"email-change-actor:{context.run_id}", blocking=True)
    context.report(stage="email", state="running", message="准备新邮箱")
    try:
        with context.lease(resource_family=EMAIL_CHANGE_RESOURCE_FAMILY, scope_kind="final"):
            result = execute_change(
                context, state, actor_cleanup=actor_cleanup, target_auth_stack=target_auth_stack,
                account_id=account_id, account=account, current_email=current_email,
                token=token, source=source, snapshot=snapshot, data=data,
            )
            if result is not None:
                return result
    except task_gateway.OperationLeaseLost as exc:
        if state.account_claimed:
            if state.remote_accepted:
                try:
                    db.finish_account_email_change(
                        account_id,
                        ok=False,
                        new_email=state.new_email or None,
                        source=source,
                        error=str(exc) or "账号 lease 丢失，远端换绑结果待核验",
                        outcome="request_unknown",
                    )
                except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                    raise
                except Exception:
                    logger.exception("lease 丢失后的邮箱换绑待核验状态写回失败: account_id=%s", account_id)
            else:
                if state.new_email:
                    mailbox._release_unconsumed(state.new_email, account_id, str(exc))
                try:
                    db.finish_account_email_change(
                        account_id,
                        ok=False,
                        new_email=state.new_email or None,
                        source=source,
                        error=str(exc) or "账号 lease 丢失，邮箱换绑未完成",
                    )
                except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                    raise
                except Exception:
                    logger.exception("lease 丢失后的邮箱换绑失败状态写回失败: account_id=%s", account_id)
        raise
    except OtpLeaseBusy:
        # 目标地址尚未发起远端操作；保留原地址归属，由统一调度按现有租约路径延后。
        if state.account_claimed:
            db.finish_account_email_change(
                account_id, ok=False, new_email=state.new_email or None, source=source,
                error="目标邮箱已有活跃认证执行，等待原执行收口",
            )
        raise
    except OperationCancelled as exc:
        context.report(stage=state.active_stage, message="邮箱换绑执行已取消", level="warning", detail={"cancelled": True})
        if state.remote_accepted:
            db.finish_account_email_change(
                account_id,
                ok=False,
                new_email=state.new_email or None,
                source=source,
                error=str(exc) or "任务已取消，但远端换绑结果待核验",
                outcome="request_unknown",
            )
            return task_gateway.OperationResult.request_unknown("换绑请求已跨越远端边界，取消结果待核验")
        if state.new_email:
            mailbox._release_unconsumed(state.new_email, account_id, str(exc))
        db.finish_account_email_change(
            account_id,
            ok=False,
            new_email=state.new_email or None,
            source=source,
            error=str(exc) or "邮箱换绑任务已取消",
        )
        return task_gateway.OperationResult.cancelled(str(exc) or "邮箱换绑任务已取消")
    except RemailOrderUncertain as exc:
        # 领取新邮箱可能已产生付费订单，尚未开始 OpenAI 换绑也必须阻止重复领取。
        message = "Remail 邮箱订单结果待核验，请先核对原订单，禁止直接重试下单"
        safe_details = exc.safe_details()
        context.report(stage="email", state="failed", level="warning", message=message, detail={"safe_details": safe_details})
        db.finish_account_email_change(
            account_id,
            ok=False,
            new_email=state.new_email or None,
            source=source,
            error=message,
            outcome="request_unknown",
        )
        return task_gateway.OperationResult.request_unknown(
            message, {"cause_code": "remail_order_request_unknown", "safe_details": safe_details},
        )
    except RemoteRequestUnknown as exc:
        db.finish_account_email_change(
            account_id,
            ok=False,
            new_email=state.new_email or None,
            source=source,
            error=str(exc),
            outcome="request_unknown",
        )
        return task_gateway.OperationResult.request_unknown(
            str(exc), diagnostic=email_change_diagnostic("begin_unknown", exc=exc),
        )
    except RemoteRequestRejected as exc:
        context.report(stage=state.active_stage, state="failed", message="邮箱换绑请求被明确拒绝", detail=_safe_remote_error_detail(exc))
        if state.new_email:
            mailbox._release_unconsumed(state.new_email, account_id, str(exc))
        db.finish_account_email_change(
            account_id,
            ok=False,
            new_email=state.new_email or None,
            source=source,
            error=str(exc),
        )
        return task_gateway.OperationResult.failed(
            str(exc), diagnostic=email_change_diagnostic("begin_reject", exc=exc),
        )
    except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception as exc:
        local_error = _safe_local_failure_message(
            "邮箱准备失败" if not state.new_email else "邮箱换绑失败",
            exc,
        )
        if state.remote_accepted or state.writeback_confirmed or getattr(exc, "request_unknown", False):
            db.finish_account_email_change(
                account_id,
                ok=False,
                new_email=state.new_email or None,
                source=source,
                error=local_error,
                outcome="request_unknown",
            )
            summary = (
                {"cause_code": "email_change_verify_prepare_failed", "remote_begin_accepted": True}
                if isinstance(exc, LocalRequestPrepareError) and exc.phase == "verify"
                else None
            )
            diagnostic = None
            if summary is not None:
                diagnostic = email_change_diagnostic("verify_prepare", exc=exc)
            elif state.closeout_boundary and not state.writeback_confirmed:
                diagnostic = email_change_diagnostic(state.closeout_boundary, request_id=state.verify_request_id, exc=exc)
            return task_gateway.OperationResult.request_unknown("邮箱换绑结果待核验", summary, diagnostic=diagnostic)
        context.report(stage=state.active_stage, state="failed", message=local_error)
        if state.new_email:
            mailbox._release_unconsumed(state.new_email, account_id, local_error)
        db.finish_account_email_change(
            account_id,
            ok=False,
            new_email=state.new_email or None,
            source=source,
            error=local_error,
        )
        return task_gateway.OperationResult.failed(local_error)
    finally:
        actor_cleanup.session = state.session
        # Physical actor quiescence precedes transition; the registered route
        # remains a separate post-transition resource obligation.
        actor_cleanup.route = None
        actor_cleanup.target_auth = state.target_auth
        actor_cleanup.writeback_confirmed = state.writeback_confirmed
        actor_quiescent = actor_cleanup.release()
        if state.route is not None:
            try:
                state.route.release(reason="email-change-completed")
            except task_gateway.OperationSettlementPending:
                # The exact registered route holder retains this responsibility;
                # a confirmed email change remains the original business result.
                logger.warning("邮箱换绑线路释放待确认: account_id=%s", account_id)

    return finish_success(context, state, account_id, actor_quiescent)


def register_actions() -> None:
    task_gateway.register_operation_actions(
        EMAIL_CHANGE_TASK_TYPE,
        retry_handler=task_gateway.default_operation_retry,
        cancel_handler=task_gateway.default_operation_cancel,
        terminate_handler=task_gateway.default_operation_terminate,
        source_systems=(EMAIL_CHANGE_SOURCE_SYSTEM,),
    )


def register_operation_handlers() -> bool:
    register = getattr(task_gateway, "register_operation_handler", None)
    if not callable(register):
        return False
    register(
        EMAIL_CHANGE_TASK_TYPE,
        _handle_email_change,
        source_systems=(EMAIL_CHANGE_SOURCE_SYSTEM,),
        config_allowlist=EMAIL_CHANGE_CONFIG_ALLOWLIST,
    )
    register_actions()
    return True
