"""Team 同步批次投影的隔离数据库事实。"""
from psycopg.rows import dict_row

from core.storage import postgres
from core.storage.teams import repository
from core.storage.teams.work_unit import unit
from tests.storage_support.isolation import require_isolated


def set_run_status(run_id, status):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(
            f"UPDATE {postgres.qualified('operation_runs')} SET status=%s WHERE id=%s",
            (status, int(run_id)),
        )


def batch_state(batch_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        return conn.execute(
            f"""SELECT status, queued_count, running_count, success_count, partial_count,
                       failed_count, attention_count, stopped_count, cancelled_count,
                       skipped_count, completed_at, xmin::text AS xmin
                  FROM {postgres.qualified('operation_batches')} WHERE id=%s""",
            (int(batch_id),),
        ).fetchone()


def batch_team_order(batch_id):
    require_isolated()
    with postgres.connect() as conn:
        return [row[0] for row in conn.execute(
            f"""SELECT task.team_id FROM {postgres.qualified('operation_batch_items')} item
                  JOIN {postgres.qualified('operation_tasks')} task ON task.id = item.task_id
                 WHERE item.batch_id = %s ORDER BY item.ordinal""",
            (int(batch_id),),
        )]


def settle_and_observe_batch_locks(batch_ids):
    """在当前事务结束前检查本连接持有的批次锁，不受其他隔离 schema 影响。"""
    require_isolated()
    with repository.transaction() as conn:
        unit(conn).settle_terminal_projections()
        return sorted(row["objid"] for row in conn.execute(
            """SELECT objid FROM pg_locks WHERE pid = pg_backend_pid() AND granted
                 AND locktype = 'advisory' AND objsubid = 1 AND classid = 0 AND objid = ANY(%s::oid[])""",
            ([int(value) for value in batch_ids],),
        ))


def seed_stable_running_batches(item, count):
    """一批同步请求复用同一个运行中任务，且批次统计已经正确。"""
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(
            f"""WITH batches AS (
                INSERT INTO {postgres.qualified('operation_batches')}
                    (batch_uuid, source_system, source_id, batch_type, title, status, requested_count, running_count)
                SELECT 'stable-' || n, 'native_operations', 'stable-' || n, 'team_sync', '批量同步', 'running', 1, 1
                FROM generate_series(1, %s) n RETURNING id
            ) INSERT INTO {postgres.qualified('operation_batch_items')} (batch_id, task_id, run_id, ordinal)
              SELECT id, %s, %s, 1 FROM batches""",
            (count, int(item["task_id"]), int(item["run_id"])),
        )
