"""Team 业务执行投影与中断任务的集合操作。"""
from __future__ import annotations

from psycopg.rows import dict_row

from core.storage import postgres
from core.storage.operations import common


def lock_finished_invitation_runs(conn):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"""
            SELECT i.team_id,i.id,i.execution_status AS old_status,r.status,r.error_code,r.error_message
            FROM {postgres.qualified('team_invitations')} i
            JOIN {common._table('operation_runs')} r ON r.id=i.last_run_id
            JOIN {postgres.qualified('team_workspaces')} w ON w.id=i.team_id
            WHERE i.execution_status IN ('none','queued','running','waiting','cancelling','settling','stopping')
              AND r.status NOT IN ('queued','running','waiting','cancelling','settling','stopping')
            ORDER BY i.team_id,i.id FOR UPDATE OF w SKIP LOCKED
        """)
        return cur.fetchall()


def settle_terminal_projections(conn):
    changed = 0
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"""
            UPDATE {postgres.qualified('team_binding_probes')} p
            SET status=CASE WHEN r.status IN ('success','failed','cancelled','interrupted') THEN r.status
                            ELSE 'interrupted' END,
                stage='complete',updated_at=now()
            FROM {common._table('operation_runs')} r
            WHERE r.id=p.run_id AND p.status IN ('queued','running')
              AND r.status NOT IN ('queued','running','waiting','cancelling','settling','stopping')
        """)
        changed += cur.rowcount
        cur.execute(f"""
            UPDATE {postgres.qualified('team_join_requests')} j SET
                status=CASE WHEN r.status IN ('success','partial_success','failed','stopped','cancelled','interrupted')
                            THEN r.status ELSE 'failed' END,
                waiting_reason_code=NULL,updated_at=now()
            FROM {common._table('operation_runs')} r
            WHERE r.id=j.run_id AND j.status IN ('preparing','queued','running','waiting')
              AND r.status NOT IN ('queued','running','waiting','cancelling','settling','stopping')
        """)
        changed += cur.rowcount
        cur.execute(f"""
            UPDATE {postgres.qualified('team_members')} m SET execution_status=
              CASE WHEN r.status='attention_required' THEN 'failed' ELSE r.status END
            FROM {common._table('operation_runs')} r
            WHERE r.id=m.last_run_id
              AND r.status IN ('success','partial_success','failed','stopped','cancelled','interrupted','deactivated','unsupported','attention_required')
              AND m.execution_status IS DISTINCT FROM CASE WHEN r.status='attention_required' THEN 'failed' ELSE r.status END
        """)
        changed += cur.rowcount
        # 复用的同步 Run 可以关联新批次；其 terminal 写入只自动刷新原始批次。
        cur.execute(f"""
            SELECT b.id FROM {common._table('operation_batches')} b
            WHERE b.batch_type='team_sync' AND b.status IN ('queued','running')
              AND EXISTS (
                SELECT 1 FROM {common._table('operation_batch_items')} item
                JOIN {common._table('operation_runs')} r ON r.id=item.run_id
                WHERE item.batch_id=b.id AND r.status<>'queued'
              )
            ORDER BY b.id LIMIT 100
        """)
        batch_ids = [int(row["id"]) for row in cur.fetchall()]
        if batch_ids:
            from core.storage.operations import projection
            projection._refresh_batches(cur, batch_ids)
    return changed


def lock_interrupted_tasks(conn, source_system):
    with conn.cursor(row_factory=dict_row) as cur:
        # generic recovery 已先把失去 worker 的 Run 终态化；新 Run 会重新核对远端。
        # 已删除的 Team 不恢复。投影更新已持有子表写锁，有 Team 锁竞争时由下轮处理。
        cur.execute(f"""
            SELECT t.id,t.task_type,t.team_id,t.data,r.id AS run_id,r.data AS run_data
            FROM {common._table('operation_tasks')} t
            JOIN {common._table('operation_runs')} r ON r.id=t.last_run_id
            LEFT JOIN LATERAL (
                SELECT id FROM {postgres.qualified('team_workspaces')}
                WHERE id=t.team_id FOR UPDATE SKIP LOCKED
            ) w ON TRUE
            WHERE t.source_system=%s AND r.status='interrupted'
              AND t.task_type IN ('team_probe','team_sync','team_reverify','team_join_request','team_join',
                                 'team_member_roles','team_member_leave','team_member_remove')
              AND COALESCE(t.data->>'identity_child','false')<>'true'
              AND (t.team_id IS NULL OR w.id IS NOT NULL)
            ORDER BY t.id
        """, (source_system,))
        return cur.fetchall()
