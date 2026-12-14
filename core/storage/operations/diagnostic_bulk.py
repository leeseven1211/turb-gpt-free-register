"""现有终态事务中用于批量收口的 Run 诊断首写。"""
from __future__ import annotations

from collections.abc import Mapping
import json

from core.operations.diagnostics import (
    DiagnosticValidationError, normalize_diagnostic, serialize_observation, validate_observation,
)
from core.storage.operations import common
from core.storage.operations.diagnostics import _event_refs, _input_projection_sql, _SUMMARY_FIELDS
from sqlalchemy import BigInteger, bindparam, column, func, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.operation_entities import OperationRun
from core.storage.orm.operation_commands import operation_session


_CHUNK_SIZE = 500
_TERMINAL_STATUSES = sorted(common._TERMINAL_STATUSES | {"request_unknown", "manual_reconcile"})


def write_terminal_run_diagnostics_cur(
    cur, *, observations: Mapping[int, Mapping], source_systems: tuple[str, ...] | None = None,
    include_legacy: bool = True,
) -> int:
    """只为已锁定终态 Run 集合首写已确认的 Run 级事实。"""
    from core.storage.operations.diagnostic_reads import selected_diagnostic_source_cur

    bounded = {
        int(run_id): frozen for run_id, value in observations.items()
        if value is not None and (frozen := serialize_observation(value)) is not None and not any(_event_refs(frozen))
    }
    if not bounded:
        return 0
    join, basis = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=source_systems)
    status = "s.effective_status" if join else "r.status"
    error = "s.effective_error_message" if join else "r.error_message"
    summary = "COALESCE(s.source_summary, r.result_summary)" if join else "r.result_summary"
    source_clause = " AND r.source_system=ANY(%s)" if source_systems else ""
    run_ids = sorted(bounded)
    updated = 0
    for pos in range(0, len(run_ids), _CHUNK_SIZE):
        parameters = (run_ids[pos:pos + _CHUNK_SIZE], _TERMINAL_STATUSES)
        if source_systems:
            parameters = (*parameters, list(source_systems))
        legacy_columns = f""", r.error_code,{error} AS error_message,r.progress_stage,r.cancel_reason,
                               {_input_projection_sql(summary, _SUMMARY_FIELDS, summary=True)} AS summary""" if include_legacy else ""
        cur.execute(f"""SELECT r.id,r.task_id,r.run_uuid,r.execution_id,r.status,r.completed_at,
                               t.task_type,t.attempt_id,{basis} AS token{legacy_columns}
                        FROM {common._table('operation_runs')} r
                        JOIN {common._table('operation_tasks')} t ON t.id=r.task_id {join}
                        WHERE r.id=ANY(%s) AND r.status=ANY(%s) AND r.status={status}{source_clause}
                          AND r.diagnostic_revision=0 AND r.diagnostic IS NULL
                        ORDER BY r.id FOR UPDATE OF r""", parameters)
        updates = []
        for row in cur.fetchall():
            context = {
                "run_id": row["id"], "task_id": row["task_id"], "run_uuid": row["run_uuid"],
                "execution_id": row["execution_id"], "task_type": row["task_type"], "attempt_id": row["attempt_id"],
                "status": row["status"], "completed_at": row["completed_at"], "source_token": row["token"],
            }
            observation = bounded[row["id"]]
            if any(value is not None and str(value) != str(context.get(key))
                   for key, value in (observation.get("scope") or {}).items()):
                continue
            legacy = {}
            if include_legacy:
                legacy = {key: row.get(key) for key in ("error_message", "error_code", "progress_stage", "cancel_reason")}
                legacy["result_summary"] = row["summary"]
            try:
                value = normalize_diagnostic(context=context, observation=observation, evidence=[], legacy=legacy)
                checked = validate_observation(value)
            except DiagnosticValidationError:
                # 同一终态事务中的原业务必须保留。需更多证据的条目留待单条规范化。
                continue
            updates.append({"id": row["id"], "diagnostic": checked})
        if updates:
            source = func.jsonb_to_recordset(bindparam("diagnostic_updates", updates, type_=JSONB)).table_valued(
                column("id", BigInteger), column("diagnostic", JSONB),
            ).render_derived(name="s", with_types=True)
            with operation_session(cur.connection) as session:
                updated += session.execute(update(OperationRun).values(
                    diagnostic=source.c.diagnostic, diagnostic_revision=1, diagnostic_updated_at=func.now(),
                ).where(OperationRun.id == source.c.id, OperationRun.diagnostic_revision == 0, OperationRun.diagnostic.is_(None)),
                    execution_options={"synchronize_session": False}).rowcount
    return updated
