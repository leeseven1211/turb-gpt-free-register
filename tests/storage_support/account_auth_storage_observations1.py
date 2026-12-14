"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def identity_is_lazy_private_and_idempotent_observations_9(fixture_schema, identity):
    require_isolated(fixture_schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT profile_key FROM \"{fixture_schema}\".\"account_protocol_identities\" "
            "WHERE id = %s",
            (identity.identity_id,),
        )
        observed_1 = len(cur.fetchone()["profile_key"])
    return observed_1


def raw_context_is_disabled_without_creating_a_context_row_observations_3(fixture_schema):
    require_isolated(fixture_schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT to_regclass(%s) AS name",
            (f'"{fixture_schema}"."account_auth_run_contexts"',),
        )
        observed_1 = cur.fetchone()["name"]
    return observed_1
