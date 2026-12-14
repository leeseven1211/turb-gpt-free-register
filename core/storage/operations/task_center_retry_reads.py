"""任务中心重试波次的账号行锁及资源占用读取。"""
from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.storage import records
from sqlalchemy import select
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import row_session
from core.storage.orm.operation_commands import rows


def lock_accounts(conn, account_ids: set[int]) -> tuple[dict[int, dict], bool]:
    """按账号 ID 锁定可用行，并确认跳过的行中是否有仍存在的账号。"""
    account = record_model(records.ACCOUNTS)
    with row_session(conn) as session:
        selected = session.scalars(select(account).where(array_member(account.id, sorted(account_ids - {0}))).order_by(
            account.id,
        ).with_for_update(skip_locked=True))
        accounts = {entity.id: records.merge_row(records.ACCOUNTS, entity_row(records.ACCOUNTS, entity)) for entity in selected}
        unlocked = account_ids - {0} - accounts.keys()
        if unlocked:
            return accounts, session.execute(select(account.id).where(array_member(account.id, sorted(unlocked)))).first() is not None
    return accounts, False


def read_accounts(conn, account_ids: list[int]) -> dict[int, dict]:
    if not account_ids:
        return {}
    account = record_model(records.ACCOUNTS)
    with row_session(conn) as session:
        entities = session.scalars(select(account).where(array_member(account.id, account_ids)).order_by(account.id))
        return {entity.id: records.merge_row(records.ACCOUNTS, entity_row(records.ACCOUNTS, entity)) for entity in entities}


def active_codex_runs(conn, account_ids: list[int]) -> dict[int, dict]:
    active = {}
    if account_ids:
        selected = rows(conn, select(Run.id, Run.task_id, Run.account_id, Run.status).where(
            array_member(Run.account_id, account_ids), Run.resource_family == "openai_interactive",
            Run.status.in_(("queued", "running", "cancelling", "settling", "stopping")),
        ).order_by(Run.id.desc()))
        for row in selected:
            active.setdefault(row["account_id"], row)
    return active
