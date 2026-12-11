"""Team 固定名单请求、项目状态和执行计数。"""
from __future__ import annotations


def _counts(db, request):
    from core.storage.teams import repository as r

    counts = r._one(db, f"""
        SELECT count(*) FILTER (WHERE acceptance_status='pending') AS pending_count,
          count(*) FILTER (WHERE acceptance_status IN ('accepted','reused')) AS accepted_count,
          count(*) FILTER (WHERE acceptance_status='reused') AS reused_count,
          count(*) FILTER (WHERE acceptance_status='skipped') AS skipped_count,
          count(*) FILTER (WHERE acceptance_status='failed') AS failed_count
        FROM {r.table('team_join_request_items')} WHERE request_id=%s
    """, (request["id"],))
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
            old = r._one(db, f"SELECT id FROM {r.table('team_join_requests')} WHERE selection_id=%s", (int(selection_id),))
            if old:
                r._error("selection_consumed", "名单已使用", existing_join_request_id=str(old["id"]))
        row = r._one(db, f"""
            INSERT INTO {r.table('team_join_requests')} (team_id,operation,selection_id,selection_revision,
              requested_count,unique_count,duplicate_count,task_id,run_id,batch_id,capacity)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb) RETURNING *
        """, (int(team_id), operation, int(selection_id) if selection_id is not None else None,
              selection_revision, requested, len(unique), requested - len(unique), task_id, run_id, batch_id,
              r._json(capacity or {})))
        if unique:
            with db.cursor() as cur:
                cur.executemany(f"""
                    INSERT INTO {r.table('team_join_request_items')}
                      (request_id,ordinal,account_id,email_snapshot,input_invitation_id)
                    VALUES (%s,%s,%s,%s,%s)
                """, [(row["id"], ordinal, int(target["account_id"]) if target.get("account_id") else None,
                       target.get("email_snapshot"), target.get("input_invitation_id"))
                      for ordinal, target in enumerate(unique)])
        if selection_id is not None:
            from core.storage.operations import bulk_common
            qualified_selection = bulk_common.table("operation_selections")
            selection_table = r._one(db, "SELECT to_regclass(%s) AS name", (qualified_selection,))
            if selection_table["name"]:
                with db.cursor() as cur:
                    cur.execute(f"UPDATE {qualified_selection} SET status='consumed',updated_at=now() WHERE id=%s",
                                (int(selection_id),))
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
        row = r._one(db, f"SELECT * FROM {r.table('team_join_requests')} WHERE team_id=%s AND id=%s",
                     (int(team_id), int(request_id)))
        if row:
            row["counts"] = _counts(db, row)
        return row


def create_retry_join_request(team_id, request_id, *, task_factory=None, conn=None):
    """集合复制原固定名单，新请求重新受理，保留原请求与逐项回执。"""
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        original = r._one(db, f"SELECT * FROM {r.table('team_join_requests')} "
                          "WHERE team_id=%s AND id=%s FOR SHARE", (int(team_id), int(request_id)))
        if original is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        copied = r._one(db, f"""
            INSERT INTO {r.table('team_join_requests')}
              (team_id,operation,requested_count,unique_count,duplicate_count,capacity)
            SELECT team_id,'retry',requested_count,unique_count,duplicate_count,capacity
            FROM {r.table('team_join_requests')} WHERE id=%s RETURNING *
        """, (int(request_id),))
        with db.cursor() as cur:
            cur.execute(f"""
                INSERT INTO {r.table('team_join_request_items')}
                  (request_id,ordinal,account_id,email_snapshot,input_invitation_id)
                SELECT %s,ordinal,account_id,email_snapshot,
                  COALESCE(invitation_id,input_invitation_id)
                FROM {r.table('team_join_request_items')} WHERE request_id=%s ORDER BY ordinal
            """, (copied["id"], int(request_id)))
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
        assignments, values = [], []
        for key, value in changes.items():
            assignments.append(f"{key}=%s" + ("::jsonb" if key == "capacity" else ""))
            values.append(r._json(value) if key == "capacity" else value)
        if not assignments:
            return get_join_request(team_id, request_id, conn=db)
        return r._one(db, f"UPDATE {r.table('team_join_requests')} SET {','.join(assignments)},updated_at=now() "
                      "WHERE team_id=%s AND id=%s RETURNING *", (*values, int(team_id), int(request_id)))


