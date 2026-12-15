"""设备指纹加密落库的独立断言读取。"""
import json

from core.storage import postgres, runtime_config
from tests.storage_support.isolation import require_isolated


def encrypted_device_payload(account_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT encrypted_payload FROM {postgres.qualified('account_device_profiles')} WHERE account_id=%s",
            (account_id,),
        )
        return cursor.fetchone()[0]


def profile_state(account_id):
    require_isolated()
    with postgres.connect() as connection:
        row = connection.execute(
            f"SELECT normalized_email, source, encrypted_payload, last_used_at, updated_at "
            f"FROM {postgres.qualified('account_device_profiles')} WHERE account_id=%s", (account_id,),
        ).fetchone()
        return None if row is None else dict(zip(("email", "source", "cipher", "used", "updated"), row))


def replace_envelope(account_id, value, *, encrypt=True):
    require_isolated()
    if encrypt:
        raw = value if isinstance(value, str) else json.dumps(value)
        value = runtime_config.encrypt_private_text(raw)
    with postgres.connect() as connection:
        changed = connection.execute(
            f"UPDATE {postgres.qualified('account_device_profiles')} SET encrypted_payload=%s WHERE account_id=%s",
            (value, account_id),
        )
        assert changed.rowcount == 1


def envelope_for(account_id):
    return json.loads(runtime_config.decrypt_private_text(encrypted_device_payload(account_id)))


def has_profile_table():
    require_isolated()
    with postgres.connect() as connection:
        return connection.execute(
            "SELECT to_regclass(%s) IS NOT NULL", (postgres.qualified("account_device_profiles"),),
        ).fetchone()[0]


def hide_initialized_profile_table():
    """仅在隔离 schema 临时改名，模拟运行中缺表。"""
    require_isolated()
    with postgres.connect() as connection:
        connection.execute(
            f"ALTER TABLE {postgres.qualified('account_device_profiles')} RENAME TO hidden_device_profiles"
        )
