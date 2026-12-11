"""保留旧任务运行写入入口的参数和延迟装配。"""
from __future__ import annotations

from typing import Any, Mapping

from core.storage.operations import runtime as _runtime


def submit_intent(intent, *, domain, deadline=None):
    from core.storage.operations import settlements
    return settlements.submit_intent(intent, domain=domain, deadline=deadline)


def read_receipt(intent, *, domain, deadline=None):
    from core.storage.operations import settlements
    return settlements.read_receipt(intent, domain=domain, deadline=deadline)


def pending_cleanup(*, domain, limit=32, deadline=None):
    from core.storage.operations import settlements
    return settlements.pending_cleanup(domain=domain, limit=limit, deadline=deadline)


def run_cleanup_once(*, domain, deadline=None, permit_id=None, execution_id=None):
    from core.storage.operations import settlements
    return settlements.run_cleanup_once(domain=domain, deadline=deadline, permit_id=permit_id, execution_id=execution_id)


def cleanup_blocks_permit(permit_id, execution_id, *, domain, conn=None, deadline=None):
    from core.storage.operations import settlements
    return settlements.cleanup_blocks_permit(permit_id, execution_id, domain=domain, conn=conn, deadline=deadline)


def mark_task_dependency_ready(
    *,
    child_source_system: str,
    child_source_id: str,
    child_status: str,
    child_result: dict | None = None,
) -> list[dict]:
    return _runtime.mark_task_dependency_ready(child_source_system=child_source_system, child_source_id=child_source_id, child_status=child_status, child_result=child_result)


def requeue_claimed_run(
    run_id: int,
    *,
    execution_id: str,
    reason: str,
    delay_seconds: float = 1.0,
    data: Mapping[str, Any] | None = None,
    stage: str = "queued",
    lease_token: str | None = None,
    settlement_intent=None, settlement_domain=None, deadline=None,
) -> dict | None:
    return _runtime.requeue_claimed_run(run_id, execution_id=execution_id, reason=reason, delay_seconds=delay_seconds, data=data, stage=stage, lease_token=lease_token, settlement_intent=settlement_intent, settlement_domain=settlement_domain, deadline=deadline)


def _remote_checkpoint_fence(
    cur,
    run_id: int,
    *,
    execution_id: str,
    lease_token: str | None,
    require_lease: bool,
) -> dict:
    return _runtime._remote_checkpoint_fence(cur, run_id, execution_id=execution_id, lease_token=lease_token, require_lease=require_lease)


def finish_run(
    run_id: int,
    *,
    status: str,
    message: str = "",
    result_summary: dict | None = None,
    diagnostic: Mapping | None = None,
    error: str | None = None,
    execution_id: str | None = None,
    lease_token: str | None = None,
    force_terminate: bool = False,
    settlement_intent=None, settlement_domain=None, deadline=None,
) -> dict:
    return _runtime.finish_run(
        run_id, status=status, message=message, result_summary=result_summary, diagnostic=diagnostic,
        error=error, execution_id=execution_id, lease_token=lease_token, force_terminate=force_terminate,
        settlement_intent=settlement_intent, settlement_domain=settlement_domain, deadline=deadline,
    )
