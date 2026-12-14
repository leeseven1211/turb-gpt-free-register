"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts_external_invitation_is_durable_idempotent_and_does_not_create_account_1():
    require_isolated()
    with postgres.connect() as conn:
        count = conn.execute(f"SELECT count(*) FROM {postgres.qualified('registered_accounts')}").fetchone()[0]
    return count
