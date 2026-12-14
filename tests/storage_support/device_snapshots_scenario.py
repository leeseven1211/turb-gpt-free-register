"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def roundtrip_preserves_values_and_encrypts_device_evidence_database_8():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT encrypted_payload FROM {pg.qualified('account_device_snapshots')}")
        encrypted = cur.fetchone()[0]
    return encrypted


def ciphertext_swapping_between_rows_or_accounts_is_rejected_database_7(first, second, third):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {pg.qualified('account_device_snapshots')} SET encrypted_payload="
            f"(SELECT encrypted_payload FROM {pg.qualified('account_device_snapshots')} WHERE id=%s)"
            " WHERE id IN (%s,%s)",
            (first["id"], second["id"], third["id"]),
        )
