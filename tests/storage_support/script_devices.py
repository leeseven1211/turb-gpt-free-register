"""设备迁移专用合成旧表与独立 SQL 断言；仅接受隔离测试目标。"""
import json
from datetime import datetime, timezone
from psycopg import sql
from core.storage import postgres
from psycopg.conninfo import conninfo_to_dict

STAMP = datetime(2026, 12, 1, tzinfo=timezone.utc)
PROFILE = dict(screen_width=1920, screen_height=1080, device_pixel_ratio=1,
               hardware_concurrency=8, device_memory=8, js_heap_size_limit=1024)


def require_isolated():
    target = conninfo_to_dict(postgres.database_url())
    if (target.get('dbname') != 'turb_test' or not postgres.schema_name().startswith('test_')
            or target.get('host') not in {'127.0.0.1', 'localhost', '::1'}
            or target.get('service') or target.get('servicefile')):
        raise RuntimeError('设备测试夹具仅允许本机 turb_test 与 test_ schema')


def prepare(cipher, *, count=2):
    require_isolated()
    table = postgres.qualified
    with postgres.connect() as conn:
        conn.execute(f'''CREATE TABLE IF NOT EXISTS {table('registered_accounts')} (
            id bigint PRIMARY KEY, email text, updated_at text, data jsonb,
            account_registration_driver text)''')
        conn.execute(f'''CREATE TABLE IF NOT EXISTS {table('account_protocol_sessions')} (
            account_id bigint PRIMARY KEY, normalized_email text, encrypted_payload text,
            updated_at timestamptz)''')
        conn.execute(f'''CREATE TABLE IF NOT EXISTS {table('account_device_profiles')} (
            account_id bigint PRIMARY KEY, normalized_email text, encrypted_payload text,
            source text, last_used_at timestamptz, updated_at timestamptz DEFAULT now())''')
        for identity in range(1, count + 1):
            email = f'device-{identity}@example.test'
            payload = dict(device_id=f'device-{identity}', browser_profile=PROFILE)
            envelope = dict(version=1, account_id=identity, email=email, payload=payload)
            encrypted = cipher.encrypt(json.dumps(envelope).encode()).decode()
            conn.execute(f'INSERT INTO {table("registered_accounts")} VALUES (%s,%s,%s,%s::jsonb,%s)',
                         (identity, email, STAMP.isoformat(), json.dumps(payload), 'protocol_oss_2'))
            conn.execute(f'INSERT INTO {table("account_protocol_sessions")} VALUES (%s,%s,%s,%s)',
                         (identity, email, encrypted, STAMP))


def profiles():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(f'SELECT account_id, source FROM {postgres.qualified("account_device_profiles")} '
                            'ORDER BY account_id').fetchall()


def replace_email(identity, email):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f'UPDATE {postgres.qualified("registered_accounts")} SET email=%s WHERE id=%s',
                     (email, identity))


def snapshot_counts():
    require_isolated()
    with postgres.connect() as conn:
        relation = postgres.qualified('account_device_snapshots')
        if not conn.execute('SELECT to_regclass(%s)', (relation,)).fetchone()[0]:
            return {}
        return dict(conn.execute(sql.SQL('SELECT capture_kind, count(*) FROM {} GROUP BY capture_kind').format(
            sql.Identifier(postgres.schema_name(), 'account_device_snapshots'))).fetchall())
