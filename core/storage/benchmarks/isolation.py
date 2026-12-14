"""合成建数的最后一道连接与 schema 保护。"""
import os

from psycopg.conninfo import conninfo_to_dict

from core.storage import postgres


def require_isolated():
    values = conninfo_to_dict(postgres.database_url())
    database = str(values.get('dbname') or '')
    hostaddr = str(values.get('hostaddr') or os.environ.get('PGHOSTADDR') or '')
    if (not database or database == 'turb_console' or not postgres.schema_name().startswith('test_')
            or str(values.get('host') or '') not in {'127.0.0.1', 'localhost', '::1'}
            or values.get('service') or values.get('servicefile')
            or os.environ.get('PGSERVICE') or os.environ.get('PGSERVICEFILE')
            or hostaddr not in {'', '127.0.0.1', 'localhost', '::1'}
            or os.environ.get('TURB_ALLOW_PRODUCTION_DB') == '1'):
        raise RuntimeError('合成建数必须使用本机独立测试数据库与 test_ schema')


def cleanup_schema(schema):
    require_isolated()
    if not schema.startswith('test_') or schema != postgres.schema_name():
        raise RuntimeError('仅允许清理当前独立测试 schema')
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f'DROP SCHEMA IF EXISTS {postgres.quote_identifier(schema)} CASCADE')


def schema_exists(schema):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute('SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname=%s)', (schema,))
        return bool(cur.fetchone()[0])


def metadata():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT current_database(), current_setting('server_version')")
        return cur.fetchone()
