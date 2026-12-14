"""Team 任务父链、回执围栏与批次关联的数据库操作。"""
from __future__ import annotations

import json
from sqlalchemy import any_, func, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.domain_commands import all_rows, columns, equal, execute, one
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run, OperationBatch as Batch
from core.storage.orm.operation_runtime_entities import OperationBatchItem as BatchItem
from core.storage.orm.team_entities import TeamJoinItem as Item, TeamJoinRequest as Request, TeamInvitation as Invitation


from psycopg.rows import dict_row

from core.storage.operations import common


def lock_parent_runs(conn, task_id):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"""
            WITH RECURSIVE parents AS (
              SELECT id,parent_task_id,last_run_id FROM {common._table('operation_tasks')} WHERE id=%s
              UNION ALL
              SELECT p.id,p.parent_task_id,p.last_run_id FROM {common._table('operation_tasks')} p
              JOIN parents ON p.id=parents.parent_task_id
            ) SELECT r.id,r.status,r.cancel_requested_at FROM {common._table('operation_runs')} r
              WHERE r.id IN (SELECT last_run_id FROM parents) ORDER BY r.id FOR UPDATE
        """, (int(task_id),))
        return cur.fetchall()


def lock_task_batch(conn, task_id):
    return one(conn, select(Task.batch_id).where(Task.id == int(task_id)).with_for_update(), schema=common._schema_name())["batch_id"]


def attach_join_batch(conn, batch_id, *, task_id, run_id):
    execute(conn, update(Task).where(Task.id == int(task_id)).values(batch_id=batch_id), schema=common._schema_name())
    execute(conn, update(Run).where(Run.id == int(run_id)).values(batch_id=batch_id), schema=common._schema_name())
    execute(conn, insert(BatchItem).values(batch_id=batch_id, task_id=int(task_id), run_id=int(run_id), ordinal=1), schema=common._schema_name())


def find_active_action(conn, source_system, team_id, kind, statuses):
    return one(conn, select(Task.id.label("task_id"), Run.id.label("run_id"), Run.status).join(Run, Run.id == Task.last_run_id).where(
        equal(Task.source_system, source_system), Task.team_id == int(team_id), equal(Task.task_type, kind), Task.account_id.is_(None),
        Run.status == any_(list(statuses))).order_by(Task.id.desc()).limit(1), schema=common._schema_name())


def write_sync_batch_items(conn, batch_id: int, items) -> None:
    """同一执行可属于多次同步受理，原有 Task 批次引用保持准确。"""
    from core.storage.operations import projection

    accepted = [item for item in items if item.get("task_id") and item.get("run_id")]
    skipped = [item for item in items if not item.get("task_id")]
    with conn.cursor(row_factory=dict_row) as cur:
        for ordinal, item in enumerate(accepted, 1):
            execute(conn, insert(BatchItem).values(batch_id=int(batch_id), task_id=int(item["task_id"]), run_id=int(item["run_id"]), ordinal=ordinal)
                .on_conflict_do_nothing(index_elements=[BatchItem.batch_id, BatchItem.run_id]), schema=common._schema_name())
            execute(conn, update(Task).where(Task.id == int(item["task_id"]), Task.batch_id.is_(None)).values(batch_id=int(batch_id)), schema=common._schema_name())
            execute(conn, update(Run).where(Run.id == int(item["run_id"]), Run.batch_id.is_(None)).values(batch_id=int(batch_id)), schema=common._schema_name())
        skipped_data = {"skipped": [{"team_id": item.get("team_id"), "reason_code": item.get("reason_code")} for item in skipped]}
        execute(conn, update(Batch).where(Batch.id == int(batch_id)).values(skipped_count=len(skipped),
            data=Batch.data.op("||")(skipped_data)), schema=common._schema_name())
        projection._refresh_batches(cur, [int(batch_id)])


def get_current_run_with_task_lock(conn, task_id):
    current = dict(one(conn, select(*columns(Task)).where(equal(Task.id, task_id)).with_for_update(), schema=common._schema_name()))
    return dict(one(conn, select(*columns(Run)).where(equal(Run.id, current["last_run_id"])), schema=common._schema_name()))


def read_cancellation_family(conn, task_id, source_system):
    with conn.cursor(row_factory=dict_row) as cur:
        # 子任务入队同样先锁父链；拿到锁后再读取后代，覆盖并发创建边界。
        cur.execute(f"SELECT r.id FROM {common._table('operation_runs')} r "
                    f"JOIN {common._table('operation_tasks')} t ON t.last_run_id=r.id "
                    "WHERE t.id=%s FOR UPDATE OF r", (int(task_id),))
        cur.fetchall()
        cur.execute(f"""
            WITH RECURSIVE family AS (
              SELECT id,last_run_id,task_type,data FROM {common._table('operation_tasks')} WHERE id=%s
              UNION ALL
              SELECT child.id,child.last_run_id,child.task_type,child.data
              FROM {common._table('operation_tasks')} child JOIN family ON child.parent_task_id=family.id
              WHERE child.source_system=%s
            ) SELECT family.*,r.status FROM family
              JOIN {common._table('operation_runs')} r ON r.id=family.last_run_id
              ORDER BY family.id DESC
        """, (int(task_id), source_system))
        return [dict(row) for row in cur.fetchall()]


def validate_gateway_fence(context, conn):
    from core.storage.operations import store
    with conn.cursor(row_factory=dict_row) as cur:
        if context.account_id is None:
            store._remote_checkpoint_fence(
                cur, context.run_id, execution_id=context.execution_id,
                lease_token=None, require_lease=False,
            )
        else:
            store.fence_execution(cur, **context.execution_fence)


def join_result_rows(conn, team_id, request_id, task_id, run_id):
    fields = ("ordinal", "acceptance_status", "execution_status", "reason_code", "task_id", "run_id", "invitation_id")
    return all_rows(conn, select(*(getattr(Item, field) for field in fields)).join(Request, Request.id == Item.request_id).where(
        equal(Request.team_id, team_id), equal(Request.id, request_id), equal(Request.task_id, task_id), equal(Request.run_id, run_id)).order_by(Item.ordinal))


def lock_join_invitation(conn, team_id, invitation_id):
    return one(conn, select(*columns(Invitation)).where(equal(Invitation.team_id, team_id), equal(Invitation.id, invitation_id)).with_for_update())
