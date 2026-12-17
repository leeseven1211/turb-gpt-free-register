"""任务历史归档的候选筛选和短事务锁探测。"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from core.storage.orm.array_predicates import array_member
from core.storage.operations import common
from core.storage.operations.common import _table as table
from sqlalchemy import select, tuple_
from core.storage.orm.operation_entities import OperationBatch, OperationRun, OperationTask
from core.storage.orm.operation_commands import rows


def _eligible_tasks():
    return f"""
    SELECT task.id, task.batch_id, task.source_system, task.completed_at, task.xmin::text AS version
    FROM {table('operation_tasks')} task
    WHERE task.status IN ({common._TERMINAL_STATUS_SQL})
      AND NOT (task.data ? 'bulk_target_round_id')
      AND task.completed_at IS NOT NULL
      AND task.completed_at < %s
      AND NOT EXISTS (
          SELECT 1 FROM {table('operation_projection_requests')} request
          WHERE request.task_id=task.id
      )
      AND NOT EXISTS (
          SELECT 1 FROM {table('operation_runs')} uncertain_run
          WHERE uncertain_run.task_id=task.id
            AND task.task_type IN ('token_refresh', 'live_check')
            AND uncertain_run.status='failed'
            AND uncertain_run.result_summary->>'cause_code' IN ('password_change_required', 'password_page_error')
            AND uncertain_run.result_summary->>'outcome'='request_unknown'
      )
      AND NOT EXISTS (
          SELECT 1 FROM {table('operation_runs')} run
          WHERE run.task_id=task.id
            AND run.status IN ({common._ACTIVE_RUN_STATUS_SQL})
      )
      AND NOT (
          task.source_system='registration_jobs'
          AND EXISTS (
              SELECT 1 FROM {table('registration_jobs')} source_task
              WHERE source_task.id::text=task.source_id
                AND source_task.status IN ({common._ACTIVE_RUN_STATUS_SQL})
          )
      )
      AND NOT (
          task.source_system='account_action_tasks'
          AND EXISTS (
              SELECT 1 FROM {table('account_action_tasks')} source_task
              WHERE source_task.id::text=task.source_id
                AND source_task.status IN ({common._ACTIVE_RUN_STATUS_SQL})
          )
      )
      AND NOT EXISTS (
          SELECT 1
          FROM {table('account_operation_leases')} lease
          JOIN {table('operation_runs')} run ON run.id=lease.run_id
          WHERE run.task_id=task.id AND lease.expires_at >= now()
      )
      AND NOT EXISTS (
          SELECT 1 FROM {table('operation_tasks')} child
          WHERE child.id<>task.id
            AND (child.parent_task_id=task.id OR child.root_task_id=task.id)
      )
      AND NOT EXISTS (
          SELECT 1 FROM {table('operation_task_dependencies')} dependency
          WHERE dependency.status<>'completed'
            AND (
              (
                dependency.parent_source_system=task.source_system
                AND dependency.parent_source_id IN (task.source_id, task.id::text)
              ) OR (
                dependency.child_source_system=task.source_system
                AND dependency.child_source_id IN (task.source_id, task.id::text)
              )
            )
      )
      AND NOT EXISTS (
          SELECT 1 FROM {table('operation_runs')} r JOIN {common._permit_table()} p ON p.run_id=r.id
          WHERE r.task_id=task.id AND p.released_at IS NULL
      )
    """


def _eligible_batches():
    return f"""SELECT b.id, b.completed_at FROM {table('operation_batches')} b
        WHERE b.status IN ({common._TERMINAL_STATUS_SQL}) AND b.completed_at < %s
          AND b.source_system <> 'bulk_manager'
          AND NOT EXISTS (SELECT FROM {table('operation_tasks')} t WHERE t.batch_id=b.id)
          AND NOT EXISTS (SELECT FROM {table('operation_runs')} r WHERE r.batch_id=b.id)
          AND NOT EXISTS (SELECT FROM {table('operation_batch_items')} i WHERE i.batch_id=b.id)
          AND NOT EXISTS (SELECT FROM {table('operation_projection_requests')} request WHERE request.batch_id=b.id)
          AND NOT EXISTS (SELECT FROM {table('operation_projection_queue')} q
                          WHERE q.batch_id=b.id AND q.status IN ('queued','running'))"""


def _ids(rows):
    return [row['id'] for row in rows]


@dataclass(frozen=True)
class ScanPosition:
    tasks: tuple[datetime, int] | None = None
    batches: tuple[datetime, int] | None = None


def _candidate_page(cur, relation, eligibility, alias, cutoff, limit, after):
    # Evaluate the joins only for this page. A LIMIT after the joins can scan the
    # entire protected history without returning a cursor before the SQL deadline.
    model = {"operation_tasks": OperationTask, "operation_batches": OperationBatch}[relation]
    statement = select(model.id, model.completed_at).where(model.status.in_(common._TERMINAL_STATUSES), model.completed_at < cutoff)
    if after:
        statement = statement.where(tuple_(model.completed_at, model.id) > tuple_(*after))
    page = rows(cur.connection, statement.order_by(model.completed_at, model.id).limit(limit))
    if not page:
        return [], None
    next_key = (page[-1]['completed_at'], page[-1]['id']) if len(page) == limit else None
    cur.execute(eligibility + f' AND {alias}.id=ANY(%s) ORDER BY {alias}.completed_at,{alias}.id',
                (cutoff, _ids(page)))
    return cur.fetchall(), next_key


def _candidates(cutoff, limit, after):
    from core.storage.operations import history

    # These are only availability probes. Release every lock before reading payloads or writing files.
    with history._database() as conn, conn.cursor() as cur:
        candidates, task_key = ([], None) if after and not after.tasks else _candidate_page(
            cur, 'operation_tasks', _eligible_tasks(), 'task', cutoff, limit, after.tasks if after else None,
        )
        proposed = _ids(candidates)
        if proposed:
            runs = select(OperationRun.task_id, OperationRun.id).where(array_member(OperationRun.task_id, proposed)).order_by(OperationRun.id)
            seen = {(r['task_id'], r['id']) for r in rows(conn, runs)}
            held = {(r['task_id'], r['id']) for r in rows(conn, runs.with_for_update(skip_locked=True))}
            busy = {task for task, _ in seen ^ held}
            held_tasks = set(_ids(rows(conn, select(OperationTask.id).where(array_member(OperationTask.id, [i for i in proposed if i not in busy])).order_by(OperationTask.id).with_for_update(skip_locked=True))))
            # A Run may have committed between probing Runs and locking their parents.
            busy.update(task for task, _ in held ^ {(r['task_id'], r['id']) for r in rows(conn, runs)})
            busy.update(set(proposed) - held_tasks)
        else:
            busy = set()
        batches, batch_key = ([], None) if after and not after.batches else _candidate_page(
            cur, 'operation_batches', _eligible_batches(), 'b', cutoff, limit, after.batches if after else None,
        )
        proposed_batches = _ids(batches)
        empty_batches = _ids(rows(conn, select(OperationBatch.id).where(array_member(OperationBatch.id, proposed_batches)).order_by(
            OperationBatch.id,
        ).with_for_update(skip_locked=True)))
    cursor = ScanPosition(task_key, batch_key) if task_key or batch_key else None
    available = [r for r in candidates if r['id'] not in busy]
    return available, empty_batches, len(busy) + len(proposed_batches) - len(empty_batches), cursor
