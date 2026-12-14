"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts_registration_fill_preserves_existing_identity_and_ciphertext_1(fixture_account_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT encrypted_payload, source, updated_at FROM {postgres.qualified('account_device_profiles')} WHERE account_id=%s",
            (fixture_account_id,),
        )
        before = cur.fetchone()
    return before


def facts_registration_fill_preserves_existing_identity_and_ciphertext_2(fixture_account_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT encrypted_payload, source, updated_at FROM {postgres.qualified('account_device_profiles')} WHERE account_id=%s",
            (fixture_account_id,),
        )
        return cur.fetchone()
