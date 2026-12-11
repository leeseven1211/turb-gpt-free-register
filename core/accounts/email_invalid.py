"""账号操作结果中的明确邮箱失效事实，独立于认证与重跑决策。"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import nullcontext
import logging

from core import db
from core.auth.browser.auth_context import CancellationRequested
from core.operations import task_gateway
from core.operations.diagnostics.contracts import serialize_observation
from core.operations.diagnostics.legacy import issue_from_code
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled


logger = logging.getLogger(__name__)
_INVALID = "email_resource_invalid"
_CONTROL_ERRORS = (
    OperationCancelled, CancellationRequested, OperationAccountDeactivated,
    task_gateway.OperationLeaseLost, *task_gateway.SETTLEMENT_CONTROL_ERRORS,
)


def _invalid_evidence(result: Mapping, *, depth: int = 0) -> bool:
    """只读取结果契约中的固定字段，不扫描消息、原始响应或任意嵌套内容。"""
    if depth > 4:
        return False
    if any(result.get(key) == _INVALID for key in ("cause_code", "error_code", "error")):
        return True
    auth = result.get("auth_diagnostics")
    if (isinstance(auth, Mapping) and auth.get("mailbox_error_code") == _INVALID
            and (auth.get("cause_operation") or auth.get("operation")) == "email_otp"):
        return True
    diagnostic = result.get("diagnostic")
    primary = diagnostic.get("primary") if isinstance(diagnostic, Mapping) else None
    if isinstance(primary, Mapping) and primary.get("reason_code") == _INVALID:
        return True
    password = result.get("password_setup")
    if isinstance(password, Mapping) and _invalid_evidence(password, depth=depth + 1):
        return True
    for key in ("step_results", "setup_step_results"):
        steps = result.get(key)
        if isinstance(steps, Mapping) and any(
            isinstance(value, Mapping) and _invalid_evidence(value, depth=depth + 1)
            for value in steps.values()
        ):
            return True
    return False


def mark_invalid_email_result(account_id: int, email: str, result: dict, *,
                              operation_context=None, checkpoint=None) -> None:
    """写独立邮箱事实；控制异常继续交给原执行收口，普通写入失败保留业务原因。"""
    if not isinstance(result, dict) or not _invalid_evidence(result):
        return
    previous = result.get("email_invalid_marking")
    if isinstance(previous, Mapping) and previous.get("status") == "marked":
        return
    try:
        scope = operation_context.storage_scope() if operation_context is not None else nullcontext()
        with scope:
            check = checkpoint or (operation_context.checkpoint if operation_context is not None else None)
            if callable(check):
                check()
            fence = operation_context.execution_fence if operation_context is not None else None
            receipt = db.set_accounts_email_invalid(
                [int(account_id)], invalid=True, reason="邮箱不存在或已撤销",
                expected_emails={int(account_id): email}, source="account_operation_email_resource_invalid",
                **({"execution_fence": fence} if fence is not None else {}),
            )
        result["email_invalid_marking"] = {
            "status": "marked" if receipt.get("updated_count") else "skipped",
            "cause_code": _INVALID if receipt.get("updated_count") else "account_reference_mismatch",
        }
    except _CONTROL_ERRORS:
        raise
    except Exception as exc:
        result["email_invalid_marking"] = {
            "status": "failed", "cause_code": "internal.storage", "exception_type": type(exc).__name__,
        }
        logger.warning("邮箱失效标记写入失败：account_id=%s exception_type=%s", account_id, type(exc).__name__)


def marking_diagnostic(observation: Mapping | None, result: Mapping) -> dict | None:
    """标记失败是附加存储问题，不替换原认证原因或远端未知回执。"""
    marker = result.get("email_invalid_marking")
    diagnostic = serialize_observation(observation)
    if not isinstance(marker, Mapping) or marker.get("status") != "failed":
        return diagnostic
    diagnostic = diagnostic or {}
    issue = issue_from_code(
        "internal.storage", source="structured", authored={"component": "postgres"},
        location={"stage": "email_invalid_mark", "operation": "local_writeback",
                  "evidence_ref": {"kind": "run_result"}},
        fields={"exception_type": marker.get("exception_type")},
    )
    issues = list(diagnostic.get("issues") or ())
    if issue not in issues:
        issues.append(issue)
    diagnostic["issues"] = issues
    return diagnostic
