"""Team 工作区管理与幂等任务受理。"""
from __future__ import annotations

import hashlib
import json

from core.storage.teams.work_unit import unit
from core.teams import domain
from core.teams.errors import TeamError

# 兼容已有 API、执行模块和离线调用方。
from core.teams.snapshots import (  # noqa: F401
    _account,
    _id,
    _invitation,
    _member,
    _page,
    _plain,
    _preview_join,
    _read,
    _repo,
    _request,
    _targets,
    _task,
    _team,
    _team_or_error,
    get_invitation,
    get_join_request,
    get_probe,
    get_team,
    list_candidates,
    list_invitations,
    list_members,
    list_teams,
    preview_join,
    resolve_candidates,
)


def _enqueue(conn, kind, payload):
    from core.teams.execution import enqueue_operation
    return enqueue_operation(conn, kind, payload)


def _write(path, payload, key, status, action):
    """请求键在同一事务内加锁，重发先复用原回执再检查当前状态。"""
    fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                           separators=(",", ":")).encode()).hexdigest()
    repo = _repo()
    with repo.write_scope() as conn:
        receipt = unit(conn).request_receipt(key, path=path, fingerprint=fingerprint)
        if receipt:
            return receipt["response_json"]
        result = _plain(action(conn))
        unit(conn).save_request_receipt(key, path=path, fingerprint=fingerprint,
                                  response=result, status_code=status)
    from core.operations.task_gateway import notify_dispatch
    notify_dispatch()
    return result


def start_probe(payload, key):
    def action(conn):
        row = unit(conn).create_probe(manager_account_id=int(payload["manager_account_id"]),
                                  target_workspace_id=payload.get("target_workspace_id"),
                                  task_factory=_enqueue)
        return {"probe_id": _id(row["id"]), "status": row["status"],
                "task_id": _id(row.get("task_id")), "run_id": _id(row.get("run_id"))}
    return _write("/api/teams/binding-probes", payload, key, 202, action)


def _action_receipt(team_id, refs, *, reused=False):
    return {"accepted": True, "reused": reused, "team_id": _id(team_id),
            "task_id": _id(refs.get("task_id")), "run_id": _id(refs.get("run_id")),
            "status": refs.get("status") or "queued"}


def create_team(payload, key):
    def action(conn):
        result = unit(conn).bind_team(**{
            name: payload[name] for name in ("manager_account_id", "workspace_id", "probe_id", "probe_revision")
        }, display_name=payload.get("display_name"), planned_member_limit=payload.get("planned_member_limit"),
            task_factory=_enqueue)
        row = result["team"]
        fresh = _team_or_error(row["id"], conn=conn)
        refs = result.get("task") or result.get("sync") or (result.get("outbox") or {}).get("payload") or {}
        return {"team": _team(fresh), "sync": _action_receipt(row["id"], refs)}
    return _write("/api/teams", payload, key, 201, action)


def update_team(team_id, payload, key):
    def action(conn):
        changes = {name: payload[name] for name in ("display_name", "planned_member_limit", "manager_account_id")
                   if name in payload}
        unit(conn).patch_team(team_id, expected_revision=payload["expected_revision"], changes=changes,
                           probe_id=payload.get("probe_id"), probe_revision=payload.get("probe_revision"))
        return {"team": _team(_team_or_error(team_id, conn=conn))}
    return _write(f"/api/teams/{team_id}", payload, key, 200, action)


def delete_team(team_id, payload, key):
    def action(conn):
        unit(conn).delete_team(team_id, expected_revision=payload["expected_revision"])
        return {"team_id": _id(team_id), "deleted": True}
    return _write(f"DELETE /api/teams/{team_id}", payload, key, 200, action)


def _sync(team_id, kind, conn):
    from core.teams.execution import enqueue_team_action
    _team_or_error(team_id, conn=conn, for_update=True)
    refs = enqueue_team_action(conn, kind, int(team_id))
    if kind == "team_sync":
        unit(conn).update_team_observation(
            team_id, latest_sync_task={
                "task_id": _id(refs.get("task_id")), "run_id": _id(refs.get("run_id")),
                "status": refs.get("status") or "queued",
            },
        )
    return _action_receipt(team_id, refs, reused=bool(refs.get("reused")))


