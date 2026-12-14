"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres as postgres_store
import json
from tests.storage_support.isolation import require_isolated



def non_login_or_cross_run_fact_cannot_be_superseded_fixture(change, context, identifier, original_facts):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres_store.qualified('registration_attempts')} SET private_context=jsonb_set(private_context, '{{submission_facts}}', %s::jsonb) WHERE id=%s",
                    (json.dumps([{**fact, **change} if fact['submission_id'] == identifier else fact for fact in original_facts]), context['attempt_id']))


def non_resume_and_finished_run_cannot_resolve_login_fixture(action, context, status):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres_store.qualified('registration_runs')} SET action_type=%s, status=%s WHERE id=%s",
                    (action, status, context['run_id']))
