"""巡检集合受理在真实隔离 PostgreSQL 中保存原修复身份。"""
import importlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from unittest.mock import Mock, patch

from psycopg import Cursor, errors

from core.operations import task_gateway
from core.storage import records, sub2api
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
import unittest


class MonitorLoginMaterialTests(unittest.TestCase):
    def test_whitespace_extra_password_falls_back_to_saved_account_password(self):
        from core.integrations.sub2api.monitor_collections import password

        self.assertEqual(password({"extra_json": {"account_password": "  "}, "login_password": "fallback"}), "fallback")


class Sub2ApiMonitorCollectionTests(PostgresTestCase):
    def setUp(self):
        self.monitor = importlib.import_module("core.integrations.sub2api.monitor")
        sub2api.init()
        operations.reset_ready()
        operations.init()
        self.ids, self.names, self.remote = [], [], []
        for index in range(20):
            address = f"monitor-bulk-{index}@example.test"
            account_id = records.insert_row(records.ACCOUNTS, {
                "email": address, "email_source": "outlook", "codex_status": "success",
                "extra_json": {"account_password": "synthetic-login-password"},
            })
            name = f"codex-monitor-{index}.json"
            records.insert_row(records.CODEX_CREDENTIALS, {
                "filename": name, "email": address, "content": {
                    "email": address, "access_token": "synthetic-at", "refresh_token": "synthetic-rt",
                },
            })
            self.ids.append(account_id)
            self.names.append(name)
            self.remote.append({"id": index + 1, "email": address, "error_message": "401 unauthorized"})
        for context in (
            patch.object(task_gateway, "notify_dispatch"),
            patch.object(self.monitor.operation_service, "_dispatch"),
            patch.object(self.monitor.client, "configured_backend_identity", return_value="frozen-backend"),
            patch.object(self.monitor.client, "configured_monitor_group_ids", return_value=[3]),
            patch.object(self.monitor.client, "list_configured_error_accounts", side_effect=lambda **_: self.remote),
            patch.object(self.monitor.operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(self.monitor.operation_service, "_deployment_unavailable", return_value=None),
            patch.object(self.monitor.operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(self.monitor._cfg, "SUB2API_MONITOR_ENABLED", True),
            patch.object(self.monitor._cfg, "SUB2API_MONITOR_MAX_PER_CYCLE", 500),
        ):
            self.enterContext(context)

    def measured(self, callback):
        statements = []
        execute = Cursor.execute

        def record(cursor, query, *args, **kwargs):
            statements.append(str(query))
            return execute(cursor, query, *args, **kwargs)

        with patch.object(Cursor, "execute", record):
            result = callback()
        return result, statements

    def seed_associated_target(self, index, remote_id, *, cancelled=True):
        account_id = self.ids[index]
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.names[index])
        credential["content"]["account_id"] = f"provider-account-{index}"
        records.patch_row(records.CODEX_CREDENTIALS, credential["id"], {"content": credential["content"]})
        generation = sub2api.credential_generation(credential["content"])
        self.assertTrue(sub2api.confirm_sync(
            credential_id=credential["id"], backend="frozen-backend", generation=generation,
            remote_account_id=remote_id, count_upload=True,
        ))
        if cancelled:
            with records.transaction() as conn:
                conn.execute(
                    f"UPDATE {sub2api._table()} SET status='cancelled',stage='cancelled',dispatch_requested=FALSE "
                    "WHERE credential_id=%s AND backend=%s AND remote_account_id=%s",
                    (credential["id"], "frozen-backend", remote_id),
                )
        sub2api.save_repair(
            "frozen-backend", account_id, stage="waiting_manual" if cancelled else "idle",
            source_generation=generation, remote_account_ids=[remote_id],
            last_code="sub2api_sync_cancelled" if cancelled else "sync_complete",
        )

    def test_confirmed_deleted_cancelled_target_survives_stale_error_snapshot_and_manual_scan(self):
        backend = "frozen-backend"
        self.seed_associated_target(0, 1)
        self.seed_associated_target(1, 1)
        self.remote = [{**self.remote[0]}, {**self.remote[1], "id": 1}]
        credential_ids = [
            records.get_row_by(records.CODEX_CREDENTIALS, "filename", filename)["id"]
            for filename in self.names[:2]
        ]
        with (
            patch.object(self.monitor.client, "list_configured_account_inventory", return_value={}) as inventory,
            patch.object(self.monitor.client, "configured_account_exists", return_value=False) as exists,
            patch.object(records, "list_rows", wraps=records.list_rows) as read_credentials,
        ):
            result = self.monitor._run_once()
            inventory.assert_called_once_with(expected_backend=backend)
            exists.assert_called_once_with(1, expected_backend=backend)
            read_credentials.assert_called_once_with(
                records.CODEX_CREDENTIALS, where="id=ANY(%s)", params=(credential_ids,),
            )
            self.assertEqual(result["reasons"].get("sub2api_remote_deleted"), 2, result)
            self.assertEqual(self.monitor._run_once(force=True)["reauth_queued"], 0)
        self.assertEqual(result["reauth_queued"], 0)
        self.assertEqual(result["sync_queued"], 0)
        self.assertEqual(
            [(1, "disconnected", "sub2api_remote_deleted")] * 2,
            [(row["remote_account_id"], row["status"], row["error_code"])
             for row in sub2api.list_jobs(backend=backend)],
        )
        for account_id in self.ids[:2]:
            repair = sub2api.get_repair(backend, account_id)
            self.assertEqual(repair["remote_account_ids"], [])
            self.assertEqual(repair["disconnected_targets"], [1])
            self.assertEqual(repair["last_code"], "sub2api_remote_deleted")
            self.assertFalse(repair.get("manual_requested"))

    def test_presence_probe_failure_keeps_association_and_other_anomalies_continue(self):
        self.seed_associated_target(0, 99)
        self.remote = self.remote[1:2]
        error = self.monitor.client.Sub2ApiSyncError("resolve_account", "sub2api_timeout", "查询超时")
        with (
            patch.object(self.monitor.client, "list_configured_account_inventory", return_value={2: self.remote[0]["email"]}),
            patch.object(self.monitor.client, "configured_account_exists", side_effect=error) as exists,
        ):
            result = self.monitor._run_once()
        self.assertEqual(result["reauth_queued"], 1, result)
        exists.assert_called_once_with(99, expected_backend="frozen-backend")
        self.assertEqual(sub2api.get_repair("frozen-backend", self.ids[0])["remote_account_ids"], [99])
        self.assertEqual(sub2api.list_jobs(backend="frozen-backend")[0]["status"], "cancelled")

    def test_unavailable_inventory_never_probes_or_unlinks_old_target(self):
        self.seed_associated_target(0, 99)
        self.remote = self.remote[1:2]
        error = self.monitor.client.Sub2ApiSyncError("list_accounts", "sub2api_http_error", "查询失败")
        with (
            patch.object(self.monitor.client, "list_configured_account_inventory", side_effect=error) as inventory,
            patch.object(self.monitor.client, "configured_account_exists") as exists,
        ):
            result = self.monitor._handle_scan(Mock(run={"data": {}}))
        inventory.assert_called_once_with(expected_backend="frozen-backend")
        exists.assert_not_called()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.summary["reasons"]["remote_account_inventory_failed"], 1)
        self.assertEqual(result.summary["reauth_queued"], 1)
        self.assertEqual(sub2api.get_repair("frozen-backend", self.ids[0])["remote_account_ids"], [99])
        self.assertEqual(sub2api.list_jobs(backend="frozen-backend")[0]["status"], "cancelled")

    def test_unavailable_local_association_inventory_fails_scan_receipt_but_repairs_continue(self):
        self.remote = self.remote[1:2]
        with (
            patch.object(sub2api, "list_association_targets", side_effect=RuntimeError("测试存储读取失败")),
            patch.object(self.monitor.client, "list_configured_account_inventory") as inventory,
        ):
            result = self.monitor._handle_scan(Mock(run={"data": {}}))
        inventory.assert_not_called()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.summary["error_code"], "sub2api_association_read_failed")
        self.assertEqual(result.summary["stage"], "read_associations")
        self.assertEqual(result.summary["reasons"]["local_association_state_unavailable"], 1)
        self.assertEqual(result.summary["reauth_queued"], 1)

    def test_target_outside_anomaly_scope_remains_associated_when_in_full_inventory(self):
        self.seed_associated_target(0, 99)
        self.remote = []
        with (
            patch.object(self.monitor.client, "list_configured_account_inventory", return_value={99: "monitor-bulk-0@example.test"}),
            patch.object(self.monitor.client, "configured_account_exists") as exists,
            patch.object(records, "list_rows", wraps=records.list_rows) as read_credentials,
        ):
            self.monitor._run_once()
        exists.assert_not_called()
        read_credentials.assert_not_called()
        self.assertEqual(sub2api.get_repair("frozen-backend", self.ids[0])["remote_account_ids"], [99])
        self.assertEqual(sub2api.list_jobs(backend="frozen-backend")[0]["status"], "cancelled")

    def test_confirmed_replacement_queues_only_the_new_target_when_credentials_are_redacted(self):
        self.seed_associated_target(0, 99, cancelled=False)
        self.remote = []
        inventory = {100: "monitor-bulk-0@example.test", 101: "unrelated@example.test"}
        candidate = self.monitor.client.ReplacementCandidate(100, credentials_confirmed=False)
        with (
            patch.object(self.monitor.client, "list_configured_account_inventory", return_value=inventory),
            patch.object(self.monitor.client, "configured_account_exists", return_value=False),
            patch.object(self.monitor.client, "find_confirmed_replacement", return_value=candidate) as find_replacement,
        ):
            result = self.monitor._run_once()
        self.assertEqual(find_replacement.call_args.args[1], 99)
        self.assertEqual(find_replacement.call_args.kwargs["account_inventory"], {100: "monitor-bulk-0@example.test"})
        self.assertEqual(result["reauth_queued"], 0)
        self.assertNotIn("sub2api_remote_deleted", result["reasons"])
        repair = sub2api.get_repair("frozen-backend", self.ids[0])
        self.assertEqual(repair["remote_account_ids"], [100])
        self.assertEqual(repair["superseded_targets"], {"99": 100})
        jobs = {row["remote_account_id"]: row for row in sub2api.list_jobs(backend="frozen-backend")}
        self.assertEqual(jobs[99]["status"], "superseded")
        self.assertIn(jobs[100]["status"], {"pending", "queued"})

    def test_scan_batches_local_reads_repairs_and_oauth_admission(self):
        with (
            patch.object(self.monitor.db, "get_account_by_email", side_effect=AssertionError("single account read")),
            patch.object(self.monitor.db, "get_account", side_effect=AssertionError("single account read")),
            patch.object(self.monitor.db, "read_codex_credential", side_effect=AssertionError("single credential read")),
            patch.object(self.monitor.operation_service, "enqueue_oauth", side_effect=AssertionError("single OAuth admission")),
        ):
            result, statements = self.measured(self.monitor._run_once)
        self.assertEqual(result["reauth_queued"], 20, result)
        self.assertEqual(result["processed"], 20)
        self.assertLess(len(statements), 60, statements)
        self.assertEqual(sum("INSERT INTO" in query and "operation_tasks" in query for query in statements), 1)
        repairs = sub2api.list_repairs("frozen-backend")
        self.assertEqual(len(repairs), 20)
        for state in repairs:
            self.assertEqual(state["stage"], "reauth_wait")
            run = operations.get_run(state["run_id"])
            self.assertEqual(run["task_type"], "codex_retry")
            self.assertEqual(run["trigger"], "sub2api_monitor")
            self.assertEqual(run["data"]["sub2api_targets"], {
                "backend_identity": "frozen-backend", "remote_account_ids": state["remote_account_ids"],
            })
            self.assertNotIn("synthetic-", str(run["data"]))
        again = self.monitor._run_once()
        self.assertEqual(again["reauth_queued"], 0)
        self.assertEqual(again["reasons"]["repair_in_progress"], 20)

    def test_sync_continuation_queues_original_targets_with_collection_writes(self):
        self.remote = []
        for index, account_id in enumerate(self.ids):
            sub2api.save_repair("frozen-backend", account_id, stage="reauth_wait",
                source_generation="old-generation", remote_account_ids=[100 + index, 200 + index])
        with (
            patch.object(self.monitor.jobs, "queue_sync", side_effect=AssertionError("single sync admission")),
            patch.object(self.monitor.db, "read_codex_credential", side_effect=AssertionError("single credential read")),
        ):
            result, statements = self.measured(lambda: self.monitor._run_once(continuation_only=True))
        self.assertEqual(result["sync_queued"], 20, result)
        self.assertLess(len(statements), 70, statements)
        jobs = sub2api.list_jobs(backend="frozen-backend")
        self.assertEqual(len(jobs), 40)
        for job in jobs:
            self.assertEqual(job["backend"], "frozen-backend")
            self.assertIn(job["remote_account_id"], {100 + self.ids.index(job["account_id"]),
                                                    200 + self.ids.index(job["account_id"])})
            self.assertGreater(job["credential_id"], 0)
        # 同账号的第二个远端目标保留为 pending；一次仅占一份账号执行资格。
        self.assertEqual(sum(job["status"] == "queued" for job in jobs), 20)
        self.assertEqual(sum(job["status"] == "pending" for job in jobs), 20)

    def test_task_failure_rolls_back_repair_stage_and_all_children(self):
        from core.storage.operations import bulk_submission

        with patch.object(bulk_submission, "create_specs", side_effect=RuntimeError("synthetic storage failure")):
            result = self.monitor._run_once()
        self.assertEqual(result["reauth_queued"], 0, result)
        self.assertIn("repair_processing_failed", result["reasons"])
        self.assertEqual(sub2api.list_repairs("frozen-backend"), [])
        with operations._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {operations._table('operation_tasks')}")
            self.assertEqual(cur.fetchone()["n"], 0)

    def test_cancelled_run_is_observed_before_new_generation(self):
        account_id = self.ids[0]
        task = operations.create_runtime_task(task_type="codex_retry", account_id=account_id,
            email=self.remote[0]["email"], trigger="sub2api_monitor")
        sub2api.save_repair("frozen-backend", account_id, stage="reauth_wait",
            source_generation="old-generation", remote_account_ids=[99], run_id=task["run"]["id"], task_id=task["id"])
        with operations._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operations._table('operation_runs')} SET status='cancelled' WHERE id=%s",
                        (task["run"]["id"],))
            cur.execute(f"UPDATE {operations._table('operation_tasks')} SET status='cancelled' WHERE id=%s",
                        (task["id"],))
        self.remote = []
        result = self.monitor._run_once(continuation_only=True)
        self.assertEqual(result["reauth_queued"], 0)
        self.assertEqual(result["sync_queued"], 0)
        self.assertEqual(result["reasons"]["repair_cancelled"], 1)
        self.assertEqual(sub2api.list_jobs(backend="frozen-backend"), [])
        self.assertEqual(sub2api.get_repair("frozen-backend", account_id)["stage"], "waiting_manual")

    def test_scan_child_diagnostic_validity_uses_current_summary_and_evidence(self):
        account_id = self.ids[0]
        backend = "frozen-backend"
        address = self.remote[0]["email"]
        for changed in ("summary", "evidence"):
            with self.subTest(changed=changed):
                task = operations.create_runtime_task(task_type="codex_retry", account_id=account_id,
                    email=address, trigger="sub2api_monitor")
                run_id = task["run"]["id"]
                execution_id = f"scan-{changed}"
                operations.claim_run(run_id, execution_id=execution_id, worker_pid=123)
                event = operations.append_runtime_event(run_id, stage="storage", message="测试存储失败", state="failed")
                operations.finish_run(
                    run_id, status="failed", execution_id=execution_id, error="测试存储失败",
                    result_summary={"cause_code": "sub2api_auth_rejected"},
                    diagnostic={"primary": {"reason_code": "internal.storage", "evidence": {
                        "source": "structured", "refs": [{"kind": "event", "event_id": str(event["id"])}],
                    }}},
                )
                sub2api.save_repair(backend, account_id, stage="reauth_wait", source_generation="old-generation",
                    remote_account_ids=[99], run_id=run_id, task_id=task["id"])
                runs = self.monitor.collection_store.snapshot(backend, [account_id])["runs"]
                self.assertEqual("ready", runs[run_id]["diagnostic_state"])
                observer = self.monitor.diagnostics.ScanObservation("sub2api")
                observer.child_run(runs[run_id], "repair_failed", run_id=run_id, task_id=task["id"], account_id=account_id)
                child, = observer.finish({})["related_causes"]
                self.assertEqual(("internal.storage", 1), (child["reason_code"], child["diagnostic_revision"]))

                with operations._connect() as conn:
                    if changed == "summary":
                        conn.execute(f"UPDATE {operations._table('operation_runs')} SET "
                                     "result_summary=jsonb_build_object('cause_code','sub2api_account_missing') "
                                     "WHERE id=%s", (run_id,))
                    else:
                        conn.execute(f"UPDATE {operations._table('operation_events')} SET message='证据更新' WHERE id=%s",
                                     (event["id"],))
                runs = self.monitor.collection_store.snapshot(backend, [account_id])["runs"]
                self.assertEqual("stale", runs[run_id]["diagnostic_state"])
                self.assertIsNone(runs[run_id]["diagnostic"])
                observer = self.monitor.diagnostics.ScanObservation("sub2api")
                observer.child_run(runs[run_id], "repair_failed", run_id=run_id, task_id=task["id"], account_id=account_id)
                child, = observer.finish({})["related_causes"]
                expected = "sub2api_account_missing" if changed == "summary" else "sub2api_auth_rejected"
                self.assertEqual((expected, None), (child["reason_code"], child.get("diagnostic_revision")))

    def test_other_resource_family_does_not_block_interactive_repair(self):
        operations.create_runtime_task(task_type="account_completion", account_id=self.ids[0],
            email=self.remote[0]["email"], resource_family="completion_coordinator")
        self.remote = self.remote[:1]
        result = self.monitor._run_once()
        self.assertEqual(result["reauth_queued"], 1, result)
        repair = sub2api.get_repair("frozen-backend", self.ids[0])
        self.assertEqual(operations.get_run(repair["run_id"])["resource_family"], "openai_interactive")

    def test_deactivated_sync_owner_is_not_admitted(self):
        from core.storage import sub2api_monitor

        account_id = self.ids[0]
        records.patch_row(records.ACCOUNTS, account_id, {"codex_status": "deactivated"})
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.names[0])
        sub2api.queue(self.names[0], backend="frozen-backend",
            generation=sub2api.credential_generation(credential["content"]), credential_id=credential["id"],
            account_id=account_id, email=self.remote[0]["email"], remote_account_ids=[99], trigger="sub2api_monitor")
        result = sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True)
        self.assertEqual(result["queued"], 0)
        row = sub2api.list_jobs(backend="frozen-backend")[0]
        self.assertEqual(row["error_code"], "account_deactivated")
        self.assertIsNone(row["run_id"])

    def test_busy_account_lock_does_not_wait_while_holding_sync_job(self):
        from core.storage import sub2api_monitor

        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.names[0])
        sub2api.queue(self.names[0], backend="frozen-backend",
            generation=sub2api.credential_generation(credential["content"]), credential_id=credential["id"],
            account_id=self.ids[0], email=self.remote[0]["email"], remote_account_ids=[99], trigger="sub2api_monitor")
        with ThreadPoolExecutor(max_workers=1) as executor:
            with records.transaction() as conn:
                records.get_row(records.ACCOUNTS, self.ids[0], conn=conn, for_update=True)
                future = executor.submit(sub2api_monitor.enqueue_due_many, "frozen-backend", include_retries=True)
                result = future.result(timeout=3)
                self.assertEqual(result["queued"], 0)
        row = sub2api.list_jobs(backend="frozen-backend")[0]
        self.assertEqual(row["status"], "pending")
        self.assertIsNone(row["run_id"])
        self.assertEqual(sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True)["queued"], 1)

    def test_collection_queue_never_revives_superseded_target_for_new_generation(self):
        from core.storage import sub2api_monitor

        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.names[0])
        old = sub2api.queue(self.names[0], backend="frozen-backend",
            generation="old-generation", credential_id=credential["id"],
            account_id=self.ids[0], email=self.remote[0]["email"],
            remote_account_ids=[99], trigger="sub2api_monitor")[0]
        with records.transaction() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {sub2api._table()} SET status='superseded',stage='superseded',"
                        "dispatch_requested=FALSE,error_code='sub2api_target_replaced' WHERE id=%s", (old["id"],))
        for generation in ("old-generation", "new-generation"):
            with self.subTest(generation=generation):
                with records.transaction() as conn:
                    sub2api_monitor.queue_sync_many(conn, "frozen-backend", [{
                        "account_id": self.ids[0], "email": self.remote[0]["email"],
                        "filename": self.names[0], "credential_id": credential["id"],
                        "generation": generation, "remote_account_ids": [99],
                    }])
                row = sub2api.list_jobs(backend="frozen-backend")[0]
                self.assertEqual(
                    ("superseded", "superseded", "old-generation", False, "sub2api_target_replaced"),
                    (row["status"], row["stage"], row["generation"],
                     row["dispatch_requested"], row["error_code"]),
                )

    def test_collection_save_applies_stored_replacements_to_stale_snapshot(self):
        from core.storage import sub2api_monitor

        sub2api.save_repair("frozen-backend", self.ids[0], remote_account_ids=[7, 9])
        sub2api.save_repair("frozen-backend", self.ids[0], superseded_targets={"7": 8})
        with records.transaction() as conn:
            sub2api_monitor.save_repairs(conn, "frozen-backend", {
                self.ids[0]: {"stage": "sync_wait", "remote_account_ids": [7, 9],
                              "superseded_targets": {"9": 10}},
                self.ids[1]: {"stage": "sync_wait", "remote_account_ids": [11, 12, 11],
                              "superseded_targets": {"11": 12}},
            })
        first = sub2api.get_repair("frozen-backend", self.ids[0])
        self.assertEqual([8, 10], first["remote_account_ids"])
        self.assertEqual({"7": 8, "9": 10}, first["superseded_targets"])
        second = sub2api.get_repair("frozen-backend", self.ids[1])
        self.assertEqual([12], second["remote_account_ids"])
        self.assertEqual({"11": 12}, second["superseded_targets"])

    def test_collection_save_flattens_replacement_chain_without_losing_prior_mapping(self):
        from core.storage import sub2api_monitor

        sub2api.save_repair("frozen-backend", self.ids[0],
                           remote_account_ids=[7, 8, 10], superseded_targets={"7": 8})
        with records.transaction() as conn:
            sub2api_monitor.save_repairs(conn, "frozen-backend", {
                self.ids[0]: {"remote_account_ids": [7, 8, 10],
                              "superseded_targets": {"8": 9}},
            })
        state = sub2api.get_repair("frozen-backend", self.ids[0])
        self.assertEqual([9, 10], state["remote_account_ids"])
        self.assertEqual({"7": 9, "8": 9}, state["superseded_targets"])

    def concurrent_collection_flushes(self, *, backend="frozen-backend", status="queued", cancelled_run=False):
        from core.storage import sub2api_monitor

        intents = []
        for index in range(2):
            credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.names[index])
            generation = sub2api.credential_generation(credential["content"])
            original = sub2api.queue(self.names[index], backend=backend,
                generation=generation, credential_id=credential["id"],
                account_id=self.ids[index], email=self.remote[index]["email"],
                remote_account_ids=[90 + index], trigger="sub2api_monitor")[0]
            run_id = None
            if cancelled_run:
                task = operations.create_runtime_task(task_type="sub2api_sync",
                    account_id=self.ids[index], email=self.remote[index]["email"])
                run_id = task["run"]["id"]
                with records.transaction() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {operations._table('operation_runs')} SET status='cancelled' WHERE id=%s",
                                (run_id,))
                    cur.execute(f"UPDATE {operations._table('operation_tasks')} SET status='cancelled' WHERE id=%s",
                                (task["id"],))
            with records.transaction() as conn, conn.cursor() as cur:
                # 本轮新增目标会先持有旧 Job 锁；全局扫描随后负责旧后端、取消或失联 Run。
                cur.execute(f"UPDATE {sub2api._table()} SET status=%s,stage=%s,run_id=%s WHERE id=%s",
                            (status, status, run_id, original["id"]))
            intents.append({
                "account_id": self.ids[index], "email": self.remote[index]["email"],
                "filename": self.names[index], "credential_id": credential["id"],
                "generation": generation, "remote_account_ids": [90 + index, 100 + index],
            })
        both_locked = Barrier(2)

        def flush(item):
            try:
                with records.transaction() as conn, conn.cursor() as cur:
                    cur.execute("SET LOCAL lock_timeout='5s'")
                    sub2api_monitor.queue_sync_many(conn, backend, [item])
                    both_locked.wait(timeout=5)
                    return sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True, conn=conn)
            except errors.DeadlockDetected:
                return {"error": "deadlock"}

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(flush, item) for item in intents]
            results = [future.result(timeout=12) for future in futures]
        self.assertTrue(all("error" not in result for result in results), results)
        rows = sub2api.list_jobs(backend=backend)
        self.assertEqual(4, len(rows))
        return rows

    def test_concurrent_collection_flushes_recover_jobs_without_cross_account_deadlock(self):
        rows = self.concurrent_collection_flushes()
        self.assertEqual(2, sum(row["status"] == "queued" for row in rows))
        self.assertEqual(2, sum(row["status"] == "pending" for row in rows))

    def test_concurrent_collection_flushes_cancel_jobs_without_cross_account_deadlock(self):
        rows = self.concurrent_collection_flushes(cancelled_run=True)
        self.assertEqual(2, sum(row["status"] == "cancelled" for row in rows))
        self.assertEqual(2, sum(row["status"] == "queued" for row in rows))

    def test_concurrent_collection_flushes_block_old_backend_without_cross_account_deadlock(self):
        rows = self.concurrent_collection_flushes(backend="previous-backend", status="pending")
        self.assertTrue(all(row["status"] == "blocked_backend" for row in rows), rows)

    def test_job_unlocked_after_cancel_sweep_never_revives_cancelled_run(self):
        from core.storage import sub2api_monitor

        for index, (status, run_status) in enumerate(
            (job_status, terminal)
            for job_status in ("queued", "pending", "blocked_backend")
            for terminal in ("cancelled", "stopped", "terminated")
        ):
            with self.subTest(status=status, run_status=run_status):
                credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.names[index])
                old = sub2api.queue(self.names[index], backend="frozen-backend",
                    generation=sub2api.credential_generation(credential["content"]), credential_id=credential["id"],
                    account_id=self.ids[index], email=self.remote[index]["email"],
                    remote_account_ids=[90 + index], trigger="sub2api_monitor")[0]
                task = operations.create_runtime_task(task_type="sub2api_sync",
                    account_id=self.ids[index], email=self.remote[index]["email"])
                with records.transaction() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {operations._table('operation_runs')} SET status=%s WHERE id=%s",
                                (run_status, task["run"]["id"]))
                    cur.execute(f"UPDATE {operations._table('operation_tasks')} SET status=%s WHERE id=%s",
                                (run_status, task["id"]))
                    cur.execute(f"UPDATE {sub2api._table()} SET status=%s,run_id=%s WHERE id=%s",
                                (status, task["run"]["id"], old["id"]))
                locked, release, unlocked = Event(), Event(), Event()

                def hold_job():
                    try:
                        with records.transaction() as conn, conn.cursor() as cur:
                            cur.execute(f"SELECT id FROM {sub2api._table()} WHERE id=%s FOR UPDATE", (old["id"],))
                            locked.set()
                            if not release.wait(timeout=5):
                                raise AssertionError("cancel sweep did not finish")
                    finally:
                        unlocked.set()

                execute = Cursor.execute

                def release_after_cancel(cursor, query, *args, **kwargs):
                    result = execute(cursor, query, *args, **kwargs)
                    if "SET status='cancelled'" in str(query):
                        release.set()
                        if not unlocked.wait(timeout=5):
                            raise AssertionError("job lock was not released")
                    return result

                with ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(hold_job)
                    self.assertTrue(locked.wait(timeout=5))
                    try:
                        with patch.object(Cursor, "execute", release_after_cancel), records.transaction() as conn:
                            result = sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True, conn=conn)
                    finally:
                        release.set()
                    future.result(timeout=5)
                self.assertEqual(0, result["queued"], result)
                row = next(row for row in sub2api.list_jobs(backend="frozen-backend") if row["id"] == old["id"])
                self.assertEqual((status, task["run"]["id"]), (row["status"], row["run_id"]))
                # 未复活的 Job 留待下一轮取消扫描收口。
                sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True)
                row = next(row for row in sub2api.list_jobs(backend="frozen-backend") if row["id"] == old["id"])
                self.assertEqual("cancelled", row["status"])
