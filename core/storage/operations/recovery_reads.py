"""中断 Run 查询、投影标记和旧任务恢复排除条件。"""
from __future__ import annotations

from typing import Any, Iterable

from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from sqlalchemy import bindparam, func, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import aliased
from core.storage.orm.operation_entities import OperationRun, OperationTask
from core.storage.orm.operation_commands import columns, first, rows as entity_rows
from core.storage.orm.record_statements import trusted_clause

r = aliased(OperationRun, name="r")
t = aliased(OperationTask, name="t")


def list_interrupted_runtime_runs(
    *, task_type: str | None = None,
    recovery_reason: str | None = None,
    limit: int = 500,
) -> list[dict]:
    """列出因 worker 中断而收口、仍需业务投影清理的 Run。"""
    _schema.init_operation_schema()
    clauses = [
        "r.status='interrupted'",
        "r.result_summary->>'recovery_reason'=%s",
        "COALESCE(r.result_summary->>'projection_reconciled', 'false') <> 'true'",
    ]
    params: list[Any] = [str(recovery_reason or "worker_restart")]
    if task_type:
        clauses.append("t.task_type=%s")
        params.append(str(task_type))
    params.append(max(1, min(5000, int(limit or 500))))
    with _common._connect() as conn, conn.cursor() as cur:
        selected = entity_rows(conn, select(*columns(r), t.task_type, t.email_snapshot, t.trigger, t.parent_task_id).join(
            t, t.id == r.task_id,
        ).where(trusted_clause(" AND ".join(clauses), params[:-1])).order_by(r.id).limit(params[-1]))
        return [_common._row(row) or {} for row in selected]


def mark_runtime_run_projection_reconciled(run_id: int, *, repaired_count: int = 0) -> bool:
    """标记一次中断 Run 的业务投影已经收口，避免周期重复扫描。"""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        statement = update(OperationRun).values(result_summary=func.coalesce(
            OperationRun.result_summary, bindparam("empty_summary", {}, type_=JSONB),
        ).op("||")({"projection_reconciled": True, "projection_reconciled_count": max(0, int(repaired_count or 0))})).where(
            OperationRun.id == int(run_id), OperationRun.status == "interrupted",
            OperationRun.result_summary["recovery_reason"].astext == "worker_restart",
        ).returning(OperationRun.id)
        return first(conn, statement) is not None


def has_active_runtime_operations(
    *,
    task_types: Iterable[str] | None = None,
    source_systems: Iterable[str] | None = None,
) -> bool:
    """Return whether durable active Runs cover a legacy recovery category."""
    _schema.init_operation_schema()
    clauses = [f"r.status IN ({_common._ACTIVE_RUN_STATUS_SQL})"]
    params: list[Any] = []
    if task_types is not None:
        values = [str(item).strip() for item in task_types if str(item).strip()]
        if not values:
            return False
        clauses.append("t.task_type = ANY(%s)")
        params.append(values)
    if source_systems is not None:
        values = [str(item).strip() for item in source_systems if str(item).strip()]
        if not values:
            return False
        clauses.append("t.source_system = ANY(%s)")
        params.append(values)
    with _common._connect() as conn, conn.cursor() as cur:
        return first(conn, select(r.id).join(t, t.id == r.task_id).where(
            trusted_clause(" AND ".join(clauses), params),
        ).limit(1)) is not None


