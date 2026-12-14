"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import json
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def candidate_rechecks_durable_network_facts_and_same_run_before_any_write_database_44(facts, fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET private_context=jsonb_set(private_context,'{{submission_facts}}',%s::jsonb) WHERE id=%s",
                    (json.dumps(facts), fixture_attempt_id))
