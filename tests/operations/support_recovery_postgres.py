"""结算恢复测试的隔离数据库取证夹具。"""
from __future__ import annotations
import json
import os
import uuid
from core.storage.operations import common, permits, recovery
from tests.support_pg import PostgresTestCase
from core.storage.operations import store
from core.storage import postgres
from psycopg.rows import dict_row


class RecoveryPostgresFixture(PostgresTestCase):
    def setUp(self):
        store.reset_ready()
        store.init()
        self.domain = permits._settlement_domain()
        recovery._SETTLEMENT_RECOVERY_CURSOR.pop(self.domain.domain_id, None)

    def _claim_dead(self, *, age=901, resource=False, remote=False, task=None):
        task = task or store.create_runtime_task(
            task_type="plan_check", account_id=None, email="recovery@example.test",
            trigger="test", resource_family="recovery-test")
        run = task.get("run") or store.get_run(int(task["last_run_id"]))
        execution = uuid.uuid4().hex
        store.claim_run(int(run["id"]), execution_id=execution, worker_pid=os.getpid())
        ticket = {
            "version": 1, "domain_id": self.domain.domain_id,
            "operation_schema": self.domain.operation_schema, "permit_schema": self.domain.permit_schema,
            "run_id": int(run["id"]), "run_uuid": run["run_uuid"], "task_id": int(run["task_id"]),
            "execution_id": execution, "permit_id": uuid.uuid4().hex, "ticket_id": uuid.uuid4().hex,
            "owner": {**permits.current_owner(), "pid": 1073741823, "process_start": "dead-test-process"},
        }
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {permits._permit_table(self.domain.permit_schema)}
                (permit_id,execution_key,execution_id,run_id,task_type,owner,metadata)
                VALUES (%s,%s,%s,%s,'plan_check',%s::jsonb,%s::jsonb)""",
                (ticket["permit_id"], "operation_run:" + str(run["id"]), execution, int(run["id"]),
                 json.dumps(ticket["owner"]), json.dumps({"settlement_ticket": ticket})))
            cur.execute(f"""UPDATE {common._table('operation_runs')}
                SET heartbeat_at=now()-(%s * interval '1 second'),data=data || %s::jsonb WHERE id=%s""",
                (age, json.dumps({"remote_intent": {"kind": "remote_write", "state": "started",
                                                    "action": "synthetic"}} if remote else {}), int(run["id"])))
        if resource:
            store.register_resource(int(run["id"]), resource_type="proxy_lease",
                                    provider="synthetic", external_id="exact-old-resource")
        return ticket

    def _facts(self, ticket):
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {common._table('operation_runs')} WHERE id=%s", (ticket["run_id"],))
            run = dict(cur.fetchone())
            cur.execute(f"SELECT * FROM {permits._permit_table(self.domain.permit_schema)} WHERE permit_id=%s",
                        (ticket["permit_id"],))
            permit = dict(cur.fetchone())
            cur.execute(f"""SELECT COUNT(*) AS count FROM {common._table('operation_events')}
                WHERE run_id=%s AND event_type IN ('run.interrupted','run.attention_required')""",
                (ticket["run_id"],))
            events = cur.fetchone()["count"]
        return run, permit, events

    def _admit_account_task(self, task):
        """用真实准入事务模拟已退出进程持有的账号许可。"""
        run = task.get("run") or store.get_run(int(task["last_run_id"]))
        owner = {**permits.current_owner(), "pid": 1073741823,
                 "process_start": "dead-test-process"}
        return permits.try_admit(
            execution_key=f"operation_run:{run['id']}", task_type=task["task_type"],
            execution_id=uuid.uuid4().hex, run_id=int(run["id"]), batch_key="",
            owner=owner, metadata={},
            policy=lambda _conn: ([{
                "kind": "account",
                "key": f"{run['account_id']}:{run['resource_family']}",
                "limit": 1,
            }], 1, []),
            claim=lambda conn, execution_id: store.claim_run(
                int(run["id"]), execution_id=execution_id,
                worker_pid=owner["pid"], conn=conn),
        )
