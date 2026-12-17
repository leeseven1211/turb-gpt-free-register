"""在执行许可内调用业务处理器并交接结算。"""
from __future__ import annotations

import logging
from contextlib import nullcontext
from typing import Any

from core.operations.operation_config_snapshot import _thaw
from core.operations.operation_context_settlement import OperationResourceCleanupPending
from core.operations.operation_lease import OperationLeaseLost, OperationLeaseUnavailable
from core.operations.operation_registry import _DISPATCH_HANDLER_LOCK
from core.operations.operation_result import OperationResult, _coerce_operation_result
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled, current_token
from core.operations.settlement_contracts import SETTLEMENT_CONTROL_ERRORS


logger = logging.getLogger("core.operations.task_gateway")


def _confirmed_managed_success(context, execution):
    """只读确认原正常回执；清理演员仍由回调退出后的原结算责任持有。"""
    from . import permit_handoff, settlement
    from .execution_context import ExecutionContext
    from .native_terminal_submit import NativeTerminalSubmit
    if type(execution) is not ExecutionContext or context._execution is not execution or not context.finished:
        return False
    with settlement._LOCK:
        item = settlement._find(execution)
        return bool(item is not None and item.execution is execution and not (item.released or execution.released
            or item.inflight or item.error_code or item._blocked_error or item._reconcile_required
            or item._disposition is not None or item._resource_mutations or item._scope_error)
            and context._settlement_intent is item.intent and permit_handoff._normal_receipt(item, execution)
            and permit_handoff._same_receipt(context._settlement_receipt, item._receipt)
            and NativeTerminalSubmit.for_execution(execution, domain=execution.settlement_domain).eligible(item.intent))


