"""单条 Codex Token 刷新的预检及持久受理。"""
from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import (
    NEEDS_RECONCILIATION,
    REAUTH_REQUIRED,
    RESOURCE_FAMILY,
    TASK_TYPE,
    _safe_error,
    _safe_text,
)
from core.codex.token_refresh_fence import _has_reconciliation_marker, _row_account
from core.operations import task_gateway
from core.storage import codex as db
from core.storage.operations import runtime as operation_runtime_store
from core.storage.operations.errors import duplicate_active_account_error

logger = logging.getLogger("core.codex_token_refresh_service")

# Only values that are safe and meaningful to capture in a durable task belong
# here.  The gateway rejects allowlist names containing secret-like words;
# the endpoint/client identity remain deployment configuration and are never
# copied into the task payload.  ``request_timeout`` is the stable public
# alias used by the preferred gateway contract.
_CONFIG_ALLOWLIST = {"request_timeout": "CODEX_REQUEST_TIMEOUT"}

def _snapshot_for_submission() -> Any:
    """Capture C's immutable published snapshot at durable submission time."""
    from config import non_sensitive_snapshot

    return non_sensitive_snapshot()


def _idempotency_key(
    filename: str,
    row: Mapping[str, Any],
    *,
    trigger: str,
    explicit: str | None,
    reconcile: bool,
    manual_retry_unknown: bool = False,
) -> str:
    if explicit:
        return _safe_text(explicit, 240)
    if manual_retry_unknown:
        # 任务中心的显式重试必须创建新的 durable Run，不能复用调度器
        # 按凭证代际生成的幂等键，也不能把未知结果静默合并回旧尝试。
        return _safe_text(
            f"{TASK_TYPE}:{filename}:task-center-retry:{uuid.uuid4().hex}",
            240,
        )
    generation = (
        row.get("oauth_refresh_attempted_at")
        or row.get("last_refresh")
        or row.get("mtime")
        or row.get("updated_at")
        or "initial"
    )
    # ``reconcile`` is not an authorization to issue another remote grant.
    # Keep the same key space for compatibility callers; an unresolved
    # credential is rejected before submission instead of being made unique.
    return _safe_text(f"{TASK_TYPE}:{filename}:{trigger}:normal:{generation}", 240)


def _gateway_supports_operation_context() -> bool:
    context_cls = getattr(task_gateway, "OperationHandlerContext", None)
    return all(
        callable(getattr(task_gateway, name, None))
        for name in ("register_operation_handler", "submit_durable_operation")
    ) and all(
        callable(getattr(context_cls, name, None))
        for name in ("remote_request_started", "remote_request_receipt")
    )

def _durable_submit(
    *,
    snapshot_for_submission: Callable[[], Any],
    account_id: int,
    email: str,
    trigger: str,
    batch_id: int | None,
    data: Mapping[str, Any],
    idempotency_key: str,
) -> dict[str, Any]:
    if not _gateway_supports_operation_context():
        raise RuntimeError("Codex token refresh 需要已部署的 durable operation submit gateway")
    return task_gateway.submit_durable_operation(
        task_type=TASK_TYPE,
        account_id=account_id,
        email=email,
        trigger=trigger,
        source_system="native_operations",
        source_id=idempotency_key,
        idempotency_key=idempotency_key,
        batch_id=batch_id,
        resource_family=RESOURCE_FAMILY,
        data=dict(data),
        config_snapshot=snapshot_for_submission(),
        config_allowlist=_CONFIG_ALLOWLIST,
        dispatch=True,
    )

