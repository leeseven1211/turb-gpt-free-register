"""Team 操作筛选、复用与调用方事务的独立数据夹具。"""
from contextlib import contextmanager
import json
from core import operation_task_store
from core.storage.operations import runtime
from tests.storage_support.isolation import require_isolated


def create_team_query_task(source, *, team_id=None, status="success", parent_id=None, task_type="team_sync", text=""):
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {operation_task_store._table('operation_tasks')}
            (task_uuid,source_system,source_id,task_type,target_type,requested_action,
             status,target_status,current_stage,team_id,parent_task_id,email_snapshot,data)
            VALUES (%s,'native_operations',%s,%s,'team','sync',%s,'unknown','complete',%s,%s,%s,%s::jsonb) RETURNING id""",
            (source, source, task_type, status, team_id, parent_id, text, json.dumps({"team_id": "12"})))
        return int(cur.fetchone()["id"])


def persisted_team_ids():
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT team_id FROM {operation_task_store._table('operation_tasks')} ORDER BY id")
        return [row["team_id"] for row in cur.fetchall()]


def link_reused_batch_items(new_batch, reused, other):
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {operation_task_store._table('operation_batch_items')} "
                    "(batch_id,task_id,run_id,ordinal) VALUES (%s,%s,%s,1),(%s,%s,%s,2)",
                    (new_batch["id"], reused["task_id"], reused["run_id"],
                     new_batch["id"], other["task_id"], other["run_id"]))


def set_team_task_success(task):
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation_task_store._table('operation_tasks')} SET status='success' WHERE id=%s", (task["task_id"],))
        cur.execute(f"UPDATE {operation_task_store._table('operation_runs')} SET status='success' WHERE id=%s", (task["run_id"],))


def reconcile_successful_team_child(parent, child):
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status FROM {operation_task_store._table('operation_runs')} WHERE id=%s", (parent["run_id"],))
        before = cur.fetchone()["status"]
        cur.execute(f"UPDATE {operation_task_store._table('operation_runs')} SET status='success' WHERE id=%s", (child["run_id"],))
        cur.execute(f"UPDATE {operation_task_store._table('operation_tasks')} SET status='success' WHERE id=%s", (child["task_id"],))
        runtime._reconcile_parent_task_cur(cur, parent["task_id"], child_task_id=child["task_id"])
        cur.execute(f"SELECT status FROM {operation_task_store._table('operation_runs')} WHERE id=%s", (parent["run_id"],))
        return before, cur.fetchone()["status"]


class TeamSubmissionFacts:
    def __init__(self, connection):
        self.__connection = connection

    @contextmanager
    def submission_attempt(self):
        with self.__connection.transaction():
            yield

    def create_team_batch(self):
        return operation_task_store.create_runtime_batch(batch_type="team_sync", title="Team 同步", requested_count=1,
                                                        conn=self.__connection)

    def queue_team_task(self, batch):
        from core.operations import task_gateway
        return task_gateway.submit_durable_operation(task_type="team_sync", account_id=None, email="", team_id=12,
            batch_id=batch["id"], source_id="team-rollback", conn=self.__connection, dispatch=False)

    def batch_and_task_counts(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) AS n FROM {operation_task_store._table('operation_batches')}")
            batches = cur.fetchone()["n"]
            cur.execute(f"SELECT COUNT(*) AS n FROM {operation_task_store._table('operation_tasks')}")
            return batches, cur.fetchone()["n"]

    def close(self):
        self.__connection = None


@contextmanager
def team_submission_scope():
    require_isolated()
    with operation_task_store._connect() as conn:
        facts = TeamSubmissionFacts(conn)
        try:
            yield facts
        finally:
            facts.close()
