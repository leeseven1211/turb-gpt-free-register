"""原子受理持久任务与运行记录，提交后唤醒调度。"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from contextlib import nullcontext
from typing import Any

from core.operations import account_receipts
from core.operations.operation_registry import _OPERATION_HANDLER_ALLOWLISTS
from core.operations.runtime import OperationAccountDeactivated


def submit_durable_operation(
    *,
    task_type: str,
    account_id: int | None,
    email: str,
    trigger: str = "manual",
    source_system: str = "native_operations",
    source_id: str | None = None,
    idempotency_key: str | None = None,
    account_request_key: str | None = None,
    account_request_target: str | None = None,
    claim_before_create: Callable[[Any], bool] | None = None,
    parent_task_id: int | None = None,
    team_id: int | None = None,
    batch_id: int | None = None,
    batch_ordinal: int | None = None,
    resource_family: str = "openai_interactive",
    data: Mapping[str, Any] | None = None,
    config_snapshot: Any | None = None,
    config_snapshot_provider: Callable[[], Any] | None = None,
    config_allowlist: Iterable[str] | Mapping[str, str] | None = None,
    dispatch: bool = True,
    conn=None,
) -> dict[str, Any]:
    """Persist one task/run and optionally wake the shared durable scanner.

    ``source_system`` + ``source_id`` (or ``idempotency_key``) is the
    migration mapping. Config is captured once at submission and only the
    explicit allowlist is stored; no service-specific config is read here.
    """
    from core.operations import task_gateway

    name = str(task_type or "").strip()
    if not name:
        return {"accepted": False, "error": "task_type 为空"}
    if account_request_key:
        target = account_request_target or str(account_id)
        source_id = f"{account_receipts.source_prefix(account_request_key)}:{name}:{trigger}:{target}"
    if config_snapshot is None and config_snapshot_provider is not None:
        config_snapshot = config_snapshot_provider()
    if config_snapshot is not None:
        if config_allowlist is None:
            config_allowlist = _OPERATION_HANDLER_ALLOWLISTS.get(name)
        if config_allowlist is None:
            raise ValueError(f"{name} 未提供 config_allowlist，拒绝保存全量配置")
        captured_config = task_gateway.normalize_config_snapshot(
            config_snapshot, allowlist=config_allowlist,
        )
    else:
        captured_config = None
    payload = dict(data or {})
    # Do not silently accept a caller's unfiltered config nested in ``data``.
    payload.pop("config_snapshot", None)
    if captured_config is not None:
        payload["config_snapshot"] = captured_config
    try:
        # 外层逐项事务持有账号锁；保存点保证约束冲突不会污染账号状态回写。
        with (conn.transaction() if conn is not None else nullcontext()):
            created = task_gateway._operation().create_runtime_task(
                task_type=name,
                account_id=account_id,
                email=str(email or "").strip(),
                trigger=str(trigger or "manual"),
                source_system=str(source_system or "native_operations"),
                source_id=source_id,
                idempotency_key=idempotency_key,
                parent_task_id=parent_task_id,
                **({"team_id": team_id} if team_id is not None else {}),
                batch_id=batch_id,
                batch_ordinal=batch_ordinal,
                resource_family=str(resource_family or "openai_interactive"),
                data=payload,
                **({"account_request": True, "lock_account_request": account_request_target is not None,
                    "claim_before_create": claim_before_create} if account_request_key else {}),
                **({"conn": conn} if conn is not None else {}),
            )
    except Exception as exc:
        if isinstance(exc, OperationAccountDeactivated):
            return {
                "accepted": False,
                "busy": False,
                "deactivated": True,
                "error_code": "account_deactivated",
                "error": str(exc) or "账号已废号，禁止创建任务",
            }
        if "uq_operation_runs_active_account_family" in str(exc) or "duplicate key" in str(exc).lower():
            active = task_gateway._operation().active_run_for_account(
                int(account_id), str(resource_family or "openai_interactive"),
                **({"conn": conn} if conn is not None else {}),
            ) if account_id else None
            return {
                "accepted": False,
                "busy": True,
                "reused": False,
                "error": "该账号已有排队或运行中的账号操作",
                "task_id": int(active.get("task_id") or 0) or None if active else None,
                "run_id": int(active.get("id") or 0) or None if active else None,
            }
        raise
    if created.get("request_rejected"):
        return {"accepted": False, **created["request_rejected"]}
    run = created.get("run") if isinstance(created.get("run"), Mapping) else {}
    run_id = int(run.get("id") or 0) or None
    task_id = int(created.get("id") or 0) or None
    status = str(run.get("status") or created.get("status") or "queued")
    reused = bool(created.get("idempotent"))
    result: dict[str, Any] = {
        "accepted": True,
        # ``busy`` is a rejection/conflict signal for compatibility callers;
        # a newly accepted durable queue item is not a busy result.
        "busy": bool(not account_request_key and reused and status in {"queued", "running", "cancelling", "settling", "waiting"}),
        "reused": reused,
        "task_id": task_id,
        "run_id": run_id,
        "account_id": int(account_id) if account_id else None,
        "email": str(email or "").strip(),
        "status": status,
        "source_system": str(created.get("source_system") or source_system),
        "source_id": str(created.get("source_id") or source_id or idempotency_key or ""),
        "trigger": str(trigger or "manual"),
    }
    if captured_config is not None:
        result["config_snapshot_revision"] = captured_config.get("config_snapshot_revision")
    if dispatch and not reused:
        task_gateway.notify_dispatch()
    return result
