"""Team 固定名单受理和仓储兼容入口。"""
from __future__ import annotations

from sqlalchemy import func, insert, select, update
from core.storage.orm.domain_commands import columns, one
from core.storage.orm.team_entities import TeamJoinItem as Item, TeamJoinRequest as Request, TeamInvitation as Invitation


from core.storage.teams.join_invitations import (
    _find_intent,
    _invitation,
    _occupancy_sql as _occupancy_sql,
    evaluate_capacity as evaluate_capacity,
    get_capacity,
    prepare_external_invitation as prepare_external_invitation,
    reserve_capacity as reserve_capacity,
    start_invitation_execution as start_invitation_execution,
    update_invitation,
)
from core.storage.teams.join_members import (
    _account_by_email,
    _apply_member as _apply_member,
    _clear_archive_on_first_membership as _clear_archive_on_first_membership,
    _member_key as _member_key,
    _refresh_known_counts as _refresh_known_counts,
    _release_departed_ownership as _release_departed_ownership,
    _settle_confirmed_member_departure as _settle_confirmed_member_departure,
    _timestamp as _timestamp,
)
from core.storage.teams.join_receipts import (
    apply_member_leave_receipt as apply_member_leave_receipt,
    save_execution_receipt as save_execution_receipt,
)
from core.storage.teams.join_requests import (
    _counts as _counts,
    create_join_request as create_join_request,
    create_retry_join_request as create_retry_join_request,
    get_join_request,
    get_pending_join_items,
    list_join_items as list_join_items,
    mark_join_item,
    summarize_join_execution as summarize_join_execution,
    update_join_request as update_join_request,
)
from core.storage.teams.join_snapshots import (
    _release_confirmed_absent as _release_confirmed_absent,
    _release_external_departed_members as _release_external_departed_members,
    apply_sync_snapshot as apply_sync_snapshot,
)
from core.teams.domain import classify


