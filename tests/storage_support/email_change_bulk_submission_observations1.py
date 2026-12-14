"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


def mixed_qualification_and_replay_do_not_create_orphan_batches_observations_11():
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT count(*) AS n FROM {operations._table("operation_batches")} WHERE batch_type=%s', ('email_change',))
        observed_1 = cur.fetchone()['n']
    return observed_1


def specs_failure_rolls_back_batch_and_all_tasks_observations_6():
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT count(*) AS n FROM {operations._table("operation_tasks")} WHERE task_type=%s', ('email_change',))
        observed_1 = cur.fetchone()['n']
        cur.execute(f'SELECT count(*) AS n FROM {operations._table("operation_batches")} WHERE batch_type=%s', ('email_change',))
        observed_2 = cur.fetchone()['n']
    return observed_1, observed_2


def concurrent_identical_requests_commit_one_original_batch_observations_5():
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT count(*) AS n FROM {operations._table("operation_batches")} WHERE batch_type=%s', ('email_change',))
        observed_1 = cur.fetchone()['n']
    return observed_1
