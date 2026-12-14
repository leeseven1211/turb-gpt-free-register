"""完整邮箱归属与保护在同一事务中的专用观测。"""
import uuid

from core.storage import postgres, records
from core.storage.email import ownership
from core.storage.email.deletion_snapshot import load_snapshot
from tests.storage_support.isolation import require_isolated


def candidate_with_persisted_history(address, row):
    require_isolated()
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('registration_attempts')}
            (attempt_uuid,email,email_snapshot,checkpoint,local_account_state)
            VALUES (%s,%s,%s,'completed','persisted')""",
            (uuid.uuid4().hex, address, address))
        return load_snapshot([row], conn=conn), ownership.pool_protection(row, conn=conn)


def account_and_protection(row):
    require_isolated()
    with records.transaction() as conn:
        account, relation = ownership.linked_account_for_pool(row, conn=conn)
        snapshot = load_snapshot([row], conn=conn)
        return account, relation, snapshot, ownership.pool_protection(row, conn=conn)


def distinct_address_protection(row, other):
    require_isolated()
    with records.transaction() as conn:
        snapshot = load_snapshot([row, other], conn=conn)
        return (snapshot, ownership.pool_protection(row, conn=conn),
                ownership.pool_protection(other, conn=conn))
