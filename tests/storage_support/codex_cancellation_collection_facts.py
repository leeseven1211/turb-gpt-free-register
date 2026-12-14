"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage.operations import common
import json
from tests.storage_support.isolation import require_isolated



def cancel_sql_is_bounded_across_twenty_distinct_batches_facts():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status,cancelled_count FROM {common._table('operation_batches')}")
        batches = cur.fetchall()
    return batches


def mixed_queued_and_active_preserves_remote_evidence_and_flags_existing_leases_fixture(evidence, runs):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_runs')} SET status='running',started_at=now(),"
                    "data=data || %s::jsonb WHERE id=%s", (json.dumps(evidence), runs[1]["run_id"]))
        cur.execute(f"UPDATE {common._table('operation_tasks')} SET status='running' WHERE id=%s",
                    (runs[1]["task_id"],))
        cur.execute(f"INSERT INTO {common._table('account_operation_leases')} "
                    "(account_id,resource_family,run_id,lease_token,expires_at) "
                    "VALUES (2,'openai_interactive',%s,'fixture-stop-lease',now()+interval '1 hour')",
                    (runs[1]["run_id"],))


def managed_cancellation_has_bounded_sql_and_updates_only_selected_target_facts_facts():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,source_revision FROM {common._table('operation_batch_target_rounds')} ORDER BY id")
        before = cur.fetchall()
    return before


def managed_cancellation_has_bounded_sql_and_updates_only_selected_target_facts_facts_2():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,source_revision,chain_state FROM {common._table('operation_batch_target_rounds')} ORDER BY id")
        after = cur.fetchall()
    return after