def sync_team(team_id, payload, key):
    return _write(f"/api/teams/{team_id}/sync", payload, key, 202,
                  lambda conn: _sync(team_id, "team_sync", conn))


def reverify(team_id, payload, key):
    return _write(f"/api/teams/{team_id}/reverify", payload, key, 202,
                  lambda conn: _sync(team_id, "team_reverify", conn))


def sync_bulk(payload, key):
    def action(conn):
        from core.teams.execution import attach_sync_batch, enqueue_sync_batch
        unique = list(dict.fromkeys(payload["team_ids"]))
        batch = enqueue_sync_batch(conn, unique)
        # 统一按数值主键取得工作区行锁，回执和批次序号仍沿用首次输入顺序。
        existing = {
            team_id for team_id in sorted(unique, key=int)
            if unit(conn).get_team(team_id, for_update=True) is not None
        }
        items = []
        for team_id in unique:
            if team_id not in existing:
                items.append({"team_id": team_id, "task_id": None, "run_id": None,
                              "acceptance_status": "skipped", "execution_status": "none",
                              "reason_code": "team_not_found"})
                continue
            receipt = _sync(team_id, "team_sync", conn)
            items.append({"team_id": team_id, "task_id": receipt["task_id"], "run_id": receipt["run_id"],
                          "acceptance_status": "reused" if receipt["reused"] else "accepted",
                          "execution_status": receipt["status"], "reason_code": None})
        accepted = sum(item["acceptance_status"] != "skipped" for item in items)
        attach_sync_batch(conn, int(batch["batch_id"]), items)
        return {"accepted": True, "batch_id": _id(batch["batch_id"]), "requested_count": len(payload["team_ids"]),
                "unique_count": len(unique), "duplicate_count": len(payload["team_ids"]) - len(unique),
                "reused_count": sum(item["acceptance_status"] == "reused" for item in items),
                "accepted_count": accepted, "skipped_count": len(unique) - accepted,
                "failed_count": 0, "items": items}
    return _write("/api/teams/sync-bulk", payload, key, 202, action)


def change_member_roles(team_id, payload, key):
    """只持久受理固定成员名单，远端角色核验在后台任务执行。"""
    from core.teams.role_changes import enqueue_member_roles
    from core.teams.validation import validate_payload

    payload = validate_payload("member_roles", payload)

    def action(conn):
        refs = enqueue_member_roles(conn, int(team_id), payload, key)
        return _action_receipt(team_id, refs, reused=bool(refs.get("reused")))

    return _write(f"/api/teams/{team_id}/members/roles", payload, key, 202, action)


def leave_members(team_id, payload, key):
    """持久受理固定成员名单，由每位成员自己的账号执行退出。"""
    from core.teams.member_leaves import enqueue_member_leaves
    from core.teams.validation import validate_payload

    payload = validate_payload("member_leave", payload)

    def action(conn):
        refs = enqueue_member_leaves(conn, int(team_id), payload, key)
        return _action_receipt(team_id, refs, reused=bool(refs.get("reused")))

    return _write(f"/api/teams/{team_id}/members/leave", payload, key, 202, action)


def remove_members(team_id, payload, key):
    """持久受理固定名单，由管理母号移除成员，无需目标账号认证。"""
    from core.teams.member_removals import enqueue_member_removals
    from core.teams.validation import validate_payload

    payload = validate_payload("member_remove", payload)

    def action(conn):
        refs = enqueue_member_removals(conn, int(team_id), payload, key)
        return _action_receipt(team_id, refs, reused=bool(refs.get("reused")))

    return _write(f"/api/teams/{team_id}/members/remove", payload, key, 202, action)


