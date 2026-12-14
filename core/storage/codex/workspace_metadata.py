# -*- coding: utf-8 -*-
"""从已保存的同身份材料提取 Codex 工作区展示名称。"""
from __future__ import annotations

import json

from sqlalchemy import func, select, update, bindparam
from sqlalchemy.dialects.postgresql import JSONB

from core.storage import postgres, records
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session
from core.storage.orm.team_entities import TeamWorkspace


_PERSONAL_SOURCE = "session_user_name"
_TEAM_SOURCE = "team_workspace_name"


def _object(value) -> dict:
    return value if isinstance(value, dict) else {}


def _text(value) -> str | None:
    return (value.strip() or None) if isinstance(value, str) else None


def _normalized_email(value) -> str:
    return (_text(value) or "").casefold()


def _account_session(conn, email: str):
    account = record_model(records.ACCOUNTS)
    statement = select(account.chatgpt_session).where(
        func.lower(func.btrim(func.coalesce(account.email, ''))) == func.lower(email),
    ).order_by((account.email == email).desc(), account.id).limit(1)
    with orm_session(conn) as session:
        return session.scalar(statement)


def _personal_name(session, workspace_id: str, email: str) -> str | None:
    if isinstance(session, str):
        try:
            session = json.loads(session)
        except ValueError:
            return None
    session = _object(session)
    workspace, user = _object(session.get("account")), _object(session.get("user"))
    if (
        workspace.get("structure") == "personal" and workspace.get("id") == workspace_id
        and _normalized_email(user.get("email")) == _normalized_email(email)
    ):
        return _text(user.get("name"))
    return None


def _team_name(conn, workspace_id: str) -> str | None:
    table = postgres.qualified("team_workspaces")
    with conn.cursor() as cur:
        # 尚未使用 Team 功能的安装可能没有初始化 Team 表。
        cur.execute("SELECT 1 AS present WHERE to_regclass(%s) IS NOT NULL", (table,))
        if cur.fetchone() is None:
            return None
    with orm_session(conn) as session:
        return _text(session.scalar(select(TeamWorkspace.name).where(TeamWorkspace.workspace_id == workspace_id)))


def workspace_metadata_changes(
    credential: dict, previous: dict | None, *, shared_workspace: bool, account: dict | None, conn,
) -> dict:
    """对同一身份保留曾核验的名称，身份变化时清掉旧名称。"""
    workspace_id = credential.get("account_id")
    if not _text(workspace_id):
        workspace_id = None
    email = _text(credential.get("email"))
    source = _TEAM_SOURCE if shared_workspace else _PERSONAL_SOURCE
    name = None
    if workspace_id and shared_workspace:
        name = _team_name(conn, workspace_id)
    elif workspace_id and email:
        session = account.get("chatgpt_session") if account else _account_session(conn, email)
        name = _personal_name(session, workspace_id, email)
    values = {"workspace_name": name, "name_source": source if name else None}
    if previous is None:
        return values
    if (
        not name and workspace_id and previous.get("account_id") == workspace_id
        and previous.get("name_source") == source and _text(previous.get("workspace_name"))
        and (shared_workspace or (email and _normalized_email(previous.get("email")) == _normalized_email(email)))
    ):
        return {}
    return {key: value for key, value in values.items() if previous.get(key) != value}


def refresh_codex_workspace_metadata(*, after_id: int = 0, batch_size: int = 250) -> dict[str, int]:
    """维护入口，按主键锁定一批历史凭证，仅改名称元数据并返回计数和游标。"""
    from core.storage.codex.repository import _codex_is_shared_workspace

    if after_id < 0 or not 1 <= batch_size <= 1000:
        raise ValueError("after_id 必须非负，batch_size 必须在 1 到 1000 之间")
    model = record_model(records.CODEX_CREDENTIALS)
    result = {"scanned": 0, "updated": 0, "skipped": 0, "skipped_busy": 0, "unchanged": 0, "last_id": after_id}
    with records.transaction() as conn, orm_session(conn) as session:
        statement = select(model.id, model.account_id, model.email, model.plan,
            model.data['content'].label('content'), model.data['workspace_name'].astext.label('workspace_name'),
            model.data['name_source'].astext.label('name_source'),
            model.data['oauth_refresh_settlement_state'].astext.label('refresh_settlement_state'),
        ).where(model.id > after_id).order_by(model.id).limit(batch_size).with_for_update()
        for row in session.execute(statement).mappings().all():
            result["scanned"] += 1
            result["last_id"] = row["id"]
            # 刷新结算以 xmin 校验原凭证行，连纯展示字段的 UPDATE 也会改变 xmin。
            if row["refresh_settlement_state"] == "pending":
                result["skipped_busy"] += 1
                continue
            content = _object(row.get("content"))
            is_shared = _codex_is_shared_workspace(row.get("plan") or "", content)
            if (
                content.get("account_id") != row.get("account_id")
                or (not is_shared and _normalized_email(content.get("email")) != _normalized_email(row.get("email")))
            ):
                content = {}
            changes = workspace_metadata_changes(content, row, shared_workspace=is_shared, account=None, conn=conn)
            if changes:
                session.execute(update(model).where(model.id == row['id']).values(
                    data=model.data.op('||')(bindparam('metadata_changes', changes, type_=JSONB)),
                ).execution_options(synchronize_session=False))
                result["updated"] += 1
            elif row.get("workspace_name"):
                result["unchanged"] += 1
            else:
                result["skipped"] += 1
    return result
