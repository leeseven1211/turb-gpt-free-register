"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def verified_original_password_and_new_session_are_saved_atomically_observations_15(cp):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT confirmation FROM {pg.qualified('account_password_recoveries')} WHERE id=%s", (cp.recovery_id,))
        observed_1 = cur.fetchone()[0]
    return observed_1


def setup_candidate_is_private_until_explicit_add_confirmation_observations_4():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT credential_ciphertext FROM {pg.qualified('account_password_recoveries')}")
        observed_1 = cur.fetchone()[0]
    return observed_1