def invite_external(team_id, payload, key):
    """仅持久受理外部邮箱；后台由母号发送邀请，对方自行接受。"""
    def action(conn):
        _team_or_error(team_id, conn=conn, for_update=True)
        invitation = unit(conn).prepare_external_invitation(team_id, payload["email"])
        current_capacity = domain.capacity(
            unit(conn).get_capacity(team_id),
            additional_required=0 if invitation["invitation_state"] == "pending"
            or invitation["membership_state"] == "joined" else 1,
            eligible_count=1,
        )
        request = unit(conn).create_join_request(
            team_id, operation="join",
            targets=[{"account_id": None, "email_snapshot": invitation["email_snapshot"],
                      "input_invitation_id": invitation["id"]}],
            requested_count=1, capacity=current_capacity, task_factory=_enqueue,
        )
        return _request(unit(conn).get_join_request(team_id, request["id"]))
    return _write(f"/api/teams/{team_id}/invitations/external", payload, key, 202, action)


def submit_join(team_id, payload, key):
    def action(conn):
        row = _team_or_error(team_id, conn=conn, for_update=True)
        if row.get("purchased_seats") is None and row.get("planned_member_limit") is None:
            raise TeamError("team_limit_required", "请先配置含母号的计划人数上限。")
        targets = _targets(team_id, payload, consume=True, conn=conn)
        unique = list(dict.fromkeys(targets["account_ids"]))
        states = unit(conn).get_account_states(team_id, unique)
        expected = targets["expected_emails"]
        fixed = [{"account_id": account_id,
                  "email_snapshot": expected[account_id] if account_id in expected else
                  (states.get(int(account_id)) or {}).get("email")} for account_id in unique]
        preview = domain.preview(targets["account_ids"], states, unit(conn).get_capacity(team_id), expected)
        request = unit(conn).create_join_request(
            team_id, targets=fixed, requested_count=len(targets["account_ids"]),
            selection_id=targets["selection_id"], selection_revision=targets["selection_revision"],
            capacity=preview["capacity"], task_factory=_enqueue)
        return _request(unit(conn).get_join_request(team_id, request["id"]))
    return _write(f"/api/teams/{team_id}/join", payload, key, 202, action)


def invitation_action(team_id, action, payload, key, invitation_id=None, *, _path=None):
    ids = [invitation_id] if invitation_id is not None else payload["invitation_ids"]
    path = _path or (f"/api/teams/{team_id}/invitations/{invitation_id}/{action}" if invitation_id else
                     f"/api/teams/{team_id}/invitations/{action}-bulk")
    def accept(conn):
        _team_or_error(team_id, conn=conn, for_update=True)
        targets = []
        seen_accounts = set()
        for value in dict.fromkeys(ids):
            row = unit(conn).get_invitation(team_id, value)
            if invitation_id is not None and row is None:
                raise TeamError("invitation_not_found", "邀请不存在。", status=404)
            account_id = row.get("account_id") if row else None
            if account_id is not None and account_id in seen_accounts:
                continue
            if account_id is not None:
                seen_accounts.add(account_id)
            targets.append({"account_id": account_id, "email_snapshot": row.get("email_snapshot") if row else None,
                            "input_invitation_id": value})
        current_capacity = domain.capacity(unit(conn).get_capacity(team_id),
                                           additional_required=None, eligible_count=len(targets))
        request = unit(conn).create_join_request(team_id, operation=action, targets=targets,
                                             requested_count=len(ids), capacity=current_capacity,
                                             task_factory=_enqueue)
        return _request(unit(conn).get_join_request(team_id, request["id"]))
    return _write(path, payload, key, 202, accept)


def retry_task(task, key):
    data = task.get("data") or {}
    team_id = task.get("team_id") or data.get("team_id")
    invitation_id = data.get("invitation_id")
    if team_id is None or invitation_id is None:
        raise TeamError("parameter_invalid", "任务没有可重跑的加入目标。", status=422)
    return invitation_action(_id(team_id), "retry", {}, key, invitation_id=_id(invitation_id),
                             _path=f"/api/operations/{task['id']}/retry")