def accept_join_item(team_id, request_id, ordinal, *, task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        request = get_join_request(team_id, request_id, conn=db)
        if request is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        _lock_request_execution(db, request)
        item = one(db, select(*columns(Item)).where(Item.request_id == int(request_id), Item.ordinal == int(ordinal)).with_for_update())
        if item is None or item["acceptance_status"] != "pending":
            return item
        supplied = None
        invite_only = False
        if item.get("input_invitation_id") is not None:
            supplied = one(db, select(*columns(Invitation)).where(Invitation.team_id == int(team_id), Invitation.id == item["input_invitation_id"]))
            if supplied is None:
                return mark_join_item(team_id, request_id, ordinal, changes={
                    "acceptance_status": "skipped", "reason_code": "invitation_not_found",
                    "message": "邀请不存在或不属于此Team"}, conn=db)
            invite_only = bool(supplied["invite_only"])
        account_id = None if invite_only else item["account_id"]
        if account_id is not None:
            r._lock_account(db, account_id)
        team = r._require_team(db, team_id, lock=True)
        if supplied is not None:
            # 初读只决定账号锁；在 Team→邀请锁内重读并发受理后的执行引用。
            supplied = _invitation(db, team_id, supplied["id"], lock=True)
            invite_only = bool(supplied["invite_only"])
            resolved_account_id = (None if invite_only else
                                   supplied["account_id"] or _account_by_email(db, supplied["email_snapshot"]))
            if ((not invite_only and item["account_id"] != resolved_account_id) or
                (item["email_snapshot"] or "").strip().casefold() !=
                (supplied["email_snapshot"] or "").strip().casefold()):
                return mark_join_item(team_id, request_id, ordinal, changes={
                    "acceptance_status": "skipped", "reason_code": "account_identity_changed",
                    "message": "账号身份变化"}, conn=db)
        account_id = None if invite_only else item["account_id"]
        if invite_only:
            state, intent = None, supplied
        else:
            states = r.get_account_states(team_id, [account_id] if account_id else [], conn=db)
            state = states.get(account_id)
            category, reason = classify(state, item.get("email_snapshot"))
            # 已加入但本地保存未完成的目标，只补保存，不伪造第二次远端加入。
            save_pending = bool(supplied and supplied["membership_state"] == "joined" and not supplied["local_saved"])
            if category in {"unavailable", "another_team", "already_member", "missing_auth"} and not (
                category == "already_member" and save_pending
            ):
                return mark_join_item(team_id, request_id, ordinal, changes={
                    "account_id": account_id, "invitation_id": supplied["id"] if supplied else None,
                    "acceptance_status": "skipped", "reason_code": reason, "message": reason,
                }, conn=db)
            intent = supplied or _find_intent(db, team_id, account_id=account_id, email=state["email"])
            invite_only = bool(intent and intent["invite_only"])
            if invite_only:
                account_id = None
            elif not r._claim_ownership(db, account_id, team_id, kind="intent"):
                return mark_join_item(team_id, request_id, ordinal, changes={
                    "acceptance_status": "skipped", "reason_code": "already_in_another_team",
                    "message": "已属其他Team"}, conn=db)
        if intent and intent["account_id"] is None and not invite_only:
            intent = one(db, update(Invitation).where(Invitation.team_id == int(team_id), Invitation.id == intent["id"],
                Invitation.account_id.is_(None)).values(account_id=int(account_id), updated_at=func.now()).returning(*columns(Invitation)))
        if intent and intent["execution_status"] in r.ACTIVE_STATUSES:
            return mark_join_item(team_id, request_id, ordinal, changes={
                "account_id": account_id, "invitation_id": intent["id"], "acceptance_status": "reused",
                "task_id": intent["last_task_id"], "run_id": intent["last_run_id"],
                "execution_status": intent["execution_status"], "reason_code": None,
            }, conn=db)
        if intent is None:
            intent = one(db, insert(Invitation).values(team_id=int(team_id), target_key=f"account:{account_id}", account_id=account_id,
                email_snapshot=item["email_snapshot"] or state["email"], execution_status="queued", manager_revision=team["manager_revision"])
                .returning(*columns(Invitation)))
        if not invite_only:
            r._claim_ownership(db, account_id, team_id, kind="intent", invitation_id=intent["id"])
        capacity = get_capacity(team_id, conn=db)
        waiting = "waiting_sync" if capacity["occupied_count"] is None else None
        if waiting is None and not intent["seat_reserved"] and intent["invitation_state"] != "pending":
            limit = capacity["effective_limit"]
            if limit is None or capacity["occupied_count"] >= limit:
                waiting = "waiting_capacity"
        refs, _ = r._task_and_outbox(db, "team_join_target", "invitation", intent["id"],
            {"team_id": int(team_id), "request_id": int(request_id), "invitation_id": intent["id"],
             "account_id": account_id, "manager_account_id": team["manager_account_id"],
             "invite_only": invite_only,
             "manager_revision": team["manager_revision"], "parent_task_id": request["task_id"],
             "parent_run_id": request["run_id"], "operation": request["operation"],
             "request_key": f"team-join-item:{request_id}:{ordinal}"},
            task_factory=task_factory)
        intent = update_invitation(team_id, intent["id"], changes={
            "active": True, "execution_status": "waiting" if waiting else "queued",
            "waiting_reason_code": waiting, "last_task_id": refs.get("task_id"),
            "last_run_id": refs.get("run_id"), "manager_revision": team["manager_revision"],
            "reason_code": None, "error_message": None,
        }, conn=db)
        return mark_join_item(team_id, request_id, ordinal, changes={
            "account_id": account_id, "invitation_id": intent["id"], "acceptance_status": "accepted",
            "task_id": refs.get("task_id"), "run_id": refs.get("run_id"),
            "execution_status": intent["execution_status"], "reason_code": None,
        }, conn=db)


def _lock_request_execution(db, request):
    """先锁集合父链，再取业务锁，与停止请求和子任务入队保持相同顺序。"""
    from core.storage.teams import repository as r

    if request.get("task_id") is None:
        return
    from core.storage.operations.common import _table as operation_table
    parents = r._all(db, f"""
        WITH RECURSIVE parents AS (
          SELECT id,parent_task_id,last_run_id FROM {operation_table('operation_tasks')} WHERE id=%s
          UNION ALL
          SELECT t.id,t.parent_task_id,t.last_run_id FROM {operation_table('operation_tasks')} t
          JOIN parents ON t.id=parents.parent_task_id
        ) SELECT run.id,run.status,run.cancel_requested_at FROM {operation_table('operation_runs')} run
          WHERE run.id IN (SELECT last_run_id FROM parents) ORDER BY run.id FOR UPDATE
    """, (request["task_id"],))
    if any(row["cancel_requested_at"] is not None or row["status"] in {"cancelled", "stopped"} for row in parents):
        from core.operations.runtime import OperationCancelled
        raise OperationCancelled("Team 集合父任务已停止，目标未继续受理")


def accept_join_window(request_id, *, limit=100, task_factory=None):
    from core.storage.teams import repository as r

    with r._connection() as db:
        request = one(db, select(Request.team_id).where(Request.id == int(request_id)))
        if request is None:
            return []
        items = get_pending_join_items(request_id, limit=limit, conn=db)
    return [accept_join_item(request["team_id"], request_id, item["ordinal"], task_factory=task_factory)
            for item in items]
