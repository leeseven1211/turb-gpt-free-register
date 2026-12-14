"""历史 Codex 刷新重试的资源占用与账号状态投影。"""
from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.storage import records
from sqlalchemy import BigInteger, Text, bindparam, case, column, func, select, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.operation_commands import jsonb_object, rows
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import row_session


def mark_credentials_deactivated(conn, rows: list[dict], now: str) -> None:
    credential = record_model(records.CODEX_CREDENTIALS)
    source = func.jsonb_to_recordset(bindparam("refresh_rows", rows, type_=JSONB)).table_valued(
        column("email", Text), column("reason", Text),
    ).render_derived(name="s", with_types=True)
    with row_session(conn) as session:
        session.execute(update(credential).values(
            oauth_status="deactivated", oauth_account_status="deactivated",
            oauth_account_status_reason=source.c.reason, oauth_account_status_at=now, oauth_reauth_required=True,
            data=credential.data.op("||")(jsonb_object("oauth_refresh_error", source.c.reason)), updated_at=now,
        ).where(func.lower(func.btrim(credential.email)) == source.c.email), execution_options={"synchronize_session": False})


def project_queued(conn, values: list[dict]) -> None:
    account = record_model(records.ACCOUNTS)
    source = func.jsonb_to_recordset(bindparam("queued_rows", values, type_=JSONB)).table_valued(
        column("account_id", BigInteger), column("run_id", BigInteger),
    ).render_derived(name="s", with_types=True)
    status = case(
        {"valid": "success", "pending_confirmation": "pending_confirmation", "deactivated": "deactivated"},
        value=func.lower(func.coalesce(account.codex_credential_state, "")),
        else_=case((func.lower(func.coalesce(account.codex_status, "")) == "success", account.codex_status), else_="retrying"),
    )
    with row_session(conn) as session:
        session.execute(update(account).values(codex_execution_status="queued", codex_active_run_id=source.c.run_id,
            codex_status=status, updated_at=records._now()).where(account.id == source.c.account_id),
            execution_options={"synchronize_session": False})


def active_runs(conn, account_ids: list[int], resource_family: str, active_statuses: tuple[str, ...]) -> dict[int, dict]:
    active = {}
    if account_ids:
        selected = rows(conn, select(Run.id, Run.task_id, Run.account_id, Run.status).where(
            array_member(Run.account_id, account_ids), Run.resource_family == resource_family, Run.status.in_(active_statuses),
        ).order_by(Run.id.desc()))
        for row in selected:
            active.setdefault(int(row["account_id"]), row)
    return active