def list_join_items(team_id, request_id, query=None, *, conn=None):
    from core.storage.teams import repository as r

    query = query or {}
    with r._connection(conn) as db:
        request = get_join_request(team_id, request_id, conn=db)
        if request is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        where, values = ["request_id=%s"], [int(request_id)]
        for field in ("acceptance_status", "execution_status", "reason_code"):
            if query.get(field) is not None:
                where.append(f"{field}=%s")
                values.append(query[field])
        predicate = " AND ".join(where)
        total = r._one(db, f"SELECT count(*) AS count FROM {r.table('team_join_request_items')} WHERE {predicate}",
                       values)["count"]
        page, size = int(query.get("page", 1)), int(query.get("page_size", 20))
        items = r._all(db, f"SELECT * FROM {r.table('team_join_request_items')} WHERE {predicate} "
                      "ORDER BY ordinal LIMIT %s OFFSET %s", (*values, size, (page-1)*size))
        return {"request": request, "items": items, "total": total, "page": page, "page_size": size,
                "revision": f"{request_id}:{request['updated_at'].isoformat()}:{request['counts']}"}


def get_pending_join_items(request_id, *, limit=100, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        return r._all(db, f"SELECT * FROM {r.table('team_join_request_items')} "
                      "WHERE request_id=%s AND acceptance_status='pending' ORDER BY ordinal LIMIT %s",
                      (int(request_id), int(limit)))


def mark_join_item(team_id, request_id, ordinal, *, changes, conn=None):
    from core.storage.teams import repository as r

    allowed = {"account_id", "invitation_id", "acceptance_status", "task_id", "run_id",
               "execution_status", "reason_code", "message"}
    if set(changes) - allowed:
        raise ValueError("受理项目更新包含未授权字段")
    with r._write_connection(conn) as db:
        if get_join_request(team_id, request_id, conn=db) is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        assignments, values = [], []
        for key, value in changes.items():
            assignments.append(f"{key}=%s")
            values.append(value)
        if not assignments:
            return r._one(db, f"SELECT * FROM {r.table('team_join_request_items')} WHERE request_id=%s AND ordinal=%s",
                          (int(request_id), int(ordinal)))
        row = r._one(db, f"UPDATE {r.table('team_join_request_items')} SET {','.join(assignments)},updated_at=now() "
                     "WHERE request_id=%s AND ordinal=%s RETURNING *", (*values, int(request_id), int(ordinal)))
        with db.cursor() as cur:
            cur.execute(f"UPDATE {r.table('team_join_requests')} SET updated_at=now() WHERE id=%s", (int(request_id),))
        return row


def summarize_join_execution(team_id, request_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        if get_join_request(team_id, request_id, conn=db) is None:
            r._error("join_request_not_found", "加入请求不存在", status=404)
        return r._one(db, f"""
            SELECT count(*) FILTER (WHERE acceptance_status='pending') AS pending_count,
              count(*) FILTER (WHERE acceptance_status IN ('accepted','reused')
                AND execution_status IN ('none','queued','running','waiting','cancelling','settling','stopping')) AS active_count,
              count(*) FILTER (WHERE acceptance_status IN ('accepted','reused')
                AND execution_status='success') AS success_count,
              count(*) FILTER (WHERE acceptance_status='failed' OR
                (acceptance_status IN ('accepted','reused') AND execution_status IN
                  ('partial_success','failed','stopped','cancelled','interrupted','deactivated','unsupported'))) AS failed_count,
              count(*) FILTER (WHERE acceptance_status='skipped') AS skipped_count
            FROM {r.table('team_join_request_items')} WHERE request_id=%s
        """, (int(request_id),))
