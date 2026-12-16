"""任务和依赖恢复的兼容入口，以及恢复事务与通知编排。"""
from __future__ import annotations

import threading

from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations import projection as _projection
from core.storage.operations import recovery_projection, recovery_runs
from core.storage.operations import schema as _schema
from core.storage.operations.recovery_permits import (
    _exact_receipt,
    _original_process_exited,
    _participating_ticket,
    _recover_participating_one,
    _recover_terminal_permit,
    _recovery_resource_disposition,
    _recovery_result,
)
from core.storage.operations.recovery_reads import (
    has_active_runtime_operations,
    list_active_runtime_recovery_exclusions,
    list_interrupted_runtime_runs,
    list_reconciliation_accounts,
    mark_runtime_run_projection_reconciled,
)
from sqlalchemy import func, literal_column
from core.storage.orm.operation_runtime_entities import OperationDependency
from core.storage.orm.operation_commands import change
from core.storage.orm.record_statements import trusted_clause
from sqlalchemy import select
from core.storage.orm.execution_entities import ExecutionPermit
from core.storage.orm.runtime_access import columns as permit_columns, rows as permit_rows

_SETTLEMENT_RECOVERY_LOCK = threading.RLock()
_SETTLEMENT_RECOVERY_CURSOR: dict[str, str] = {}
_ORPHAN_BATCH_SIZE = 64


def recover_participating_executions(*, stale_after_seconds: int = 15 * 60, limit: int = 32) -> dict:
    """Bounded healthy-owner recovery barrier before any permit recovery scan."""
    from core.storage.operations import permits, runtime_leases, settlements

    with _SETTLEMENT_RECOVERY_LOCK:
        _schema.init_operation_schema()
        domain = permits._settlement_domain()
        # The ordinary fallback cannot be made faster to manufacture recovery.
        stale_seconds = max(15 * 60, min(7 * 24 * 60 * 60, int(stale_after_seconds or 0)))
        with _common.settlement_scope(domain):
            with _common._connect() as conn, conn.cursor() as cur:
                cursor = _SETTLEMENT_RECOVERY_CURSOR.get(domain.domain_id, "")
                statement = select(*permit_columns(ExecutionPermit)).where(
                    ExecutionPermit.released_at.is_(None), ExecutionPermit.metadata_payload.has_key("settlement_ticket"),
                ).order_by(ExecutionPermit.permit_id).limit(max(1, min(256, int(limit))))
                candidates = permit_rows(conn, statement.where(ExecutionPermit.permit_id > cursor), permit_schema=domain.permit_schema)
                if not candidates and cursor:
                    _SETTLEMENT_RECOVERY_CURSOR.pop(domain.domain_id, None)
                    candidates = permit_rows(conn, statement, permit_schema=domain.permit_schema)
                if candidates:
                    _SETTLEMENT_RECOVERY_CURSOR[domain.domain_id] = str(candidates[-1]["permit_id"])
        recovered, cleanup_done, released = 0, 0, 0
        for row in candidates:
            ticket = _participating_ticket(row, domain)
            if ticket is None or not _original_process_exited(ticket["owner"]):
                continue
            # Storage also enforces owner-exit/local callback handoff on claim.
            # Never adopt arbitrary domain jobs while their callback is live.
            for _ in range(8):
                job = settlements.run_cleanup_once(domain=domain, permit_id=row["permit_id"],
                                                   execution_id=row["execution_id"])
                if not job or job.get("state") not in {"done", "superseded"}:
                    break
                cleanup_done += 1
            try:
                count, release_ready = _recover_participating_one(
                    row, domain=domain, stale_seconds=stale_seconds)
                recovered += count
            except Exception:
                # A commit may have succeeded before its acknowledgement was
                # lost. Only exact durable proof permits the later release.
                with _common.settlement_scope(domain):
                    proof = settlements.read_disposition(ticket, domain=domain)
                    if proof is None:
                        with _common._connect() as conn, conn.cursor() as cur:
                            proof = _exact_receipt(cur, ticket)
                if proof is None:
                    raise
                release_ready = True
            if release_ready:
                released += int(permits.release(
                    row["permit_id"], row["execution_id"], reason="settlement_recovery_confirmed",
                    schema=domain.permit_schema, database_url=domain.database_url))
        result = permits.recover_execution_permits()
        with _common.settlement_scope(domain):
            runtime_leases._cleanup_expired_leases(limit=limit)
        return {**result, "released": result["released"] + released,
                "recovered": recovered, "cleanup_done": cleanup_done}


