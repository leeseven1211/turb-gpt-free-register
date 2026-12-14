"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


def task_failure_rolls_back_repair_stage_and_all_children_database_6():
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {operations._table('operation_tasks')}")
        observed_1 = cur.fetchone()['n']
    return observed_1


def cancelled_run_is_observed_before_new_generation_database_4(task):
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {operations._table('operation_runs')} SET status='cancelled' WHERE id=%s",
            (task["run"]["id"],),
        )
        cur.execute(
            f"UPDATE {operations._table('operation_tasks')} SET status='cancelled' WHERE id=%s",
            (task["id"],),
        )
