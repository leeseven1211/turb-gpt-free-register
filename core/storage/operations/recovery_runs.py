"""无有效许可的过期 Run 锁定、终态与租约写入。"""
from __future__ import annotations

from core.bulk_operations import execution as bulk_execution
from core.storage.operations import common as _common


def lock_managed_orphans(conn, cur, stale_seconds: int) -> dict[int, dict]:
    cur.execute(f"""SELECT r.id,(r.data->>'bulk_target_round_id')::bigint AS target_id
        FROM {_common._table('operation_runs')} r WHERE r.data->>'bulk_target_round_id' ~ '^[0-9]+$'
          AND r.status IN ('running','cancelling','settling')
          AND (r.heartbeat_at IS NULL OR r.heartbeat_at < now() - (%s * interval '1 second'))
          AND NOT EXISTS (SELECT 1 FROM {_common._permit_table()} p WHERE p.run_id=r.id AND p.released_at IS NULL)
        ORDER BY target_id,r.id""", (stale_seconds,))
    managed_candidates = list(cur.fetchall())
    managed_targets = {}
    for candidate in managed_candidates:
        managed = bulk_execution.lock_run(conn, int(candidate["id"]))
        if managed:
            managed_targets[int(managed["id"])] = managed
    return managed_targets


def interrupt_orphaned_runs_cur(cur, stale_seconds: int) -> list[dict]:
    cur.execute(
        f"""
        UPDATE {_common._table('operation_runs')} AS run
        SET status=CASE
                WHEN run.data->'remote_intent'->>'kind'='remote_write'
                 AND COALESCE(
                     run.data->'remote_intent'->>'receipt_state',
                     run.data->'remote_intent'->>'state', 'started'
                 )
                     NOT IN ('rejected', 'not_submitted')
                THEN 'attention_required'
                ELSE 'interrupted'
            END,
            completed_at=now(), heartbeat_at=now(),
            progress_stage='complete',
            error_message=CASE
                WHEN run.data->'remote_intent'->>'kind'='remote_write'
                 AND COALESCE(
                     run.data->'remote_intent'->>'receipt_state',
                     run.data->'remote_intent'->>'state', 'started'
                 )
                     NOT IN ('rejected', 'not_submitted')
                THEN '执行进程已中断，当前步骤未完成回执核验'
                ELSE '执行进程已重启，原 attempt 中断'
            END,
            result_summary=CASE
                WHEN run.data->'remote_intent'->>'kind'='remote_write'
                 AND COALESCE(
                     run.data->'remote_intent'->>'receipt_state',
                     run.data->'remote_intent'->>'state', 'started'
                 )
                     NOT IN ('rejected', 'not_submitted')
                THEN COALESCE(run.result_summary, '{{}}'::jsonb) || jsonb_build_object(
                    'outcome', 'request_unknown',
                    'reconcile_required', true,
                    'cause_code', COALESCE(run.result_summary->>'cause_code', 'worker_interrupted'),
                    'execution_id', COALESCE(run.execution_id, ''),
                    'lease_owner', COALESCE(run.execution_id, ''),
                    'remote_action', run.data->'remote_intent'->>'action',
                    'remote_intent_state', COALESCE(
                        run.data->'remote_intent'->>'receipt_state',
                        run.data->'remote_intent'->>'state', 'started'
                    )
                )
                ELSE COALESCE(run.result_summary, '{{}}'::jsonb) || jsonb_build_object(
                    'outcome', 'interrupted',
                    'cause_code', COALESCE(run.result_summary->>'cause_code', 'worker_interrupted'),
                    'recovery_reason', 'worker_restart'
                )
            END
        FROM {_common._table('operation_tasks')} task
        WHERE run.task_id=task.id
          AND run.source_system NOT IN ('registration_jobs', 'account_action_tasks')
          AND run.status IN ('running', 'cancelling', 'settling')
          AND NOT EXISTS (SELECT 1 FROM {_common._permit_table()} p
              WHERE p.run_id=run.id AND p.released_at IS NULL)
          AND (run.heartbeat_at IS NULL OR run.heartbeat_at < now() - (%s * interval '1 second'))
          AND NOT EXISTS (
              SELECT 1 FROM {_common._table('account_operation_leases')} lease
              WHERE lease.run_id=run.id AND lease.expires_at > now()
          )
        RETURNING run.id, run.task_id, run.account_id, run.batch_id,
                  run.status, run.data, run.execution_id, task.source_system,
                  run.result_summary, run.error_message, task.task_type
        """,
        (stale_seconds,),
    )
    return list(cur.fetchall())


def release_orphaned_leases_cur(cur, run_ids: list[int]) -> None:
    if run_ids:
        cur.execute(
            f"DELETE FROM {_common._table('account_operation_leases')} WHERE run_id = ANY(%s)",
            (run_ids,),
        )
