"""Butler 历史固定路由的权威源读取与指定密钥查询。"""
from __future__ import annotations
from cryptography.fernet import Fernet
from psycopg import sql
from .butler_source import ReconcileError, readonly_connection
import re


def address(value):
    value = str(value or "").strip().lower()
    if not re.fullmatch(r"[^\s<>@,;]+@[^\s<>@,;]+", value):
        raise ReconcileError("service_address_invalid")
    return value


def collect_sources(conn, schema):
    q = lambda name: sql.Identifier(schema, name)
    profiles, references, tombstones = {}, [], set()
    with conn.cursor() as cur:
        cur.execute("SELECT current_setting('transaction_read_only') mode")
        if cur.fetchone()['mode'] != 'on':
            raise ReconcileError('readonly_transaction_required')
        cur.execute(sql.SQL('SELECT * FROM {}').format(q('email_inbox_profiles')))
        for row in cur.fetchall():
            profiles[row['id']] = {**(row.get('data') or {}), **{k:v for k,v in row.items() if k != 'data'}}
        current = set()
        cur.execute(sql.SQL('SELECT lower(trim(email)) email FROM {}').format(q('registered_accounts')))
        current.update(r['email'] for r in cur.fetchall())
        for table in ('email_pool_butler', 'email_pool_icloud_hide'):
            cur.execute(sql.SQL('SELECT id,email,status,data FROM {}').format(q(table)))
            for row in cur.fetchall():
                data = row.get('data') or {}
                if row['status'] == 'tombstone':
                    tombstones.add(address(row['email']))
                    continue
                current.add(address(row['email']))
                profile_id = data.get('local_inbox_profile_id') or data.get('inbox_profile_id') or (data.get('derivation_policy') or {}).get('inbox_profile_id')
                references.append({'email': row['email'], 'profile_id': profile_id, 'record': f'{table}:{row["id"]}',
                                   'legacy_lease_id': (data.get('mailbox') or {}).get('lease_id')})
        cur.execute(sql.SQL('SELECT id,address_norm,parent_address,inbox_profile_id,state FROM {} ORDER BY id').format(q('email_address_allocations')))
        for row in cur.fetchall():
            if row['state'] in {'released', 'returned', 'deleted', 'cancelled'}:
                continue
            references.append({'email': row['address_norm'], 'profile_id': row['inbox_profile_id'], 'record': f'email_address_allocations:{row["id"]}'})
            if row['parent_address'].strip().lower() in current:
                references.append({'email': row['parent_address'], 'profile_id': row['inbox_profile_id'], 'record': f'email_address_allocations:{row["id"]}:parent'})
        for profile in profiles.values():
            identity = profile.get('butler_identity') or {}
            if identity.get('email') and identity['email'].strip().lower() in current:
                references.append({'email': identity['email'], 'profile_id': profile['id'], 'record': f'email_inbox_profiles:{profile["id"]}',
                                   'legacy_lease_id': identity.get('lease_id')})
    return profiles, references, tombstones

def decrypt_routes(rows, cfg, refs):
    try:
        cipher = Fernet(cfg['TURB_CONFIG_ENCRYPTION_KEY'].encode())
        keys = {r['key']: cipher.decrypt(r['value_encrypted'].encode()).decode() for r in rows if r['key'] in refs}
        for ref in refs:
            if not keys.get(ref):
                raise ValueError()
        return keys
    except Exception:
        raise ReconcileError('fixed_route_credentials_unavailable') from None


def binding_snapshot(cfg, schema, instance, *, build_bindings, include_keys=False):
    with readonly_connection(cfg) as conn:
        sources = collect_sources(conn, schema)
        candidates, issues, skipped = build_bindings(*sources, instance)
        keys = {}
        if include_keys:
            refs = sorted({row['credential_ref'] for row in candidates})
            with conn.cursor() as cur:
                cur.execute(sql.SQL('SELECT key,value_encrypted FROM {} WHERE key=ANY(%s)').format(
                    sql.Identifier(schema, 'runtime_config_values')), (refs,))
                rows = cur.fetchall()
            keys = decrypt_routes(rows, cfg, refs)
    return candidates, issues, skipped, keys
