"""中断 Run 的任务、依赖、资源及 Codex 账号投影。"""
from __future__ import annotations

import uuid
from datetime import datetime

from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
from core.storage.operations import runtime as _runtime


def project_orphaned_tasks_cur(cur, recovered: list[dict], run_ids: list[int]) -> tuple[list[int], list[dict]]:
    ready_dependencies: list[dict] = []
    task_ids = [int(row["task_id"]) for row in recovered]
    current_task_ids: list[int] = []
    source_by_task: dict[int, str] = {}
    status_by_task: dict[int, str] = {
        int(row["task_id"]): str(row.get("status") or "interrupted")
        for row in recovered
    }
    if task_ids:
        cur.execute(
            f"SELECT id, source_system FROM {_common._table('operation_tasks')} WHERE id = ANY(%s)",
            (task_ids,),
        )
        source_by_task = {
            int(row["id"]): str(row.get("source_system") or "native_operations")
            for row in cur.fetchall()
        }
        for row in recovered:
            recovered_status = status_by_task[int(row["task_id"])]
            category, code, error_message = _common._error_fields(
                row.get("error_message"), stage="complete", task_type=str(row.get("task_type") or ""),
                result_summary=_common._decode(row.get("result_summary")), task_status=recovered_status,
            )
            cur.execute(
                f"UPDATE {_common._table('operation_runs')} SET error_category=%s, error_code=%s WHERE id=%s",
                (category, code, int(row["id"])),
            )
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')}
                SET status=%s,
                    current_stage=%s,
                    completed_at=now(),
                    updated_at=now(),
                    error_message=%s, error_category=%s, error_code=%s,
                    target_status=CASE WHEN %s='attention_required'
                        THEN 'attention_required' ELSE target_status END,
                    next_actions=%s::jsonb
                WHERE id=%s AND last_run_id=%s
                """,
                (
                    recovered_status,
                    "complete" if recovered_status == "attention_required" else "interrupted",
                    error_message, category, code,
                    recovered_status,
                    _common._json([{"action": "retry", "label": "重新执行"}]),
                    int(row["task_id"]), int(row["id"]),
                ),
            )
            if cur.rowcount:
                current_task_ids.append(int(row["task_id"]))
        from core.operations.diagnostics.adapters.control import control_observation
        from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

        write_terminal_run_diagnostics_cur(
            cur, observations={int(row["id"]): control_observation(interrupted=True) for row in recovered},
            source_systems=tuple(sorted({str(row["source_system"]) for row in recovered})),
            include_legacy=False,
        )
        cur.execute(
            f"""
            UPDATE {_common._table('operation_resources')}
            SET state='reconciliation_required',
                detail=detail || '{{"reason":"worker_restart"}}'::jsonb
            WHERE run_id = ANY(%s) AND state='acquired'
            """,
            (run_ids,),
        )
        for row in recovered:
            recovered_status = status_by_task[int(row["task_id"])]
            event_uuid = uuid.uuid4().hex
            cur.execute(
                f"""
                INSERT INTO {_common._table('operation_events')} (
                    event_uuid, task_id, run_id, source_system, source_id,
                    level, stage, event_type, message, detail
                ) VALUES (%s, %s, %s, %s, %s,
                          'WARNING', %s, %s, %s, %s::jsonb)
                """,
                (
                    event_uuid, int(row["task_id"]), int(row["id"]),
                    source_by_task.get(int(row["task_id"]), "native_operations"),
                    event_uuid,
                    "complete" if recovered_status == "attention_required" else "interrupted",
                    "run.attention_required" if recovered_status == "attention_required" else "run.interrupted",
                    str(row.get("error_message") or "执行进程已中断，当前步骤未完成"),
                    _common._json({
                        "reason": "worker_restart",
                        "outcome": "request_unknown"
                        if recovered_status == "attention_required" else "interrupted",
                        "reconcile_required": recovered_status == "attention_required",
                    }),
                ),
            )
        if current_task_ids:
            cur.execute(
                f"""
                SELECT DISTINCT parent_task_id
                FROM {_common._table('operation_tasks')}
                WHERE id = ANY(%s) AND parent_task_id IS NOT NULL
                """,
                (current_task_ids,),
            )
            for parent in cur.fetchall():
                _runtime._reconcile_parent_task_cur(cur, int(parent["parent_task_id"]))
            from core.storage.operations import registration_completion

            for row in recovered:
                if str(row.get("task_type") or "") == "password_setup" and int(row["task_id"]) in current_task_ids:
                    registration_completion.reconcile_for_child(cur, int(row["task_id"]))
            # A dependency is keyed to the logical child task, but an old
            # attempt must not wake it after a newer retry has become the
            # task's last_run_id. Only tasks whose current attempt was
            # actually interrupted are eligible here.
            for recovered_status in ("interrupted", "attention_required"):
                for source_system in sorted({source_by_task.get(task_id, "native_operations") for task_id in current_task_ids}):
                    source_task_ids = [
                        str(task_id) for task_id in current_task_ids
                        if status_by_task.get(task_id) == recovered_status
                        and source_by_task.get(task_id, "native_operations") == source_system
                    ]
                    if not source_task_ids:
                        continue
                    cur.execute(
                        f"""
                        UPDATE {_common._table('operation_task_dependencies')} dependency
                        SET status='ready', child_status=%s,
                            child_result=%s::jsonb, ready_at=now(),
                            next_attempt_at=NULL, last_error=NULL, updated_at=now()
                        WHERE dependency.status='waiting'
                          AND dependency.child_source_system=%s
                          AND dependency.child_source_id = ANY(%s)
                        RETURNING dependency.*
                        """,
                        (
                            recovered_status,
                            _common._json({
                                "status": recovered_status,
                                "reason": "worker_restart",
                                "outcome": "request_unknown"
                                if recovered_status == "attention_required" else "interrupted",
                                "reconcile_required": recovered_status == "attention_required",
                            }),
                            source_system, source_task_ids,
                        ),
                    )
                    ready_dependencies.extend(
                        _common._row(dict(dependency)) or {} for dependency in cur.fetchall()
                    )
    return task_ids, ready_dependencies


def project_orphaned_codex_accounts_cur(cur, recovered: list[dict]) -> None:
    # Only the Codex adapter owns these legacy account columns.  A stale
    # live/refresh/setup run must not clear Codex or other business state
    # merely because the generic durable recovery pass saw its account id.
    codex_status_by_account: dict[int, str] = {}
    for row in recovered:
        if row.get("account_id") and str(row.get("task_type") or "") == "codex_retry":
            account_number = int(row["account_id"])
            codex_status_by_account[account_number] = (
                "attention_required"
                if str(row.get("status") or "") == "attention_required"
                else "interrupted"
            )
    for account_number, last_status in codex_status_by_account.items():
        cur.execute(
            f"""
            UPDATE {postgres_store.qualified(record_store.ACCOUNTS.name)}
            SET codex_execution_status='empty', codex_active_run_id=NULL,
                codex_last_run_status=%s,
                codex_status=CASE
                    WHEN codex_status='success' THEN codex_status
                    ELSE %s
                END,
                updated_at=%s
            WHERE id=%s
            """,
            (
                last_status, last_status,
                datetime.now().isoformat(timespec="seconds"), account_number,
            ),
        )