def enqueue_refresh(
    filename: str,
    *,
    decorate_row: Callable[..., dict[str, Any]],
    reconciliation_account_ids: Callable[..., set[int] | None],
    register_worker: Callable[[], bool],
    durable_submit: Callable[..., dict[str, Any]],
    update_account_state: Callable[..., None],
    trigger: str = "manual",
    batch_id: str | int | None = None,
    idempotency_key: str | None = None,
    reconcile: bool = False,
    allow_unknown_manual_retry: bool = False,
) -> dict[str, Any]:
    filename = str(filename or "").strip()
    try:
        row = db.get_codex_account(filename)
    except ValueError:
        row = None
    if row is None:
        return {"accepted": False, "error": "Codex 凭证不存在", "filename": filename}
    decorated = decorate_row(row)
    if str(decorated.get("oauth_account_status") or "").strip().lower() == "deactivated":
        return {
            "accepted": False,
            "error_code": "account_deactivated",
            "next_action": "reauthorize",
            "error": "账号已停用，禁止刷新 Codex OAuth；需先恢复账号后重新授权",
            "filename": filename,
        }
    if not decorated.get("oauth_refreshable"):
        return {
            "accepted": False,
            "error_code": REAUTH_REQUIRED,
            "error": "凭证缺少 refresh_token，只能重跑 OAuth 授权",
            "filename": filename,
        }
    refresh_error = decorated.get("oauth_refresh_error") or row.get("oauth_refresh_error")
    if decorated.get("oauth_reauth_required"):
        return {
            "accepted": False,
            "error_code": REAUTH_REQUIRED,
            "next_action": "reauthorize",
            "error": "当前凭证需要重新 OAuth 授权",
            "filename": filename,
        }
    if _has_reconciliation_marker(refresh_error) and not allow_unknown_manual_retry:
        return {
            "accepted": False,
            "error_code": NEEDS_RECONCILIATION,
            "next_action": "manual_reconcile",
            "reconcile_required": True,
            "error": "上一次 refresh grant 结果未知；当前没有可证明的只读核验结果，禁止再次发送",
            "filename": filename,
        }

    email = str(row.get("email") or decorated.get("email") or "").strip()
    account, account_id = _row_account(row, email)
    if not account_id:
        return {
            "accepted": False,
            "error_code": "account_reference_missing",
            "error": "Codex 凭证没有对应的 registered account，不能申请 durable lease",
            "filename": filename,
            "email": email,
        }
    if db.account_is_deactivated(account):
        reason = str((account or {}).get("account_status_reason") or "account_deactivated").strip()[:500]
        try:
            db.mark_codex_account_deactivated(email, reason)
        except Exception:
            logger.exception("同步停用账号到 Codex OAuth 凭证失败：email=%s", email)
        return {
            "accepted": False,
            "error_code": "account_deactivated",
            "next_action": "reauthorize",
            "error": "账号已停用，禁止刷新 Codex OAuth；需先恢复账号后重新授权",
            "filename": filename,
            "email": email,
        }
    # The credential marker is only a local projection. A terminal/unknown
    # durable run may exist even when marker writeback was lost, so every
    # public submission performs the same fenced read as the periodic
    # producer before it can create a new remote-write attempt.
    fence_row = dict(row)
    fence_row["registered_account_id"] = account_id
    reconciliation_accounts = reconciliation_account_ids([fence_row])
    if (
        not allow_unknown_manual_retry
        and (reconciliation_accounts is None or account_id in reconciliation_accounts)
    ):
        return {
            "accepted": False,
            "error_code": NEEDS_RECONCILIATION,
            "next_action": "manual_reconcile",
            "reconcile_required": True,
            "error": (
                "存在待核验的 durable refresh remote-write attempt"
                if reconciliation_accounts is not None
                else "无法读取 durable refresh reconciliation fence，已安全阻止提交"
            ),
            "filename": filename,
            "email": email,
        }
    if reconcile:
        return {
            "accepted": False,
            "error_code": NEEDS_RECONCILIATION,
            "next_action": "manual_reconcile",
            "reconcile_required": True,
            "error": "reconcile 仅用于人工核验，不能创建新的 refresh grant",
            "filename": filename,
            "email": email,
        }
    active = operation_runtime_store.active_run_for_account(
        account_id,
        resource_family=RESOURCE_FAMILY,
    )
    if active:
        return {
            "accepted": False,
            "busy": True,
            "error": "该凭证已有排队或运行中的 durable refresh 任务",
            "task_id": int(active.get("task_id") or 0) or None,
            "run_id": int(active.get("id") or 0) or None,
            "status": str(active.get("status") or ""),
            "filename": filename,
            "email": email,
        }

    try:
        register_worker()
        native_batch_id = (
            int(batch_id) if isinstance(batch_id, int) and not isinstance(batch_id, bool) and int(batch_id) > 0
            else None
        )
        data: dict[str, Any] = {
            "credential_filename": filename,
            "resource_family": RESOURCE_FAMILY,
        }
        if trigger == "sub2api_monitor":
            data["sub2api_sync_deferred"] = True
        if allow_unknown_manual_retry:
            data["manual_retry_unknown"] = True
        if batch_id is not None and native_batch_id is None:
            data["legacy_batch_id"] = _safe_text(batch_id, 120)
        key = _idempotency_key(
            filename,
            row,
            trigger=str(trigger or "manual"),
            explicit=idempotency_key,
            reconcile=bool(reconcile),
            manual_retry_unknown=bool(allow_unknown_manual_retry),
        )
        result = durable_submit(
            account_id=account_id,
            email=email,
            trigger=str(trigger or "manual"),
            batch_id=native_batch_id,
            data=data,
            idempotency_key=key,
        )
    except Exception as exc:
        if duplicate_active_account_error(exc):
            active = operation_runtime_store.active_run_for_account(
                account_id,
                resource_family=RESOURCE_FAMILY,
            )
            return {
                "accepted": False,
                "busy": True,
                "error": "该凭证已有排队或运行中的 durable refresh 任务",
                "task_id": int(active.get("task_id") or 0) or None if active else None,
                "run_id": int(active.get("id") or 0) or None if active else None,
                "filename": filename,
                "email": email,
            }
        return {
            "accepted": False,
            "error_code": "durable_submit_failed",
            "error": f"刷新任务创建失败: {_safe_error(exc)}",
            "filename": filename,
            "email": email,
        }
    if result.get("accepted") and not result.get("reused"):
        update_account_state(email, execution_status="queued", active_run_id=result.get("run_id") or 0)
    result.update({"filename": filename, "email": email})
    return result