def _execute_operation_handler(task_type: str, run_id: int) -> dict[str, Any]:
    """Claim and run one context handler inside the shared executor budget."""
    from core.operations import task_gateway

    with _DISPATCH_HANDLER_LOCK:
        handler = task_gateway._OPERATION_HANDLERS.get(str(task_type))
    if handler is None:
        return {"status": "not_registered", "run_id": int(run_id)}
    from core.operations import concurrency

    execution = concurrency.current_execution()
    if execution is None:
        run = task_gateway._operation().get_run(int(run_id))
        if not run:
            return {"status": "not_claimed", "run_id": int(run_id)}
        admitted = task_gateway.admit_operation_run(run)
        if not admitted.admitted:
            return {"status": "queued", "run_id": int(run_id), "blocked_by": list(admitted.blocked_by)}
        return task_gateway.execute_admitted(admitted.context, lambda: _execute_operation_handler(task_type, run_id))
    if int(execution.claimed_run.get("id") or 0) != int(run_id) or not concurrency.validate_execution(execution):
        return {"status": "fenced", "run_id": int(run_id), "reason": "permit_owner_lost"}
    execution_id = execution.execution_id
    claimed = execution.claimed_run
    context = task_gateway.OperationHandlerContext(claimed, execution_id=execution_id)
    if claimed.get("_deactivated_before_execution"):
        result = OperationResult("deactivated", {"status": "deactivated", "reason": "account_deactivated_before_execution"},
                                 "账号已确认停用，队列任务未执行")
        context.finish(result)
        return task_gateway._operation_handler_result_payload(context, result)
    from core.operations.executor import operation_log_context
    from core.storage.email.address_allocations import OtpLeaseBusy

    nested = current_token() is not None
    with operation_log_context(context):
        try:
            from core.auth.email_guard import email_auth_session

            auth_scope = (
                email_auth_session(context.email)
                if context.resource_family in {"openai_interactive", "registration_completion"} and context.email
                else nullcontext(None)
            )
            with task_gateway._domain_scope(context._domain), task_gateway.operation_context(
                context.cancellation, reporter=context.report, observer=context.record_observation,
            ), auth_scope as auth_session:
                context.checkpoint()
                returned = handler(context)
                if auth_session is not None and not context.deferred:
                    auth_session.set_result(context.last_result if context.finished else returned)
            if context.deferred:
                return dict(context._deferred_result)
            if not context.finished:
                if returned is None:
                    raise RuntimeError("durable operation handler 未报告 terminal result")
                context.finish(returned)
            if context.last_result is not None:
                result = context.last_result
            elif returned is not None:
                result = _coerce_operation_result(returned, status="failed", message="")
            else:
                result = OperationResult.failed("durable operation handler 未报告 terminal result")
            return task_gateway._operation_handler_result_payload(
                context, result,
                database_status="attention_required" if result.status == "request_unknown" else result.status,
            )
        except OperationResourceCleanupPending as exc:
            return context.finish_cleanup_failure(exc)
        except SETTLEMENT_CONTROL_ERRORS:
            raise
        except (OperationLeaseUnavailable, OtpLeaseBusy) as exc:
            context.raise_if_settlement_pending()
            if context.deferred:
                return _thaw(context._deferred_result)
            if context.finished and context.last_result is not None:
                return task_gateway._operation_handler_result_payload(context, context.last_result)
            if context.is_cancel_requested(force=True):
                result = OperationResult.cancelled("任务在取得账号 lease 前收到取消请求")
                if not context.finished:
                    context.finish(result)
                return task_gateway._operation_handler_result_payload(context, result)
            return context.defer(delay_seconds=1.0, reason=str(exc), stage="lease_wait")
        except OperationAccountDeactivated as exc:
            context.raise_if_settlement_pending()
            if context.deferred:
                return _thaw(context._deferred_result)
            if context.finished and context.last_result is not None:
                return task_gateway._operation_handler_result_payload(context, context.last_result)
            result = OperationResult(
                "deactivated",
                {
                    "status": "deactivated",
                    "requested_status": "deactivated",
                    "reason": "account_deactivated",
                    "execution_id": execution_id,
                },
                str(exc) or "账号已废号，任务未执行",
                str(exc) or "账号已废号，任务未执行",
            )
            if not context.finished:
                context.finish(result)
            return task_gateway._operation_handler_result_payload(context, result)
        except OperationLeaseLost as exc:
            context.raise_if_settlement_pending()
            if context.deferred:
                return _thaw(context._deferred_result)
            if context.finished and context.last_result is not None:
                return task_gateway._operation_handler_result_payload(context, context.last_result)
            # A lost lease can mean that a remote write was accepted. Never
            # requeue this run; preserve the attempt for reconciliation instead.
            result = OperationResult.request_unknown(
                "账号 lease 心跳失败，远端结果待核验",
                {"lease_lost": True, "error": str(exc), "execution_id": execution_id},
            )
            try:
                if not context.finished:
                    context.finish(result)
            except SETTLEMENT_CONTROL_ERRORS:
                raise
            except PermissionError:
                logger.error("写入 lease 丢失的 request_unknown 结果被 fence 拒绝：run_id=%s", run_id)
                return {
                    "status": "fenced",
                    "run_id": context.run_id,
                    "task_id": context.task_id,
                    "reason": str(exc),
                }
            return task_gateway._operation_handler_result_payload(context, result)
        except OperationCancelled as exc:
            context.raise_if_settlement_pending()
            if context.deferred:
                return _thaw(context._deferred_result)
            if context.finished and context.last_result is not None:
                return task_gateway._operation_handler_result_payload(context, context.last_result)
            result = OperationResult.cancelled(str(exc) or "任务已在安全检查点取消")
            if not context.finished:
                context.finish(result)
            return task_gateway._operation_handler_result_payload(context, result)
        except PermissionError as exc:
            context.raise_if_settlement_pending()
            if context.deferred:
                return _thaw(context._deferred_result)
            if context.finished and context.last_result is not None:
                return task_gateway._operation_handler_result_payload(context, context.last_result)
            # A terminal write can race with lease expiry/recovery.  Keep this
            # worker from reporting a misleading failure or touching a newer
            # execution; the fenced row remains available for reconciliation.
            logger.warning(
                "durable operation result 被 execution/lease fence 拒绝：task_type=%s run_id=%s",
                task_type, run_id,
            )
            return {
                "status": "fenced",
                "run_id": context.run_id,
                "task_id": context.task_id,
                "reason": str(exc),
            }
        except Exception as exc:
            context.raise_if_settlement_pending()
            if context.deferred:
                return _thaw(context._deferred_result)
            if context.finished and context.last_result is not None:
                return task_gateway._operation_handler_result_payload(context, context.last_result)
            logger.exception("durable operation handler 执行失败：task_type=%s run_id=%s", task_type, run_id)
            if context.deferred:
                return dict(context._deferred_result)
            result = OperationResult.failed(f"{type(exc).__name__}: {exc}", diagnostic=vars(exc).get("operation_diagnostic"))
            if not context.finished:
                context.finish(result)
            return task_gateway._operation_handler_result_payload(context, result)
        finally:
            try:
                if nested or not _confirmed_managed_success(context, execution):
                    concurrency.set_execution_state(execution, "cleaning")
            except Exception:
                logger.exception("执行清理状态暂未同步，许可继续保留：run_id=%s", run_id)
            # Participating final scopes belong to their immutable transition;
            # the coordinator acts only after callback_exited. Step cleanup is
            # retained as an exact handle if its DELETE is still unconfirmed.
            if not task_gateway._participates(execution):
                context.release_lease()
