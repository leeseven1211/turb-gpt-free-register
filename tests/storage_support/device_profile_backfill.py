"""隔离库的历史会话错绑与缺失归属证据夹具。"""
from psycopg.types.json import Jsonb

from core.storage import postgres
from core.storage.accounts import auth_schema
from tests.storage_support.isolation import require_isolated


def copy_session_ciphertext(source_id, target_id):
    """仅交换内部信封，保留外层账号和邮箱，用于检验双重绑定。"""
    require_isolated()
    table = postgres.qualified("account_protocol_sessions")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {table} AS target SET encrypted_payload = source.encrypted_payload "
            f"FROM {table} AS source WHERE source.account_id = %s AND target.account_id = %s",
            (source_id, target_id),
        )
        assert cur.rowcount == 1


def insert_unbound_identity(account_id, profile):
    """旧表无邮箱或账号外键，仅有数值 ID 和历史档案。"""
    require_isolated()
    auth_schema.init()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {postgres.qualified('account_protocol_identities')} "
            "(account_id, profile_version, profile_key, device_id, browser_profile, profile_ref) "
            "VALUES (%s, 1, 'synthetic', 'old-device', %s, 'synthetic-ref')",
            (account_id, Jsonb(profile)),
        )
