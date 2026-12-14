"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
from unittest.mock import patch
from core.bulk_operations import adapters
from core.storage import records
from core.storage.operations import bulk_retry_native, store
from tests.storage_support import bulk_record_facts
from tests.storage_support import native_retry_collection_scenario
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import record_fixtures


class NativeRetryCollectionTestsPart1:
    def setUp(self):
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        bulk_record_facts.seed_accounts( [
            {"id": index, "email": f"native-retry-{index}@example.test",
             "access_token": "isolated-at", "status": "success"}
            for index in range(1, 101)
        ])
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for name, value in (
            ("core.runtime.capabilities.account_setup_unavailable", None),
            ("core.accounts.operation_settings.completion_deployment_unavailable", None),
            ("core.codex.operation_service._deployment_unavailable", None),
            ("core.codex.operation_service._feature_ready", (True, "")),
            ("core.accounts.liveness.service.deployment_unavailable", None),
            ("core.operations.task_gateway.notify_dispatch", None),
        ):
            self.stack.enter_context(patch(name, return_value=value))

    def context(self, key):
        return {"operation_key": key, "batch_id": 900, "parameters": {},
                "config_snapshot": {"config_snapshot_revision": 12, "countries": ["JP"],
                    "auto_refresh_at_enabled": True, "password_enabled": True,
                    "plan_check_enabled": True, "twofa_enabled": True, "codex_enabled": True,
                    "refresh_at_enabled": True, "password_driver": "protocol", "twofa_driver": "protocol"}}

    def task_row(self, task_id):
        return native_retry_collection_scenario.task_row_database_1(task_id)

    def ready_retries(self, key, count=100):
        targets = [{"target_round_id": 1000 + index, "account_id": index}
                   for index in range(1, count + 1)]
        with store._connect() as conn:
            originals = adapters.submit_chunk(conn, targets, self.context(key))
            self.assertEqual({row["disposition"] for row in originals}, {"created"})
            with conn.cursor() as cur:
                cur.execute(f"""UPDATE {store._table('operation_runs')}
                    SET status='failed',completed_at=now(),
                        data=data || '{{"remote_intent":{{"kind":"remote_write"}},
                          "remote_receipt":{{"outcome":"unknown"}},"previous_only":"preserved"}}'::jsonb""")
                cur.execute(f"""UPDATE {store._table('operation_tasks')}
                    SET status='failed',target_status='failed',completed_at=now(),
                        error_code='prior_failure',data=data || '{{"task_only":"preserved"}}'::jsonb""")
                records.patch_rows_where_returning(records.ACCOUNTS,
                    changes={"plan_check_status": "failed", "live_check_status": "failed",
                             "plan_check_http_status": 503, "live_check_http_status": 503},
                    where="id=ANY(%s)", params=(list(range(1, count + 1)),), conn=conn, id_only=True)
        retries = [{**target, "target_round_id": target["target_round_id"] + 10000,
                    "source_task_id": original["task_id"], "source_run_id_snapshot": original["run_id"]}
                   for target, original in zip(targets, originals, strict=True)]
        return originals, retries

    def test_compatibility_default_claim_guards_and_rolls_back_plan_and_refresh(self):
        for key, stage, busy_reason in (
            ("plan_check", "plan_check", "plan_check_busy"),
            ("token_refresh", "live_check", "live_check_busy"),
        ):
            originals, targets = self.ready_retries(key, count=2)
            with store._connect() as conn, conn.cursor() as cur:
                busy_at = "2099-01-01T00:00:00"
                records.patch_row(records.ACCOUNTS, 2, {f'{stage}_status': 'queued', f'{stage}_queued_at': busy_at}, conn=conn)
                specs = [{
                    "target_round_id": target["target_round_id"],
                    "task_id": target["source_task_id"],
                    "account_id": target["account_id"],
                    "account": records.get_row(records.ACCOUNTS, target["account_id"], conn=conn),
                    "data": {"bulk_target_round_id": target["target_round_id"]},
                } for target in targets]
                for kwargs in ({}, {"claim_stage": None}):
                    with self.subTest(operation=key, claim_callback=kwargs):
                        with self.assertRaisesRegex(RuntimeError, "模拟重跑事务失败"), conn.transaction():
                            receipts = bulk_retry_native.retry_native_many(conn, specs, operation_key=key, **kwargs)
                            created, waiting = (receipts[target["target_round_id"]] for target in targets)
                            self.assertEqual("created", created["disposition"])
                            self.assertEqual("waiting_account", waiting["disposition"])
                            self.assertEqual(busy_reason, waiting["reason_code"])
                            self.assertIsNone(waiting["run_id"])
                            account = records.get_row(records.ACCOUNTS, 1, conn=conn)
                            self.assertEqual("queued", account[f"{stage}_status"])
                            self.assertEqual("manual_bulk", account[f"{stage}_trigger"])
                            self.assertIsNone(account[f"{stage}_http_status"])
                            cur.execute(f"SELECT data FROM {store._table('operation_runs')} WHERE id=%s",
                                        (created["run_id"],))
                            run_data = cur.fetchone()["data"]
                            if key == "token_refresh":
                                self.assertEqual(account["live_check_queued_at"], run_data["live_check_queued_at"])
                            raise RuntimeError("模拟重跑事务失败")
                        account = records.get_row(records.ACCOUNTS, 1, conn=conn)
                        self.assertEqual("failed", account[f"{stage}_status"])
                        self.assertEqual(503, account[f"{stage}_http_status"])
                        blocked = records.get_row(records.ACCOUNTS, 2, conn=conn)
                        self.assertEqual(busy_at, blocked[f"{stage}_queued_at"])
                        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')} WHERE run_no>1")
                        self.assertEqual(0, cur.fetchone()["n"])
                        cur.execute(f"SELECT last_run_id FROM {store._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id",
                                    ([item["task_id"] for item in originals],))
                        self.assertEqual([item["run_id"] for item in originals],
                                         [row["last_run_id"] for row in cur.fetchall()])

    def test_hundred_retry_targets_keep_task_identity_with_bounded_sql(self):
        from psycopg import Cursor
        for key in ("plan_check", "token_refresh", "password_setup", "twofa_setup", "account_completion", "codex_retry"):
            with self.subTest(operation=key):
                # 上一子用例只保留历史，不允许干扰本次资格判断。
                with store._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed'")
                    cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed'")
                    records.patch_rows_where_returning(records.ACCOUNTS,
                        changes={"plan_check_status": "failed", "live_check_status": "failed"},
                        where="TRUE", params=(), conn=conn, id_only=True)
                originals, targets = self.ready_retries(key)
                context = self.context(key)
                context["config_snapshot"]["config_snapshot_revision"] = 99
                statements = []
                original_execute = Cursor.execute

                def measured(cursor, query, params=None, **kwargs):
                    statements.append(str(query))
                    return original_execute(cursor, query, params, **kwargs)

                with store._connect() as conn:
                    with patch.object(Cursor, "execute", measured):
                        receipts = adapters.submit_chunk(conn, targets, context)
                    self.assertEqual({row["disposition"] for row in receipts}, {"created"})
                    self.assertEqual([row["task_id"] for row in receipts],
                                     [row["task_id"] for row in originals])
                    self.assertLessEqual(len(statements), 16, f"{key}: {len(statements)} SQL")
                    with conn.cursor() as cur:
                        cur.execute(f"""SELECT t.id AS task_id,t.last_run_id,t.status,t.error_code,
                            t.data AS task_data,r.*,old.data AS previous_data
                            FROM {store._table('operation_tasks')} t
                            JOIN {store._table('operation_runs')} r ON r.id=t.last_run_id
                            JOIN {store._table('operation_runs')} old ON old.task_id=t.id AND old.run_no=1
                            WHERE t.id=ANY(%s) ORDER BY t.account_id""",
                            ([row["task_id"] for row in originals],))
                        rows = list(cur.fetchall())
                        cur.execute(f"""SELECT count(*) AS n FROM {store._table('operation_events')}
                            WHERE run_id=ANY(%s) AND event_type='run.queued'""",
                            ([row["run_id"] for row in receipts],))
                        self.assertEqual(cur.fetchone()["n"], 100)
                    for index, row in enumerate(rows, 1):
                        self.assertEqual(row["run_no"], 2)
                        self.assertEqual(row["status"], "queued")
                        self.assertIsNone(row["error_code"])
                        self.assertEqual(row["data"]["bulk_target_round_id"], index + 11000)
                        self.assertEqual(row["task_data"]["bulk_target_round_id"], index + 1000)
                        self.assertEqual(row["data"]["config_snapshot"]["config_snapshot_revision"], 99)
                        self.assertEqual(row["previous_data"]["config_snapshot"]["config_snapshot_revision"], 12)
                        self.assertEqual(row["data"]["previous_only"], "preserved")
                        self.assertEqual(row["data"]["task_only"], "preserved")
                        self.assertNotIn("remote_intent", row["data"])
                        self.assertNotIn("remote_receipt", row["data"])
                        if key in {"plan_check", "token_refresh"}:
                            stage = "plan_check" if key == "plan_check" else "live_check"
                            account = records.get_row(records.ACCOUNTS, index, conn=conn)
                            self.assertEqual(account[f"{stage}_status"], "queued")
                            self.assertEqual(account[f"{stage}_trigger"], "manual_bulk")
                            self.assertIsNone(account[f"{stage}_http_status"])
                            if key == "token_refresh":
                                self.assertEqual(account["live_check_queued_at"],
                                                 row["data"]["live_check_queued_at"])

    def test_rejected_task_does_not_leave_stage_claim_or_new_run(self):
        originals, targets = self.ready_retries("plan_check", count=3)
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET target_status='account_deactivated' WHERE id=%s",
                        (originals[1]["task_id"],))
            records.patch_row(records.ACCOUNTS, 3, {'plan_check_status': 'queued', 'plan_check_queued_at': '2099-01-01T00:00:00'}, conn=conn)
            receipts = adapters.submit_chunk(conn, targets, self.context("plan_check"))
            self.assertEqual([row["disposition"] for row in receipts],
                             ["created", "not_executed", "waiting_account"])
            self.assertEqual(receipts[1]["reason_code"], "operation_precondition_changed")
            self.assertEqual(receipts[2]["reason_code"], "plan_check_busy")
            self.assertEqual(records.get_row(records.ACCOUNTS, 2, conn=conn)["plan_check_status"], "failed")
            cur.execute(f"SELECT task_id,run_no FROM {store._table('operation_runs')} WHERE run_no>1")
            self.assertEqual(list(cur.fetchall()), [{"task_id": originals[0]["task_id"], "run_no": 2}])

    def test_event_insert_failure_rolls_back_run_task_and_account_projection(self):
        from psycopg import Cursor
        originals, targets = self.ready_retries("token_refresh", count=3)
        original_execute = Cursor.execute

        def fail_queue_event(cursor, query, params=None, **kwargs):
            if str(query).lstrip().startswith(f"INSERT INTO {store._table('operation_events')}"):
                raise RuntimeError("isolated event failure")
            return original_execute(cursor, query, params, **kwargs)

        with self.assertRaisesRegex(RuntimeError, "isolated event failure"):
            with store._connect() as conn, patch.object(Cursor, "execute", fail_queue_event):
                adapters.submit_chunk(conn, targets, self.context("token_refresh"))
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')}")
            self.assertEqual(cur.fetchone()["n"], 3)
            cur.execute(f"SELECT last_run_id FROM {store._table('operation_tasks')} ORDER BY id")
            self.assertEqual([row["last_run_id"] for row in cur.fetchall()],
                             [row["run_id"] for row in originals])
            self.assertEqual(records.get_row(records.ACCOUNTS, 1, conn=conn)["live_check_status"], "failed")
