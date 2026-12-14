"""本地邮箱删除的历史注册准备，限定隔离 schema。"""
import uuid
import json
from core.storage import records as store, registration
from tests.storage_support.isolation import require_isolated


def attempt(address, fields):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f'''INSERT INTO {registration._table('registration_attempts')}
            (attempt_uuid,email,email_snapshot,checkpoint,remote_account_state,local_account_state)
            VALUES (%s,%s,%s,%s,%s,%s) RETURNING id''',
            (uuid.uuid4().hex, address, address, fields.get('checkpoint', 'otp_started'),
             fields.get('remote_account_state', 'request_unknown'), fields.get('local_account_state', 'none')))
        return cur.fetchone()['id']


def persisted_event(attempt, email):
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f'''INSERT INTO {registration._table('registration_events')}
            (event_uuid,attempt_id,checkpoint,event_type,detail)
            VALUES(%s,%s,'core_persisted','core_persisted',%s::jsonb)''',
            (uuid.uuid4().hex, attempt, json.dumps({'email': email})))
