"""Team 固定名单请求、项目状态和执行计数。"""
from __future__ import annotations

import json
from sqlalchemy import and_, func, insert, literal, or_, select, update
from core.storage.orm.domain_commands import all_rows, columns, execute, json_value, one
from core.storage.orm.team_entities import TeamJoinRequest as Request, TeamJoinItem as Item
from core.storage.orm.operation_bulk_models import OperationSelection



def _counts(db, request):
    from core.storage.teams import repository as r

    categories = {"pending_count": Item.acceptance_status == "pending",
                  "accepted_count": Item.acceptance_status.in_(("accepted", "reused")),
                  "reused_count": Item.acceptance_status == "reused",
                  "skipped_count": Item.acceptance_status == "skipped",
                  "failed_count": Item.acceptance_status == "failed"}
    counts = one(db, select(*(func.count().filter(condition).label(name) for name, condition in categories.items()))
                 .select_from(Item).where(Item.request_id == request["id"]))
    return {**{name: request[name] for name in ("requested_count", "unique_count", "duplicate_count")}, **counts}


def create_join_request(team_id, *, operation="join", targets, requested_count=None, selection_id=None,
                        selection_revision=None, task_id=None, run_id=None, batch_id=None, capacity=None,
                        task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        if operation == "join" and team["purchased_seats"] is None and team["planned_member_limit"] is None:
            r._error("team_limit_required", "缺人数上限")
        unique, seen = [], set()
        for target in targets:
            identity = ("account", str(target.get("account_id"))) if target.get("account_id") else (
                "invitation", str(target.get("input_invitation_id")))
            if identity not in seen:
                seen.add(identity)
                unique.append(dict(target))
        requested = int(requested_count if requested_count is not None else len(targets))
        if requested < len(unique):
            raise ValueError("原始数量小于去重数量")
        if selection_id is not None:
            r.records.advisory_xact_lock(db, f"team-selection:{r.postgres.schema_name()}:{int(selection_id)}")
            old = one(db, select(Request.id).where(Request.selection_id == int(selection_id)))
            if old:
                r._error("selection_consumed", "名单已使用", existing_join_request_id=str(old["id"]))
        row = one(db, insert(Request).values(team_id=int(team_id), operation=operation,
            selection_id=int(selection_id) if selection_id is not None else None,
            selection_revision=selection_revision, requested_count=requested, unique_count=len(unique),
            duplicate_count=requested - len(unique), task_id=task_id, run_id=run_id, batch_id=batch_id,
            capacity=json.loads(r._json(capacity or {}))).returning(*columns(Request)))
        if unique:
            execute(db, insert(Item).execution_options(render_nulls=True), [dict(request_id=row["id"], ordinal=ordinal,
                account_id=int(target["account_id"]) if target.get("account_id") else None,
                email_snapshot=target.get("email_snapshot"), input_invitation_id=target.get("input_invitation_id"))
                for ordinal, target in enumerate(unique)])
        if selection_id is not None:
            from core.storage.operations import bulk_common
            qualified_selection = bulk_common.table("operation_selections")
            selection_table = r._one(db, "SELECT to_regclass(%s) AS name", (qualified_selection,))
            if selection_table["name"]:
                execute(db, update(OperationSelection).where(OperationSelection.id == int(selection_id)).values(status="consumed", updated_at=func.now()),
                        schema=bulk_common.store._schema_name())
        refs, _ = r._task_and_outbox(
            db, "team_join_request", "join_request", row["id"],
            {"team_id": int(team_id), "request_id": row["id"], "manager_account_id": team["manager_account_id"],
             "manager_revision": team["manager_revision"], "operation": operation},
            task_factory=task_factory,
        )
        if refs:
            row = update_join_request(team_id, row["id"], changes={
                "task_id": refs.get("task_id"), "run_id": refs.get("run_id"), "batch_id": refs.get("batch_id"),
            }, conn=db)
        row["counts"] = _counts(db, row)
        return row


def get_join_request(team_id, request_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        row = one(db, select(*columns(Request)).where(Request.team_id == int(team_id), Request.id == int(request_id)))
        if row:
            row["counts"] = _counts(db, row)
        return row


def create_retry_join_request(team_id, request_id, *, task_factory=None, conn=None):
    """集合复制原固定名单，新请求重新受理，保留原请求与逐项回执。"""
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        original = one(db, select(*columns(Request)).where(
            Request.team_id == int(team_id), Request.id == int(request_id)).with_for_update(read=True))
        if original is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        copied = one(db, insert(Request).from_select(
            ("team_id", "operation", "requested_count", "unique_count", "duplicate_count", "capacity"),
            select(Request.team_id, literal("retry"), Request.requested_count, Request.unique_count,
                   Request.duplicate_count, Request.capacity).where(Request.id == int(request_id)),
        ).returning(*columns(Request)))
        execute(db, insert(Item).from_select(
            ("request_id", "ordinal", "account_id", "email_snapshot", "input_invitation_id"),
            select(literal(copied["id"]), Item.ordinal, Item.account_id, Item.email_snapshot,
                   func.coalesce(Item.invitation_id, Item.input_invitation_id)).where(
                       Item.request_id == int(request_id)).order_by(Item.ordinal)))
        refs, _ = r._task_and_outbox(db, "team_join_request", "join_request", copied["id"],
            {"team_id": int(team_id), "request_id": copied["id"], "manager_account_id": team["manager_account_id"],
             "manager_revision": team["manager_revision"], "operation": "retry"},
            task_factory=task_factory)
        if refs:
            copied = update_join_request(team_id, copied["id"], changes={
                "task_id": refs.get("task_id"), "run_id": refs.get("run_id"), "batch_id": refs.get("batch_id"),
            }, conn=db)
        copied["counts"] = _counts(db, copied)
        return copied


def update_join_request(team_id, request_id, *, changes, conn=None):
    from core.storage.teams import repository as r

    allowed = {"task_id", "run_id", "batch_id", "status", "waiting_reason_code", "capacity"}
    if set(changes) - allowed:
        raise ValueError("加入请求更新包含未授权字段")
    with r._write_connection(conn) as db:
        if not changes:
            return get_join_request(team_id, request_id, conn=db)
        values = dict(changes)
        if "capacity" in values:
            values["capacity"] = json_value(json.loads(r._json(values["capacity"])))
        return one(db, update(Request).where(Request.team_id == int(team_id), Request.id == int(request_id)).values(
            **values, updated_at=func.now()).returning(*columns(Request)))


def list_join_items(team_id, request_id, query=None, *, conn=None):
    from core.storage.teams import repository as r

    query = query or {}
    with r._connection(conn) as db:
        request = get_join_request(team_id, request_id, conn=db)
        if request is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        conditions = [Item.request_id == int(request_id)]
        for field in ("acceptance_status", "execution_status", "reason_code"):
            if query.get(field) is not None:
                conditions.append(getattr(Item, field) == query[field])
        total = one(db, select(func.count().label("count")).select_from(Item).where(*conditions))["count"]
        page, size = int(query.get("page", 1)), int(query.get("page_size", 20))
        items = all_rows(db, select(*columns(Item)).where(*conditions).order_by(Item.ordinal).limit(size).offset((page-1)*size))
        return {"request": request, "items": items, "total": total, "page": page, "page_size": size,
                "revision": f"{request_id}:{request['updated_at'].isoformat()}:{request['counts']}"}


def get_pending_join_items(request_id, *, limit=100, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        return all_rows(db, select(*columns(Item)).where(
            Item.request_id == int(request_id), Item.acceptance_status == "pending").order_by(Item.ordinal).limit(int(limit)))


def mark_join_item(team_id, request_id, ordinal, *, changes, conn=None):
    from core.storage.teams import repository as r

    allowed = {"account_id", "invitation_id", "acceptance_status", "task_id", "run_id",
               "execution_status", "reason_code", "message"}
    if set(changes) - allowed:
        raise ValueError("受理项目更新包含未授权字段")
    with r._write_connection(conn) as db:
        if get_join_request(team_id, request_id, conn=db) is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        conditions = (Item.request_id == int(request_id), Item.ordinal == int(ordinal))
        if not changes:
            return one(db, select(*columns(Item)).where(*conditions))
        row = one(db, update(Item).where(*conditions).values(**changes, updated_at=func.now()).returning(*columns(Item)))
        execute(db, update(Request).where(Request.id == int(request_id)).values(updated_at=func.now()))
        return row


def summarize_join_execution(team_id, request_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        if get_join_request(team_id, request_id, conn=db) is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        accepted = Item.acceptance_status.in_(("accepted", "reused"))
        categories = {
            "pending_count": Item.acceptance_status == "pending",
            "active_count": and_(accepted, Item.execution_status.in_(("none", "queued", "running", "waiting", "cancelling", "settling", "stopping"))),
            "success_count": and_(accepted, Item.execution_status == "success"),
            "failed_count": or_(Item.acceptance_status == "failed", and_(accepted, Item.execution_status.in_(
                ("partial_success", "failed", "stopped", "cancelled", "interrupted", "deactivated", "unsupported")))),
            "skipped_count": Item.acceptance_status == "skipped",
        }
        return one(db, select(*(func.count().filter(condition).label(name) for name, condition in categories.items()))
                   .select_from(Item).where(Item.request_id == int(request_id)))
