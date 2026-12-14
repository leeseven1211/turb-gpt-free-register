"""Butler 服务事实维护的只读源证据与指定连接凭据。"""
from __future__ import annotations
import json
from urllib.parse import urlsplit
from cryptography.fernet import Fernet
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
POOL_TABLES = (
    'email_pool_butler', 'email_pool_icloud_hide', 'email_pool_outlook',
    'email_pool_generic_api', 'email_pool_domain',
)


class ReconcileError(RuntimeError):
    """只暴露分类，不携带数据库连接或服务凭据。"""

def extra_json(value):
    if isinstance(value, dict):
        return value
    try:
        result = json.loads(value or '{}')
        return result if isinstance(result, dict) else {}
    except (ValueError, TypeError):
        return {}

def collect(conn, schema):
    """仅 SELECT，所有来源均为权威表；不加载应用生产写入保护开关。"""
    rows = []
    qname = lambda name: sql.Identifier(schema, name)
    with conn.cursor() as cur:
        cur.execute('SELECT current_setting(\'transaction_read_only\') AS mode')
        if cur.fetchone()['mode'] != 'on':
            raise ReconcileError('readonly_transaction_required')
        cur.execute(sql.SQL('SELECT id,email,created_at,account_has_access_token,data->>\'extra_json\' AS extra_json, '
            'split_part(COALESCE(data->>\'original_email_line\',\'\'),\'----\',1) AS original_email FROM {}').format(qname('registered_accounts')))
        accounts = list(cur.fetchall())
        for account in accounts:
            base = {'source_record': f"registered_accounts:{account['id']}", 'email': account['email'], 'observed_at': account['created_at']}
            rows.append({**base, 'fact_type': 'imported'})
            extra = extra_json(account['extra_json'])
            if account['account_has_access_token'] or extra.get('registration_checkpoint') in {'registered', 'core_persisted'}:
                rows.append({**base, 'fact_type': 'registered'})
            if account['original_email'] and account['original_email'].strip().lower() != account['email'].strip().lower():
                rows.append({**base, 'source_record': base['source_record'] + ':original', 'email': account['original_email'], 'fact_type': 'imported'})
        for table in POOL_TABLES:
            cur.execute(sql.SQL('SELECT id,email,created_at FROM {}').format(qname(table)))
            rows.extend({'source_record': f"{table}:{r['id']}", 'email': r['email'], 'observed_at': r['created_at'], 'fact_type': 'imported'} for r in cur.fetchall())
        for table in ('local_email_claims', 'email_address_allocations', 'email_butler_import_items'):
            where = sql.SQL(" WHERE status='imported'") if table == 'email_butler_import_items' else sql.SQL('')
            cur.execute(sql.SQL('SELECT id,address_norm AS email,created_at FROM {}{}').format(qname(table), where))
            rows.extend({'source_record': f"{table}:{r['id']}", 'email': r['email'], 'observed_at': r['created_at'], 'fact_type': 'imported'} for r in cur.fetchall())
        cur.execute(sql.SQL("SELECT id,COALESCE(NULLIF(email_snapshot,''),email) AS email,created_at "
            "FROM {} WHERE local_account_state='persisted' AND remote_account_state='confirmed'").format(qname('registration_attempts')))
        for row in cur.fetchall():
            base = {'source_record': f"registration_attempts:{row['id']}", 'email': row['email'], 'observed_at': row['created_at']}
            rows.extend({**base, 'fact_type': kind} for kind in ('imported', 'registered'))
    return rows

def connection_values(conn, cfg, schema):
    """只解密指定 Butler 连接，明文仅留在进程内。"""
    values = {key: cfg.get(key, '') for key in ('EMAIL_BUTLER_API_BASE', 'EMAIL_BUTLER_API_KEY')}
    with conn.cursor() as cur:
        cur.execute(sql.SQL('SELECT key,value_encrypted FROM {} WHERE key=ANY(%s)').format(sql.Identifier(schema, 'runtime_config_values')), (list(values),))
        encrypted = cur.fetchall()
    if encrypted:
        try:
            cipher = Fernet(cfg['TURB_CONFIG_ENCRYPTION_KEY'].encode())
            values.update({r['key']: cipher.decrypt(r['value_encrypted'].encode()).decode() for r in encrypted})
        except Exception:
            raise ReconcileError('service_credentials_unavailable') from None
    base = str(values['EMAIL_BUTLER_API_BASE'] or '').rstrip('/')
    parsed = urlsplit(base)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc or parsed.username or parsed.password:
        raise ReconcileError('service_endpoint_invalid')
    if not values['EMAIL_BUTLER_API_KEY']:
        raise ReconcileError('service_credentials_unavailable')
    return base, values['EMAIL_BUTLER_API_KEY']


def readonly_connection(cfg):
    return psycopg.connect(cfg['DATABASE_URL'], options='-c default_transaction_read_only=on', row_factory=dict_row)


def owner_connection(cfg):
    return psycopg.connect(cfg['DATABASE_URL'], autocommit=True, connect_timeout=5,
        application_name='turb-execution-owner',
        options='-c statement_timeout=2000 -c idle_in_transaction_session_timeout=2000',
        keepalives=1, keepalives_idle=5, keepalives_interval=1, keepalives_count=2,
        tcp_user_timeout=5000)


def fact_snapshot(cfg, schema, *, include_connection=False):
    with readonly_connection(cfg) as conn:
        rows = collect(conn, schema)
        credentials = connection_values(conn, cfg, schema) if include_connection else None
    return rows, credentials
