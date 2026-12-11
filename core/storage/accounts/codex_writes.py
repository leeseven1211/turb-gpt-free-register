"""账号 Codex 结果和当前执行状态的写入。"""
from __future__ import annotations

from typing import Any

from core.storage import records as record_store
from core.storage._common import (
    _now,
    _patch_account,
)


def update_account_codex_status(email: str, codex_status: str, codex_error: str | None = None) -> bool:
    """
    单独更新某账号的 codex_status / codex_error（手动补跑 Codex 时用）。
    返回是否找到该账号。
    """
    from core.storage.accounts.lifecycle import mark_codex_account_deactivated

    row = record_store.get_row_by(record_store.ACCOUNTS, "email", email, lower=True)
    if row is None:
        return False
    updated = _patch_account(int(row["id"]), {
        "codex_status": codex_status,
        "codex_error": codex_error,
        "updated_at": _now(),
    })
    if updated and str(codex_status or "").strip().lower() == "deactivated":
        mark_codex_account_deactivated(email, codex_error or "account_deactivated")
    return updated


def update_account_codex_operation_state(
    email: str,
    *,
    credential_state: str | None = None,
    execution_status: str | None = None,
    last_run_status: str | None = None,
    error: str | None = None,
    active_run_id: int | None = None,
) -> bool:
    """更新 Codex 三轴状态，同时维护旧 codex_status 的只读兼容语义。

    一次重新授权失败不能抹掉此前有效的凭证资产；因此仅凭证确认成功、明确过期或
    账号停用时才改变资产态。active_run_id=0 表示清空当前执行引用。
    """
    from core.storage.accounts.lifecycle import account_is_deactivated, mark_codex_account_deactivated

    row = record_store.get_row_by(record_store.ACCOUNTS, "email", email, lower=True)
    if row is None:
        return False
    changes: dict[str, Any] = {"updated_at": _now()}
    if credential_state is not None:
        # 账号停用是更高优先级的事实投影；任何旧 worker 的成功/有效回写
        # 都不能把它恢复成可用状态。恢复只能由重新授权/显式解封流程完成。
        if account_is_deactivated(row) and str(credential_state).strip().lower() != "deactivated":
            return False
        changes["codex_credential_state"] = str(credential_state)
    if execution_status is not None:
        changes["codex_execution_status"] = str(execution_status)
    if last_run_status is not None:
        changes["codex_last_run_status"] = str(last_run_status)
    if active_run_id is not None:
        changes["codex_active_run_id"] = None if int(active_run_id or 0) <= 0 else int(active_run_id)
    if error is not None or last_run_status == "success":
        changes["codex_error"] = error

    asset = str(credential_state if credential_state is not None else row.get("codex_credential_state") or "").lower()
    legacy = str(row.get("codex_status") or "").lower()
    result = str(last_run_status or "").lower()
    if asset == "valid":
        changes["codex_status"] = "success"
    elif asset == "pending_confirmation":
        changes["codex_status"] = "pending_confirmation"
    elif asset == "deactivated" or result == "deactivated":
        changes["codex_status"] = "deactivated"
    elif legacy != "success":
        if result in {"failed", "cancelled", "interrupted", "attention_required"}:
            changes["codex_status"] = "stopped" if result == "cancelled" else result
        elif execution_status in {"queued", "running", "cancelling"}:
            changes["codex_status"] = "retrying"
    updated = _patch_account(int(row["id"]), changes)
    if updated and (asset == "deactivated" or result == "deactivated"):
        mark_codex_account_deactivated(email, error or "account_deactivated")
    return updated
