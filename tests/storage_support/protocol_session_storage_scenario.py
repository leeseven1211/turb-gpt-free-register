"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def roundtrip_is_encrypted_and_absent_from_public_account_database_3(fixture_schema):
    require_isolated(fixture_schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT encrypted_payload FROM "{fixture_schema}"."account_protocol_sessions"')
        encrypted = cur.fetchone()["encrypted_payload"]
    return encrypted


def corrupt_ciphertext_is_ignored_database_2(fixture_schema):
    require_isolated(fixture_schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f'UPDATE "{fixture_schema}"."account_protocol_sessions" SET encrypted_payload=%s', ("corrupted",))


def swapped_ciphertext_cannot_cross_account_binding_database_4(fixture_account_id, fixture_schema, other):
    require_isolated(fixture_schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f'UPDATE "{fixture_schema}"."account_protocol_sessions" SET encrypted_payload=(SELECT encrypted_payload FROM "{fixture_schema}"."account_protocol_sessions" WHERE account_id=%s) WHERE account_id=%s', (fixture_account_id, other))
