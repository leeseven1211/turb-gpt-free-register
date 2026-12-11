"""Team 任务父链、回执围栏与批次关联的数据库操作。"""
from __future__ import annotations

import json

from psycopg.rows import dict_row

from core.storage import postgres
from core.storage.operations import common
from core.storage.teams.reads import _rows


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
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT batch_id FROM {common._table('operation_tasks')} WHERE id=%s FOR UPDATE",
                    (int(task_id),))
        return cur.fetchone()["batch_id"]


def attach_join_batch(conn, batch_id, *, task_id, run_id):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"UPDATE {common._table('operation_tasks')} SET batch_id=%s WHERE id=%s",
                    (batch_id, int(task_id)))
        cur.execute(f"UPDATE {common._table('operation_runs')} SET batch_id=%s WHERE id=%s",
                    (batch_id, int(run_id)))
        cur.execute(f"INSERT INTO {common._table('operation_batch_items')} (batch_id,task_id,run_id,ordinal) "
                    "VALUES (%s,%s,%s,1)", (batch_id, int(task_id), int(run_id)))


def find_active_action(conn, source_system, team_id, kind, statuses):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT t.id AS task_id,r.id AS run_id,r.status "
            f"FROM {common._table('operation_tasks')} t "
            f"JOIN {common._table('operation_runs')} r ON r.id=t.last_run_id "
            "WHERE t.source_system=%s AND t.team_id=%s AND t.task_type=%s "
            "AND t.account_id IS NULL "
            "AND r.status=ANY(%s) ORDER BY t.id DESC LIMIT 1",
            (source_system, int(team_id), kind, list(statuses)),
        )
        return cur.fetchone()


def write_sync_batch_items(conn, batch_id: int, items) -> None:
    """同一执行可属于多次同步受理，原有 Task 批次引用保持准确。"""
    from core.storage.operations import projection

    accepted = [item for item in items if item.get("task_id") and item.get("run_id")]
    skipped = [item for item in items if not item.get("task_id")]
    with conn.cursor(row_factory=dict_row) as cur:
        for ordinal, item in enumerate(accepted, 1):
            cur.execute(
                f"INSERT INTO {common._table('operation_batch_items')} (batch_id,task_id,run_id,ordinal) "
                "VALUES (%s,%s,%s,%s) ON CONFLICT(batch_id,run_id) DO NOTHING",
                (int(batch_id), int(item["task_id"]), int(item["run_id"]), ordinal),
            )
            cur.execute(f"UPDATE {common._table('operation_tasks')} SET batch_id=%s "
                        "WHERE id=%s AND batch_id IS NULL", (int(batch_id), int(item["task_id"])))
            cur.execute(f"UPDATE {common._table('operation_runs')} SET batch_id=%s "
                        "WHERE id=%s AND batch_id IS NULL", (int(batch_id), int(item["run_id"])))
        cur.execute(f"UPDATE {common._table('operation_batches')} "
                    "SET skipped_count=%s,data=data || %s::jsonb WHERE id=%s",
                    (len(skipped), json.dumps({"skipped": [
                        {"team_id": item.get("team_id"), "reason_code": item.get("reason_code")}
                        for item in skipped]}, ensure_ascii=False), int(batch_id)))
        projection._refresh_batches(cur, [int(batch_id)])


def get_current_run_with_task_lock(conn, task_id):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_tasks')} WHERE id=%s FOR UPDATE", (task_id,))
        current = dict(cur.fetchone())
        cur.execute(f"SELECT * FROM {common._table('operation_runs')} WHERE id=%s",
                    (current["last_run_id"],))
        run = dict(cur.fetchone())
        return run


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
    return _rows(conn, f"""
        SELECT i.ordinal,i.acceptance_status,i.execution_status,i.reason_code,i.task_id,i.run_id,i.invitation_id
        FROM {postgres.qualified('team_join_request_items')} i
        JOIN {postgres.qualified('team_join_requests')} j ON j.id=i.request_id
        WHERE j.team_id=%s AND j.id=%s AND j.task_id=%s AND j.run_id=%s ORDER BY i.ordinal
        """, (team_id, request_id, task_id, run_id))


def lock_join_invitation(conn, team_id, invitation_id):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT * FROM {postgres.qualified('team_invitations')} WHERE team_id=%s AND id=%s FOR UPDATE",
                    (team_id, invitation_id))
        row = cur.fetchone()
        return dict(row) if row else None