def list_active_runtime_recovery_exclusions(
    *,
    task_types: Iterable[str] | None = None,
    source_systems: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Return row-level legacy recovery fences for active durable Runs.

    Startup recovery must not turn a category-wide boolean into a category-wide
    skip: one native task for account A must not leave an unrelated legacy row
    for account B running forever.  The result is deliberately limited to
    account/source identifiers so callers can pass it to their legacy storage
    recovery predicates without copying task payloads or credentials.
    """
    _schema.init_operation_schema()
    clauses = [f"r.status IN ({_common._ACTIVE_RUN_STATUS_SQL})"]
    params: list[Any] = []
    if task_types is not None:
        values = [str(item).strip() for item in task_types if str(item).strip()]
        if not values:
            return {"account_ids": [], "source_fences": []}
        clauses.append("t.task_type = ANY(%s)")
        params.append(values)
    if source_systems is not None:
        values = [str(item).strip() for item in source_systems if str(item).strip()]
        if not values:
            return {"account_ids": [], "source_fences": []}
        clauses.append("t.source_system = ANY(%s)")
        params.append(values)
    with _common._connect() as conn, conn.cursor() as cur:
        rows = entity_rows(conn, select(t.account_id, t.source_system, t.source_id, t.task_type,
            func.nullif(t.data["source_job_id"].astext, "").label("source_job_id")).select_from(r).join(
                t, t.id == r.task_id,
            ).where(trusted_clause(" AND ".join(clauses), params)).distinct())
    account_ids = sorted({
        int(row["account_id"])
        for row in rows
        if row.get("account_id") is not None
    })
    source_fences: set[tuple[str, str]] = set()
    for row in rows:
        source_system = str(row.get("source_system") or "").strip()
        source_id = str(row.get("source_id") or "").strip()
        task_type = str(row.get("task_type") or "").strip()
        # A compatibility projection owns the corresponding legacy row, so
        # its source pair is safe to pass back to that same legacy namespace.
        # A native task's arbitrary source_id is not: the same numeric value
        # can independently exist in another source table.
        if source_system in {"registration_jobs", "account_action_tasks"} and source_id:
            source_fences.add((source_system, source_id))
        # registration_resume is a native WebUI task, but it explicitly points
        # at the legacy registration job it is continuing. Preserve only that
        # declared cross-model mapping, never the native task's own source_id.
        source_job_id = str(row.get("source_job_id") or "").strip()
        if task_type == "registration_resume" and source_job_id:
            source_fences.add(("registration_jobs", source_job_id))
    return {
        "account_ids": account_ids,
        "source_fences": [
            {"source_system": source_system, "source_id": source_id}
            for source_system, source_id in sorted(source_fences)
        ],
    }


def list_reconciliation_accounts(
    *,
    task_type: str,
    account_ids: Iterable[int] | None = None,
    source_systems: Iterable[str] | None = ("native_operations",),
    limit: int = 5000,
) -> list[dict]:
    """List accounts whose current/recent attempt must be reconciled first.

    This is a read-only safety gate for producers that have another durable
    credential source. It treats every non-rejected remote-write checkpoint as
    fenced, including ``started``, ``response_received``,
    ``local_commit_required`` and ``confirmed`` while the attempt is not
    terminal. Explicit ``rejected`` is deliberately not returned.

    已确认未提交的 ``not_submitted`` 回执也不会阻止下一次认证。
    """
    _schema.init_operation_schema()
    clauses = [
        "t.task_type=%s",
        # Only the task's current Run can fence a new producer submission.
        # A prior request_unknown Run remains in history for audit/reconcile,
        # but a successful or queued retry replaces it as the active safety
        # decision for this logical task.
        "r.id=t.last_run_id",
        "("
        "t.status='attention_required' OR r.status='attention_required' "
        "OR COALESCE(r.result_summary->>'outcome','')='request_unknown' "
        "OR COALESCE(r.result_summary->>'reconcile_required','false')='true' "
        "OR ("
        "r.status NOT IN ('success','partial_success','failed','stopped','cancelled',"
        "'interrupted','deactivated','unsupported','attention_required') "
        "AND r.data->'remote_intent'->>'kind'='remote_write' "
        "AND COALESCE(r.data->'remote_intent'->>'receipt_state',"
        "r.data->'remote_intent'->>'state','started') NOT IN ('rejected','not_submitted')"
        ")"
        ")",
    ]
    params: list[Any] = [str(task_type or "").strip()]
    requested_account_ids: list[int] | None = None
    if account_ids is not None:
        requested_account_ids = list(dict.fromkeys(int(item) for item in account_ids))
        if not requested_account_ids:
            return []
        clauses.append("t.account_id = ANY(%s)")
        params.append(requested_account_ids)
    if source_systems is not None:
        values = [str(item).strip() for item in source_systems if str(item).strip()]
        if not values:
            return []
        clauses.append("t.source_system = ANY(%s)")
        params.append(values)
    requested_limit = max(1, int(limit or 5000))
    # A caller that supplies an explicit candidate set is using this as a
    # safety gate, not pagination. Return every requested account even when a
    # small default limit was passed; otherwise a producer could silently
    # skip an account whose older rows happen to sort ahead of it.
    effective_limit = (
        max(requested_limit, len(requested_account_ids))
        if requested_account_ids is not None
        else min(5000, requested_limit)
    )
    params.append(effective_limit)
    with _common._connect() as conn, conn.cursor() as cur:
        candidates = select(t.account_id, t.id.label("task_id"), t.status.label("task_status"),
            r.id.label("run_id"), r.status.label("run_status"), r.data["remote_intent"]["action"].astext.label("remote_action"),
            func.coalesce(r.data["remote_intent"]["receipt_state"].astext,
                          r.data["remote_intent"]["state"].astext).label("remote_intent_state"),
            r.result_summary).join(r, r.task_id == t.id).where(trusted_clause(" AND ".join(clauses), params[:-1])).distinct(
                t.account_id,
            ).order_by(t.account_id, r.id.desc()).cte("candidates")
        selected = entity_rows(conn, select(candidates).order_by(candidates.c.account_id).limit(params[-1]))
        rows = []
        seen_accounts: set[int] = set()
        for raw in selected:
            row = dict(raw)
            account_id = int(row["account_id"]) if row.get("account_id") else None
            if account_id is None or account_id in seen_accounts:
                continue
            seen_accounts.add(account_id)
            summary = _common._decode(row.get("result_summary"))
            summary = dict(summary) if isinstance(summary, dict) else {}
            row["result_summary"] = _common._scrub(summary)
            row["reconcile_required"] = bool(
                str(summary.get("outcome") or "").lower() == "request_unknown"
                or summary.get("reconcile_required")
                or str(row.get("run_status") or "") == "attention_required"
                or str(row.get("task_status") or "") == "attention_required"
                or (
                    str(row.get("remote_intent_state") or "") != "rejected"
                    and str(row.get("remote_intent_state") or "") != ""
                    and str(row.get("run_status") or "") not in _common._TERMINAL_STATUSES
                )
            )
            rows.append(_common._row(row) or {})
        return rows
