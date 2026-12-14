"""成员操作固定轮次的子任务和远端回执读取。"""

from datetime import datetime
from sqlalchemy import func, literal, select, update
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.domain_commands import all_rows, columns, equal, one
from core.storage.orm.team_entities import TeamExecutionReceipt as Receipt, TeamMember as Member


from psycopg.rows import dict_row

from core.storage.operations import common
from core.storage.teams.read_common import _connection, _rows, _table


def read_member_runs(conn, task_id, round_id, *, task_type):
    return all_rows(conn, select(Task.id.label("task_id"), Task.data["member"]["member_id"].astext.label("member_id"),
        Run.id.label("run_id"), Run.status, Run.result_summary, Run.error_code).join(Run, Run.id == Task.last_run_id).where(
            Task.parent_task_id == int(task_id), equal(Task.task_type, task_type), Task.data["coordinator_run_id"].astext == str(round_id))
        .order_by(Task.id), schema=common._schema_name())


def find_member_leave_receipt(team_id, member_id, *, account_id, remote_user_id, workspace_id, conn=None):
    """恢复时读取精确成员身份的已确认远端退出回执，不依赖当前管理母号。"""
    with _connection(conn) as db:
        rows = all_rows(db, select(*columns(Receipt)).where(Receipt.team_id == int(team_id), equal(Receipt.workspace_id, workspace_id),
            Receipt.kind == "member_leave", Receipt.facts["member_id"].astext == str(member_id), Receipt.facts["actor_account_id"].astext == str(account_id),
            equal(Receipt.facts["remote_user_id"].astext, remote_user_id), Receipt.facts["verified"] == literal(True, type_=JSONB)).order_by(Receipt.id.desc()))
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
        return one(db, update(Member).where(Member.team_id == int(team_id), Member.id == int(member_id)).values(
            role=role, last_verified_at=at, last_task_id=task_id, last_run_id=run_id, execution_status="success", updated_at=func.now())
            .returning(*columns(Member)))
