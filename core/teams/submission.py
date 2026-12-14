"""Team 持久任务和同步批次的受理。"""
from __future__ import annotations

import uuid
from collections.abc import Mapping

from core.operations import task_gateway as gateway
from core.storage.teams import execution_tasks as task_storage
from core.teams.errors import TeamError
from core.teams import execution_common


def enqueue_operation(conn, kind: str, payload: Mapping) -> dict:
    """供 HTTP 仓储的 task_factory 在同一事务保存 Task/Run。

    outbox 重投使用同一 source_id；业务事务提交后统一 dispatcher 才能读取。
    """
    from core.storage import records

    data = dict(payload)
    if data.get("parent_task_id"):
        if conn is None:
            with execution_common._store().transaction() as db:
                return enqueue_operation(db, kind, payload)
        execution_common._lock_parent_chain(conn, int(data["parent_task_id"]))
    name = {"team_join_target": "team_join", "team_permission_verify": "team_reverify"}.get(kind, kind)
    if name not in execution_common.TASK_TYPES:
        raise TeamError("parameter_invalid", "不支持的 Team 任务类型", status=422)
    team_id = int(data["team_id"]) if data.get("team_id") else None
    team = execution_common._team(team_id, conn=conn) if team_id else {}
    account_id = None
    if (name == "team_invite" or (name in {"team_probe", "team_sync", "team_reverify", "team_member_roles"}
                                 and data.get("identity_child") is True)
            or (name == "team_member_remove" and data.get("identity_child") is True
                and not data.get("preflight_error") and not data.get("local_reconcile_only"))):
        account_id = data.get("manager_account_id") or team.get("manager_account_id")
    elif name == "team_accept" or (name == "team_member_leave"
                                   and data.get("identity_child") is True
                                   and not data.get("preflight_error") and not data.get("local_reconcile_only")):
        account_id = data.get("account_id")
    account_id = int(account_id) if account_id else None
    account = records.get_row(records.ACCOUNTS, account_id, conn=conn) if account_id else {}
    if account_id and not account:
        raise TeamError("account_not_found", "账号不存在", status=404)
    identity = next((data.get(key) for key in
                     ("probe_id", "request_id", "join_request_id", "invitation_id", "team_id")
                     if data.get(key) is not None), "system")
    key = str(data.get("request_key") or data.get("idempotency_key") or
              data.get("dedupe_key") or f"{kind}:{identity}")
    source_id = str(data.get("source_id") or f"team:{kind}:{identity}:{key}")
    if team:
        data.setdefault("workspace_id", team["workspace_id"])
        data.setdefault("manager_account_id", team["manager_account_id"])
        data.setdefault("manager_revision", team["manager_revision"])
    data.setdefault("request_key", key)
    submitted = gateway.submit_durable_operation(
        task_type=name, account_id=account_id, email=str((account or {}).get("email") or ""),
        source_system=execution_common.SOURCE_SYSTEM, source_id=source_id, idempotency_key=source_id,
        parent_task_id=int(data["parent_task_id"]) if data.get("parent_task_id") else None,
        batch_id=int(data["batch_id"]) if data.get("batch_id") else None,
        team_id=team_id, resource_family=execution_common.RESOURCE_FAMILY, data=data, dispatch=False, conn=conn,
    )
    if not submitted.get("accepted"):
        if submitted.get("deactivated"):
            raise TeamError("account_deactivated", "管理账号已停用", retryable=True)
        if submitted.get("busy"):
            raise TeamError("team_account_busy", "账号暂忙，保留 Team 任务等待",
                            status=503, retryable=True)
        raise TeamError("team_store_unavailable", "Team 任务尚未完成持久受理",
                        status=503, retryable=True)
    if name == "team_join_request":
        submitted = _ensure_join_batch(conn, data, submitted)
    return submitted


def _ensure_join_batch(conn, data, submitted):
    # 正常由仓储同事务调用；outbox 仅重投已有引用，不产生第二份批次。
    if conn is None:
        with execution_common._store().transaction() as db:
            return _ensure_join_batch(db, data, submitted)
    batch_id = task_storage.lock_task_batch(conn, submitted["task_id"])
    if batch_id is None:
        request_id = int(data.get("request_id") or data["join_request_id"])
        request = execution_common._store().get_join_request(int(data["team_id"]), request_id, conn=conn)
        batch = execution_common._operations().create_runtime_batch(
            batch_type="team_join", title="Team 批量加入",
            requested_count=int(request["requested_count"]), data={"team_id": int(data["team_id"]),
                                                                    "join_request_id": request_id}, conn=conn,
        )
        batch_id = int(batch["id"])
        task_storage.attach_join_batch(conn, batch_id, task_id=submitted["task_id"], run_id=submitted["run_id"])
    return {**submitted, "batch_id": int(batch_id)}


def enqueue_team_action(conn, kind: str, team_id: int) -> dict:
    """Team 行锁保护同类任务复用，保留不同类型及不同身份的独立运行。"""
    team = execution_common._store().get_team(int(team_id), for_update=True, conn=conn)
    execution_common._required(team, "team_not_found", "Team 不存在")
    existing = task_storage.find_active_action(conn, execution_common.SOURCE_SYSTEM, team_id, kind, execution_common._ACTIVE)
    if existing:
        return {**dict(existing), "accepted": True, "reused": True}
    key = f"{kind}:{team_id}:{uuid.uuid4().hex}"
    payload = {
        "team_id": int(team_id), "manager_account_id": team["manager_account_id"],
        "manager_revision": team["manager_revision"], "request_key": key,
    }
    submitted = enqueue_operation(conn, kind, payload)
    execution_common._store().enqueue_outbox(kind, "team", int(team_id),
                            {**payload, "task_id": submitted["task_id"], "run_id": submitted["run_id"]},
                            dedupe_key=key, conn=conn)
    if kind == "team_sync":
        execution_common._store().update_team_runtime(int(team_id), changes={"last_sync_status": "queued"},
                                     manager_revision=team["manager_revision"], conn=conn)
    return submitted


def enqueue_sync_batch(conn, team_ids) -> dict:
    batch = execution_common._operations().create_runtime_batch(
        batch_type="team_sync", title="Team 批量同步", requested_count=len(team_ids),
        data={"team_ids": [int(value) for value in team_ids]}, conn=conn,
    )
    return {"batch_id": int(batch["id"])}


def attach_sync_batch(conn, batch_id: int, items) -> None:
    """同一执行可属于多次同步受理，原有 Task 批次引用保持准确。"""
    task_storage.write_sync_batch_items(conn, batch_id, items)
