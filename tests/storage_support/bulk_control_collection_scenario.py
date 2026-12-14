"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import uuid
from core.storage.operations import bulk_runtime, store
from tests.storage_support.isolation import require_isolated


def external_blocker_run_is_not_cancelled_database_5(blocker, target):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {store._table('operation_batch_run_links')}
            (target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation)
            VALUES (%s,%s,%s,%s,%s,'blocker',1,'external_blocker')""",
            (target["id"], blocker["task_id"], blocker["id"], blocker["task_id"], blocker["id"]))


def stop_running_is_cooperative_and_retains_lease_database_5(runs):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {store._table('account_operation_leases')}
            (account_id,resource_family,run_id,lease_token,expires_at)
            VALUES (1,'control-test',%s,%s,now()+interval '5 minutes')""",
            (runs[0]["id"], uuid.uuid4().hex))


def many_fact_hook_deduplicates_ids_and_waits_for_current_parent_receipt_database_10(dependency_id, run, target):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_task_dependencies')} SET payload=%s::jsonb WHERE id=%s",
            (store._json({"parent_run_id": run["id"]}), dependency_id))
        bulk_runtime.record_managed_changes_many(conn, [target["id"]])
