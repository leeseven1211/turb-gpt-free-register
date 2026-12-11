"""成员操作固定轮次的子任务读取。"""

from psycopg.rows import dict_row

from core.storage.operations import common


def read_member_runs(conn, task_id, round_id, *, task_type):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT t.id AS task_id,t.data->'member'->>'member_id' AS member_id,"
            f"r.id AS run_id,r.status,r.result_summary,r.error_code "
            f"FROM {common._table('operation_tasks')} t "
            f"JOIN {common._table('operation_runs')} r ON r.id=t.last_run_id "
            "WHERE t.parent_task_id=%s AND t.task_type=%s "
            "AND t.data->>'coordinator_run_id'=%s ORDER BY t.id",
            (int(task_id), task_type, str(round_id)),
        )
        return cur.fetchall()
