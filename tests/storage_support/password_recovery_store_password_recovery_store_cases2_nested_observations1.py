"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def prepare_once_keeps_current_credentials_and_ciphertext_private_observations_2():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT row_to_json(r)::text FROM {pg.qualified('account_password_recoveries')} r")
        observed_1 = cur.fetchone()[0]
    return observed_1
