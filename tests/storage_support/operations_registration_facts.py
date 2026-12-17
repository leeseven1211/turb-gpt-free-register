"""注册收口测试的来源 Run 取证与外层事务回滚。"""
from core.storage import postgres
from core.storage.operations import runtime, store
from tests.storage_support.isolation import require_isolated


def registration_run_id(job_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {postgres.qualified('operation_runs')} "
                    "WHERE source_system='registration_jobs' AND source_id=%s", (str(job_id),))
        run = cur.fetchone()
        return int(run[0]) if run is not None else None


def finish_registration_and_abort(run_id):
    require_isolated()
    with store._connect() as conn:
        runtime.finish_run(run_id, status="success", result_summary={"ok": True}, _settlement_conn=conn)
        raise RuntimeError("故意回滚")


def registration_chain_task_id(job_id, task_type="registration"):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {postgres.qualified('operation_tasks')} "
                    "WHERE source_system='registration_chains' AND source_id=%s", (f"{job_id}:{task_type}",))
        return int(cur.fetchone()[0])


def set_task_updated_at(task_id, updated_at):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET updated_at=%s WHERE id=%s", (updated_at, int(task_id)))


def task_updated_at(task_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT updated_at FROM {postgres.qualified('operation_tasks')} WHERE id=%s", (int(task_id),))
        return cur.fetchone()[0].isoformat()