def recover_stale_task_dependencies(*, stale_after_seconds: int = 15 * 60) -> int:
    """Return abandoned dependency claims to the ready queue after restart."""
    _schema.init_operation_schema()
    from core.storage.operations import permits

    recover_participating_executions(stale_after_seconds=stale_after_seconds)
    age = max(1, int(stale_after_seconds))
    with _common._connect() as conn, conn.cursor() as cur:
        permits.admission_lock(conn)
        return change(conn, OperationDependency, {
            "status": "ready", "next_attempt_at": func.now(), "updated_at": func.now(),
            "last_error": func.coalesce(OperationDependency.last_error, "dispatcher claim timed out"),
        }, OperationDependency.status == "running",
            OperationDependency.updated_at < func.now() - age * literal_column("interval '1 second'"),
            trusted_clause(f"NOT EXISTS (SELECT 1 FROM {_common._permit_table()} p "
                           "WHERE p.execution_key='operation_dependency:' || id::text AND p.released_at IS NULL)"))


def recover_interrupted_runtime_runs(*, stale_after_seconds: int = 15 * 60) -> int:
    """收口真正失去 worker 的 attempt；有效租约和新鲜心跳均保留。

    WebUI 可能只是一个进程，原生 worker 也可能来自另一个进程。启动时
    不能把所有 ``running`` 行当成自己的；只有心跳已经过期且不存在有效
    account lease 的行才属于可恢复的孤儿执行。
    """
    _schema.init_operation_schema()

    settlement_recovery = recover_participating_executions(stale_after_seconds=stale_after_seconds)
    stale_seconds = max(1, min(7 * 24 * 60 * 60, int(stale_after_seconds or 0)))
    total, after = settlement_recovery["recovered"], 0
    while True:
        candidates, recovered = _recover_orphan_batch(stale_seconds, after=after)
        total += recovered
        if len(candidates) < _ORPHAN_BATCH_SIZE:
            return total
        after = int(candidates[-1]["id"])


def _recover_orphan_batch(stale_seconds: int, *, after: int) -> tuple[list[dict], int]:
    """逐批释放准入锁，投影与执行状态同事务，重启按未收口的事实继续。"""
    from core.storage.operations import permits

    with _common._connect() as conn, conn.cursor() as cur:
        permits.admission_lock(conn)
        candidates = recovery_runs.orphan_candidates(conn, stale_seconds, after=after, limit=_ORPHAN_BATCH_SIZE)
        if not candidates:
            return [], 0
        managed_targets = recovery_runs.lock_managed_orphans(conn, candidates)
        recovered = recovery_runs.interrupt_orphaned_runs_cur(cur, stale_seconds, [int(row["id"]) for row in candidates])
        run_ids = [int(row["id"]) for row in recovered]
        task_ids, ready_dependencies = recovery_projection.project_orphaned_tasks_cur(cur, recovered, run_ids)
        recovery_runs.release_orphaned_leases_cur(cur, run_ids)
        recovery_projection.project_orphaned_codex_accounts_cur(cur, recovered)
        _projection._refresh_batches(cur, [row.get("batch_id") for row in recovered])
        recovered_ids = set(run_ids)
        for managed, owned_ids in managed_targets.values():
            if not recovered_ids.isdisjoint(owned_ids):
                bulk_execution.changed(bulk_fact_work(conn), managed, event_kind="recovered")
    if ready_dependencies:
        from core.operations import task_gateway

        for dependency in ready_dependencies:
            task_gateway.notify_dependency_ready(dependency)
    return candidates, len(task_ids)
