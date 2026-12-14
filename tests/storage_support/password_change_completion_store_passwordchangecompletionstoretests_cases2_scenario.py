"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import json
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def legacy_unknown_takeover_preserves_original_task_without_metadata_database_6(checkpoint):
    from core.storage.accounts import password_recovery as store
    cipher, _ = store._cipher()
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT credential_ciphertext FROM {pg.qualified('account_password_recoveries')} WHERE id=%s",
            (checkpoint.recovery_id,),
        )
        payload = json.loads(cipher.decrypt(cur.fetchone()[0].encode()))
        payload.pop("completion_task_ids", None)
        encrypted = cipher.encrypt(json.dumps(payload).encode()).decode()
        cur.execute(
            f"UPDATE {pg.qualified('account_password_recoveries')} SET credential_ciphertext=%s WHERE id=%s",
            (encrypted, checkpoint.recovery_id),
        )
