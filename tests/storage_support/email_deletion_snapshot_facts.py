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


def deletion_facts(rows, *, unused_inventory=True, include_legacy=False):
    require_isolated()
    import importlib
    from core.storage.email import deletion, local_imports

    with store.transaction() as conn:
        snapshot = importlib.import_module('core.storage.email.deletion_snapshot').load_snapshot(rows, conn=conn)
        if not include_legacy:
            return snapshot
        comparisons = []
        for row in rows:
            comparisons.append({
                'protected': local_imports.pool_mutation_protected(row, conn=conn),
                'confirmed': bool(row.get('access_token')) or deletion.registration_confirmed(row['email'], conn=conn),
                'active': deletion.registration_active(row['email'], conn=conn),
                'reason': deletion.lease_return_block_reason(row['email'], conn=conn, pool=row,
                    account_id=row.get('registered_account_id'), unused_inventory=unused_inventory),
            })
        return snapshot, comparisons


def create_attempt(address, fields):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {pg.qualified('registration_attempts')}
            (attempt_uuid,email,email_snapshot,checkpoint,remote_account_state,local_account_state)
            VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
            (uuid.uuid4().hex, fields.get('email', address), fields.get('email_snapshot', address),
             fields.get('checkpoint', 'failed'), fields.get('remote_account_state', 'request_unknown'),
             fields.get('local_account_state', 'none')))
        return int(cur.fetchone()['id'])
