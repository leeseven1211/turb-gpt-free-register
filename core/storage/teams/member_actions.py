"""成员操作固定轮次的子任务和远端回执读取。"""

from datetime import datetime

from psycopg.rows import dict_row

from core.storage.operations import common
from core.storage.teams.read_common import _connection, _rows, _table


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


def find_member_leave_receipt(team_id, member_id, *, account_id, remote_user_id, workspace_id, conn=None):
    """恢复时读取精确成员身份的已确认远端退出回执，不依赖当前管理母号。"""
    with _connection(conn) as db:
        rows = _rows(db, f"""
            SELECT * FROM {_table('team_execution_receipts')}
            WHERE team_id=%s AND workspace_id=%s AND kind='member_leave'
              AND facts->>'member_id'=%s AND facts->>'actor_account_id'=%s
              AND facts->>'remote_user_id'=%s AND facts->'verified'='true'::jsonb
            ORDER BY id DESC
        """, (int(team_id), workspace_id, str(member_id), str(account_id), remote_user_id))
        for row in rows:
            try:
                checked = datetime.fromisoformat(str(row["facts"].get("checked_at")).replace("Z", "+00:00"))
            except ValueError:
                continue
            if checked.tzinfo is not None:
                return row
        return None
