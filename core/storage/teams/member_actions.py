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


def apply_member_role_receipt(team_id, member_id, *, remote_user_id, role,
                              manager_account_id, manager_revision, workspace_id,
                              checked_at, task_id, run_id, conn=None):
    """只更新已核验成员角色，保持完整同步快照与数量的原有含义。"""
    from core.storage.teams import repository as r

    if role not in {"owner", "admin", "member"}:
        r._error("parameter_invalid", "目标成员角色无效", status=422)
    at = (r.datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
          if isinstance(checked_at, str) else checked_at)
    if at is None or at.tzinfo is None:
        raise ValueError("角色核验时间必须包含时区")
    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        member = r.get_member(team_id, member_id, conn=db, for_update=True)
        if member is None:
            r._error("team_role_change_member_missing", "目标成员不存在", status=404)
        if (team["manager_revision"] != int(manager_revision)
                or team["manager_account_id"] != int(manager_account_id)):
            return member
        if workspace_id != team["workspace_id"]:
            r._error("team_workspace_mismatch", "角色回执工作区不符")
        if member["remote_user_id"] != remote_user_id:
            r._error("team_role_change_target_changed", "远端成员身份发生变化")
        if member["last_verified_at"] is not None and at < member["last_verified_at"]:
            return member
        return r._one(db, f"""
            UPDATE {r.table('team_members')} SET role=%s,last_verified_at=%s,
                last_task_id=%s,last_run_id=%s,execution_status='success',updated_at=now()
            WHERE team_id=%s AND id=%s RETURNING *
        """, (role, at, task_id, run_id, int(team_id), int(member_id)))
