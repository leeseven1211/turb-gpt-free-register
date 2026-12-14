"""Sub2ApiMonitorCollectionTests：repair 场景，沿用原测试类收集与夹具。"""
from unittest.mock import Mock, patch
from core.storage import sub2api
from core.storage.operations import store as operations
from tests.storage_support import integration_record_reads
from tests.storage_support import sub2api_monitor_collections_scenario
from tests.storage_support import integration_failure_injection, integration_sql_observation
from tests.storage_support import sub2api_monitor_state
from tests.storage_support import integration_private_facts


class Sub2ApiMonitorCollectionsRepairCases:
    def test_confirmed_deleted_target_survives_stale_error_snapshot_and_manual_scan(self):
        backend = "frozen-backend"
        self.seed_associated_target(0, 1)
        self.remote = self.remote[:1]
        credential = integration_record_reads.find_codex_credential_by_filename( self.names[0])
        self.assertTrue(integration_private_facts.sub2api_disconnect_target(
            credential["id"], backend, 1,
            generation=sub2api.credential_generation(credential["content"]),
        ))
        with (
            patch.object(self.monitor.client, "list_configured_account_inventory") as inventory,
            patch.object(self.monitor.client, "configured_account_exists") as exists,
        ):
            result = self.monitor._run_once(force=True)
        inventory.assert_not_called()
        exists.assert_not_called()
        self.assertEqual(result["reauth_queued"], 0)
        self.assertEqual(result["sync_queued"], 0)
        self.assertEqual(sub2api.list_jobs(backend=backend)[0]["status"], "disconnected")
        self.assertEqual(sub2api.get_repair(backend, self.ids[0])["remote_account_ids"], [])


    def test_error_scan_does_not_read_inventory_or_probe_unrelated_associations(self):
        self.seed_associated_target(0, 99)
        self.remote = self.remote[1:2]
        with (
            integration_failure_injection.association_probe() as associations,
            patch.object(self.monitor.client, "list_configured_account_inventory") as inventory,
            patch.object(self.monitor.client, "configured_account_exists") as exists,
            patch.object(self.monitor.client, "list_configured_error_accounts", return_value=self.remote) as errors,
        ):
            result = self.monitor._handle_scan(Mock(run={"data": {}}))
        associations.assert_not_called()
        inventory.assert_not_called()
        exists.assert_not_called()
        errors.assert_called_once_with(group_ids=[3], expected_backend="frozen-backend")
        self.assertEqual(result.status, "success", result.summary)
        self.assertEqual(result.summary["reauth_queued"], 1)
        self.assertEqual(sub2api.get_repair("frozen-backend", self.ids[0])["remote_account_ids"], [99])
        self.assertEqual(sub2api.list_jobs(backend="frozen-backend")[0]["status"], "cancelled")


    def test_empty_error_list_keeps_healthy_target_until_actual_sync(self):
        self.seed_associated_target(0, 99, cancelled=False)
        self.remote = []
        with (
            patch.object(self.monitor.client, "list_configured_account_inventory") as inventory,
            patch.object(self.monitor.client, "configured_account_exists") as exists,
            patch.object(self.monitor.client, "find_confirmed_replacement") as replacement,
        ):
            result = self.monitor._run_once()
        inventory.assert_not_called()
        exists.assert_not_called()
        replacement.assert_not_called()
        self.assertEqual(result["remote_errors"], 0)
        self.assertEqual(result["reauth_queued"], 0)
        self.assertEqual(result["sync_queued"], 0)
        self.assertEqual(sub2api.get_repair("frozen-backend", self.ids[0])["remote_account_ids"], [99])
        self.assertEqual(sub2api.list_jobs(backend="frozen-backend")[0]["status"], "success")


    def test_error_list_failure_preserves_classified_cause_and_association(self):
        self.seed_associated_target(0, 99)
        error = self.monitor.client.Sub2ApiSyncError("list_accounts", "sub2api_connection_failed", "连接失败")
        with patch.object(self.monitor.client, "list_configured_error_accounts", side_effect=error):
            result = self.monitor._handle_scan(Mock(run={"data": {}}))
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.summary["error_code"], "sub2api_connection_failed")
        self.assertEqual(result.summary["stage"], "list_accounts")
        self.assertEqual(result.summary["reasons"]["remote_scan_failed"], 1)
        self.assertEqual(sub2api.get_repair("frozen-backend", self.ids[0])["remote_account_ids"], [99])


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
        self.assertEqual(integration_sql_observation.operation_task_insert_count(statements), 1)
        repairs = sub2api.list_repairs("frozen-backend")
        self.assertEqual(len(repairs), 20)
        for state in repairs:
            self.assertEqual(state["stage"], "reauth_wait")
            run = integration_private_facts.operations_store_get_run(state["run_id"])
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
            credential = integration_record_reads.find_codex_credential_by_filename( self.names[index])
            targets = [100 + index, 200 + index]
            sub2api.save_repair("frozen-backend", account_id, stage="reauth_wait",
                source_generation="old-generation", remote_account_ids=targets,
                source_credential={"credential_id": credential["id"], "email": credential["email"],
                                   "account_id": f"provider-account-{index}", "user_id": f"provider-member-{index}",
                                   "targets": targets})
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

        with integration_failure_injection.fail_monitor_task_creation():
            result = self.monitor._run_once()
        self.assertEqual(result["reauth_queued"], 0, result)
        self.assertIn("repair_processing_failed", result["reasons"])
        self.assertEqual(sub2api.list_repairs("frozen-backend"), [])
        observed_1 = sub2api_monitor_collections_scenario.task_failure_rolls_back_repair_stage_and_all_children_database_6()
        self.assertEqual(observed_1, 0)


    def test_cancelled_run_is_observed_before_new_generation(self):
        account_id = self.ids[0]
        task = integration_private_facts.operations_store_create_runtime_task(task_type="codex_retry", account_id=account_id,
            email=self.remote[0]["email"], trigger="sub2api_monitor")
        sub2api.save_repair("frozen-backend", account_id, stage="reauth_wait",
            source_generation="old-generation", remote_account_ids=[99], run_id=task["run"]["id"], task_id=task["id"])
        sub2api_monitor_collections_scenario.cancelled_run_is_observed_before_new_generation_database_4(task)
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
                task = integration_private_facts.operations_store_create_runtime_task(task_type="codex_retry", account_id=account_id,
                    email=address, trigger="sub2api_monitor")
                run_id = task["run"]["id"]
                execution_id = f"scan-{changed}"
                integration_private_facts.operations_store_claim_run(run_id, execution_id=execution_id, worker_pid=123)
                event = integration_private_facts.operations_store_append_runtime_event(run_id, stage="storage", message="测试存储失败", state="failed")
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

                sub2api_monitor_state.mutate_diagnostic_fact(changed, run_id, event["id"])
                runs = self.monitor.collection_store.snapshot(backend, [account_id])["runs"]
                self.assertEqual("stale", runs[run_id]["diagnostic_state"])
                self.assertIsNone(runs[run_id]["diagnostic"])
                observer = self.monitor.diagnostics.ScanObservation("sub2api")
                observer.child_run(runs[run_id], "repair_failed", run_id=run_id, task_id=task["id"], account_id=account_id)
                child, = observer.finish({})["related_causes"]
                expected = "sub2api_account_missing" if changed == "summary" else "sub2api_auth_rejected"
                self.assertEqual((expected, None), (child["reason_code"], child.get("diagnostic_revision")))


    def test_other_resource_family_does_not_block_interactive_repair(self):
        integration_private_facts.operations_store_create_runtime_task(task_type="account_completion", account_id=self.ids[0],
            email=self.remote[0]["email"], resource_family="completion_coordinator")
        self.remote = self.remote[:1]
        result = self.monitor._run_once()
        self.assertEqual(result["reauth_queued"], 1, result)
        repair = sub2api.get_repair("frozen-backend", self.ids[0])
        self.assertEqual(integration_private_facts.operations_store_get_run(repair["run_id"])["resource_family"], "openai_interactive")
