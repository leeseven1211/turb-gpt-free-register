"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres as pg, records as store
import json
import uuid
from tests.storage_support.isolation import require_isolated



def confirmed_registration_evidence_matches_existing_single_address_checks_fixture(address, attempt_id):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {pg.qualified('registration_events')}
            (event_uuid,attempt_id,checkpoint,event_type,detail)
            VALUES (%s,%s,'failed','core_persisted',%s::jsonb)""",
            (uuid.uuid4().hex, attempt_id, json.dumps({'email': address})))


def active_execution_and_unused_inventory_keep_original_precedence_fixture(attempt_id):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {pg.qualified('registration_runs')}
            (run_uuid,attempt_id,run_no,status) VALUES (%s,%s,1,'running')""",
            (uuid.uuid4().hex, attempt_id))


def optional_event_run_and_attempt_tables_can_be_absent_fixture():
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        for table in ('registration_events', 'registration_runs'):
            cur.execute(f'DROP TABLE {pg.qualified(table)} CASCADE')


def optional_event_run_and_attempt_tables_can_be_absent_fixture_2():
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TABLE {pg.qualified('registration_attempts')} CASCADE")
