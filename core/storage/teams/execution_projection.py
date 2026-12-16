"""Team 业务执行投影与中断任务的集合操作。"""
from __future__ import annotations

from psycopg.rows import dict_row
from sqlalchemy import case, func, or_, select, true, update

from core.storage.orm.domain_commands import equal
from core.storage.orm.domain_entities import TeamBindingProbe as Probe
from core.storage.orm.team_entities import TeamInvitation as Invitation, TeamMember as Member
from core.storage.orm.team_entities import TeamWorkspace as Workspace, TeamJoinRequest as Request
from core.storage.orm.cleanbiz_operations import Run, Task, Batch, BatchItem, rows, execute

_ACTIVE = ("queued", "running", "waiting", "cancelling", "settling", "stopping")


def lock_finished_invitation_runs(conn):
    return rows(conn, select(Invitation.team_id, Invitation.id, Invitation.execution_status.label("old_status"),
        Run.status, Run.error_code, Run.error_message).join(Run, Run.id == Invitation.last_run_id)
        .join(Workspace, Workspace.id == Invitation.team_id)
        .where(Invitation.execution_status.in_(("none", *_ACTIVE)), Run.status.not_in(_ACTIVE))
        .order_by(Invitation.team_id, Invitation.id).with_for_update(of=Workspace, skip_locked=True))


def _changed_sync_batch_ids(conn):
    """复用批次跟随精确 Run。先排除统计一致的批次，再取本轮前 100 个。"""
    groups = {
        Batch.queued_count: ("queued",),
        Batch.running_count: ("running", "stopping", "cancelling", "settling", "waiting"),
        Batch.success_count: ("success",),
        Batch.partial_count: ("partial_success",),
        Batch.failed_count: ("failed", "deactivated", "unsupported"),
        Batch.attention_count: ("attention_required", "interrupted", "request_unknown", "manual_reconcile"),
        Batch.stopped_count: ("stopped",),
        Batch.cancelled_count: ("cancelled",),
    }
    counts = {field: func.count().filter(Run.status.in_(states)) for field, states in groups.items()}
    # 仅检查活动批次；终态细分与实际写入仍由通用批次刷新统一完成。
    terminal = tuple(state for states in groups.values() for state in states if state not in _ACTIVE)
    active_status = case(
        (counts[Batch.running_count] > 0, "running"),
        (counts[Batch.queued_count] > 0, "queued"),
        (or_(Batch.skipped_count > 0, func.bool_or(Run.status.in_(terminal))), None),
        else_="queued",
    )
    statement = (select(Batch.id)
        .join(BatchItem, BatchItem.batch_id == Batch.id)
        .join(Run, Run.id == BatchItem.run_id)
        .where(Batch.batch_type == "team_sync", Batch.status.in_(("queued", "running")))
        .group_by(Batch.id)
        .having(or_(Batch.status.is_distinct_from(active_status), Batch.completed_at.is_not(None),
                    *(field.is_distinct_from(total) for field, total in counts.items())))
        .order_by(Batch.id).limit(100))
    return [int(row["id"]) for row in rows(conn, statement)]


def settle_terminal_projections(conn):
    probe_status = case((Run.status.in_(("success", "failed", "cancelled", "interrupted")), Run.status), else_="interrupted")
    changed = execute(conn, update(Probe).where(Run.id == Probe.run_id, Probe.status.in_(("queued", "running")),
        Run.status.not_in(_ACTIVE)).values(status=probe_status, stage="complete", updated_at=func.now()))
    request_status = case((Run.status.in_(("success", "partial_success", "failed", "stopped", "cancelled", "interrupted")),
        Run.status), else_="failed")
    changed += execute(conn, update(Request).where(Run.id == Request.run_id,
        Request.status.in_(("preparing", "queued", "running", "waiting")), Run.status.not_in(_ACTIVE))
        .values(status=request_status, waiting_reason_code=None, updated_at=func.now()))
    member_status = case((Run.status == "attention_required", "failed"), else_=Run.status)
    changed += execute(conn, update(Member).where(Run.id == Member.last_run_id,
        Run.status.in_(("success", "partial_success", "failed", "stopped", "cancelled", "interrupted",
            "deactivated", "unsupported", "attention_required")), Member.execution_status.is_distinct_from(member_status))
        .values(execution_status=member_status))
    batch_ids = _changed_sync_batch_ids(conn)
    if batch_ids:
        from core.storage.operations import projection
        with conn.cursor(row_factory=dict_row) as cur:
            projection._refresh_batches(cur, batch_ids)
    return changed


def lock_interrupted_tasks(conn, source_system):
    # generic recovery 已先把失去 worker 的 Run 终态化；新 Run 会重新核对远端。
    # 投影更新已持有子表写锁，竞争中的 Team 留给下轮处理。
    workspace = select(Workspace.id).where(Workspace.id == Task.team_id).correlate(Task)
    workspace = workspace.with_for_update(skip_locked=True).lateral("w")
    return rows(conn, select(Task.id, Task.task_type, Task.team_id, Task.data,
        Run.id.label("run_id"), Run.data.label("run_data")).join(Run, Run.id == Task.last_run_id)
        .outerjoin(workspace, true()).where(equal(Task.source_system, source_system), Run.status == "interrupted",
            Task.task_type.in_(("team_probe", "team_sync", "team_reverify", "team_join_request", "team_join",
                "team_member_roles", "team_member_leave", "team_member_remove")),
            func.coalesce(Task.data["identity_child"].astext, "false") != "true",
            or_(Task.team_id.is_(None), workspace.c.id.is_not(None))).order_by(Task.id))
