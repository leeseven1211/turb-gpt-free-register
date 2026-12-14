"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import runtime
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def make_pair_database_3(child, child_status, parent, parent_status):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {store._table('operation_tasks')}
            SET status=%s,completed_at=now(),error_code='parent_prior_code' WHERE id=%s""",
            (parent_status, parent["id"]))
        cur.execute(f"""UPDATE {store._table('operation_runs')}
            SET status=%s,completed_at=now(),result_summary='{{"old_audit":"retained"}}'::jsonb WHERE id=%s""",
            (parent_status, parent["run"]["id"]))
        cur.execute(f"""UPDATE {store._table('operation_tasks')}
            SET parent_task_id=%s,status=%s WHERE id=%s""", (parent["id"], child_status, child["id"]))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s",
                    (child_status, child["run"]["id"]))


def replace_generation_database_1(observed, parent, run_locked, runtime):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_runs')} WHERE id=%s FOR UPDATE",
                    (parent["run"]["id"],))
        run_locked.set()
        if not observed.wait(10):
            raise RuntimeError("reconciler did not observe parent")
        replacement = runtime._insert_runtime_run(cur, task_id=parent["id"], run_no=2,
            source_system="native_operations", account_id=None, batch_id=None,
            resource_family="completion_coordinator", task_uuid=parent["task_uuid"],
            data={"new_generation": True}, initial_status="waiting")
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET last_run_id=%s WHERE id=%s",
                    (replacement["id"], parent["id"]))
        return replacement["id"]
