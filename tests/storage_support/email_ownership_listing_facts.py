"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres as pg, records as store
import uuid
from tests.storage_support.isolation import require_isolated



def attempt_facts(account_id, checkpoint, email, snapshot):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {pg.qualified('registration_attempts')}
            (attempt_uuid,email,email_snapshot,account_id,checkpoint,local_account_state)
            VALUES (%s,%s,%s,%s,%s,'persisted') RETURNING id""",
            (uuid.uuid4().hex, email, snapshot, account_id, checkpoint))
        return cur.fetchone()["id"]


def listing_works_before_optional_registration_tables_exist_fixture():
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        for table in ("registration_events", "registration_runs", "registration_attempts"):
            cur.execute(f"DROP TABLE IF EXISTS {pg.qualified(table)} CASCADE")


def exact_persisted_event_survives_attempt_address_changes_fixture(attempt_id):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {pg.qualified('registration_events')}
            (event_uuid,attempt_id,event_type,checkpoint,detail)
            VALUES (%s,%s,'core_persisted','core_persisted',%s::jsonb)""",
            (uuid.uuid4().hex, attempt_id,
             '{"email":"event-new@example.test","account_id":99999}'))


def legacy_persisted_event_without_detail_still_records_unambiguous_address_fixture(attempt_id):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET local_account_state='none' WHERE id=%s",
                    (attempt_id,))
        cur.execute(f"""INSERT INTO {pg.qualified('registration_events')}
            (event_uuid,attempt_id,event_type,checkpoint)
            VALUES (%s,%s,'core_persisted','core_persisted')""", (uuid.uuid4().hex, attempt_id))
