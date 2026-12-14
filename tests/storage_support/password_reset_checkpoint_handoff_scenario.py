"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import json
from core.storage import postgres as pg
from core.storage.accounts import password_recovery as store
from tests.storage_support.isolation import require_isolated


def private_payload_database_1(recovery_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT credential_ciphertext FROM {pg.qualified('account_password_recoveries')} WHERE id=%s",
            (recovery_id,),
        )
        return json.loads(store._cipher()[0].decrypt(cur.fetchone()[0].encode()))


def legacy_candidate_without_intent_can_be_adopted_without_replacing_password_database_4(original, payload):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {pg.qualified('account_password_recoveries')} SET credential_ciphertext=%s WHERE id=%s",
            (store._cipher()[0].encrypt(json.dumps(payload).encode()).decode(), original.recovery_id),
        )


def active_old_run_prevents_takeover_without_changing_intent_database_2(fixture_account_id, fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {pg.qualified('account_operation_leases')} WHERE account_id=%s", (fixture_account_id,))
        # 模拟旧执行仍存活但其租约丢失，独立资源族只用于越过建 Run 的防重约束。
        cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET resource_family='fixture_legacy_owner' WHERE id=%s", (fixture_owner["operation_run_id"],))


def expired_lease_prevents_takeover_and_preserves_candidate_database_3(fixture_account_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('account_operation_leases')} SET expires_at=now()-interval '1 second' WHERE account_id=%s", (fixture_account_id,))
