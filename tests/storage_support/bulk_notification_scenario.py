"""受管目标通知的隔离事务、故障注入和多连接等待断言。"""
from contextlib import contextmanager
from time import monotonic, sleep
from unittest.mock import patch

from core.storage.operations import bulk, bulk_execution, store
from tests.storage_support.isolation import require_isolated


def replay_child(parent, child_run_id):
    require_isolated()
    with store._connect() as conn:
        return bulk.inherit_managed_run(conn, child_run_id, source_run_id=parent["id"],
                                        parent_task_id=parent["task_id"], step_key="password_setup")


@contextmanager
def abort_after_inheritance():
    require_isolated()
    with patch.object(bulk_execution, "project_target_round", side_effect=RuntimeError("继承后回滚")):
        yield


@contextmanager
def hold_target(batch_id, target_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_backend_pid() AS pid")
        pid = cur.fetchone()["pid"]
        cur.execute(f"SELECT batch_id FROM {store._table('operation_batch_controls')} WHERE batch_id=%s FOR UPDATE",
                    (batch_id,))
        cur.execute(f"SELECT id FROM {store._table('operation_batch_target_rounds')} WHERE id=%s FOR UPDATE",
                    (target_id,))

        def blocked():
            deadline = monotonic() + 4
            while monotonic() < deadline:
                cur.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE datname=current_database() "
                            "AND %s=ANY(pg_blocking_pids(pid))) AS waiting", (pid,))
                if cur.fetchone()["waiting"]:
                    return True
                sleep(.02)
            return False

        yield blocked
