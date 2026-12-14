"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import records as store, registration
import uuid
from tests.storage_support.isolation import require_isolated



def attempt_facts(account_id, checkpoint, email, snapshot):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {registration._table('registration_attempts')}
                (attempt_uuid,email,email_snapshot,account_id,checkpoint,
                 remote_account_state,local_account_state)
            VALUES (%s,%s,%s,%s,%s,'confirmed','none')
            RETURNING id
            """,
            (uuid.uuid4().hex, email, snapshot, account_id, checkpoint),
        )
        return int(cur.fetchone()["id"])
