"""凭据元数据并发守卫，在调用者事务内读取并锁定真实行。"""
from sqlalchemy import select
from core.storage.orm.domain_commands import equal, one
from core.storage.orm.record_entities import AccountIdentity as Account


def raw_credential_row(conn, account_id: int) -> dict | None:
    return one(conn, select(Account.token_revision,
        Account.data["access_token"].astext.label("access_token"))
        .where(equal(Account.id, account_id)).with_for_update())
