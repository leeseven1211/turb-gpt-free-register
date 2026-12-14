"""停止 Codex 的集合取消事实、状态竞争及事务边界。"""
import uuid
from unittest.mock import patch


from core.codex import bulk_submission as service
from core.bulk_operations import adapters
from core.storage.operations import bulk, bulk_runtime, schema
from tests.support_pg import PostgresTestCase
from tests.storage_support import integration_failure_injection
from tests.storage_support import other_records, codex_cancellation_races, integration_sql_observation
from tests.storage_support import codex_cancellation_collection_facts as db_facts
from tests.storage_support import codex_cancellation_collection_scenario
from tests.storage_support import integration_private_facts
from tests.storage_support import codex_cancellation_collection_transactions


class CodexCancellationCollectionTests(PostgresTestCase):
    def setUp(self):
        other_records.seed_accounts( [
            {"id": number, "email": f"stop-{number}@example.test"} for number in range(1, 23)
        ])
        schema.init_operation_schema()

    def create_runs(self, account_ids):
        runs = codex_cancellation_collection_transactions.create_runs_database_1(account_ids)
        return runs

    def test_cancel_sql_is_bounded_for_twenty_runs_and_does_not_call_single_cancel(self):
        self.create_runs(list(range(1, 22)))
        counts = []
        for ids in ([1], list(range(2, 22))):
            queries = []
            with integration_sql_observation.capture(queries), \
                 patch("core.storage.operations.runtime.request_run_cancel", side_effect=AssertionError("single cancel")):
                result = service.cancel_reauthorization(account_ids=ids)
            self.assertEqual(len(ids), result["stopped_count"])
            counts.append(len(queries))
        self.assertEqual(counts[0], counts[1])
        self.assertLessEqual(counts[1], 14)
        print(f"Codex 同批取消 SQL：1 Run={counts[0]}，20 Runs={counts[1]}")

    def test_cancel_sql_is_bounded_across_twenty_distinct_batches(self):
        for number in range(1, 22):
            self.create_runs([number])
        counts = []
        for ids in ([1], list(range(2, 22))):
            queries = []
            with integration_sql_observation.capture(queries):
                result = service.cancel_reauthorization(account_ids=ids)
            self.assertEqual(len(ids), result["stopped_count"])
            counts.append(len(queries))
        self.assertEqual(counts[0], counts[1])
        print(f"Codex 跨批取消 SQL：1 batch={counts[0]}，20 batches={counts[1]}")
        batches = db_facts.cancel_sql_is_bounded_across_twenty_distinct_batches_facts()
        self.assertEqual([("stopped", 1)] * 21, [(row["status"], row["cancelled_count"]) for row in batches])

    def test_email_resolution_does_not_cancel_other_accounts_with_the_same_email(self):
        runs = self.create_runs([1, 2])
        other_records.update_account( 1, {"email": "Duplicate@example.test"})
        other_records.update_account( 2, {"email": "duplicate@example.test"})
        result = service.cancel_reauthorization(emails=["duplicate@example.test"])
        self.assertEqual(1, result["stopped_count"])
        self.assertEqual(2, result["stopped"][0]["id"])
        self.assertEqual(["queued", "cancelled"], [
            integration_private_facts.operations_store_get_run(run["run_id"])["status"] for run in runs
        ])

    def test_mixed_queued_and_active_preserves_remote_evidence_and_flags_existing_leases(self):
        runs = self.create_runs([1, 2, 3])
        evidence = {"remote_intent": {"kind": "remote_write", "state": "started"},
                    "remote_receipt": {"state": "request_unknown"}}
        db_facts.mixed_queued_and_active_preserves_remote_evidence_and_flags_existing_leases_fixture(evidence, runs)
        result = service.cancel_reauthorization(account_ids=[1, 2])
        self.assertEqual(2, result["stopped_count"])
        self.assertEqual([False, True], [item["running"] for item in result["stopped"]])
        self.assertEqual(["cancelled", "cancelling", "queued"], [
            integration_private_facts.operations_store_get_run(item["run_id"])["status"] for item in runs
        ])
        active = integration_private_facts.operations_store_get_run(runs[1]["run_id"])
        self.assertEqual(evidence, {key: active["data"][key] for key in evidence})
        self.assertIsNone(active["completed_at"])
        self.assertIsNotNone(active["started_at"])
        events, observed_1, observed_2 = codex_cancellation_collection_scenario.mixed_queued_and_active_preserves_remote_evidence_and_flags_existing_leases_database_12()
        self.assertIsNotNone(observed_1)
        self.assertEqual('fixture-stop-lease', observed_2)
        self.assertEqual([
            (runs[0]["run_id"], {"previous_status": "queued", "status": "cancelled"}),
            (runs[1]["run_id"], {"previous_status": "running", "status": "cancelling"}),
        ], [(event["run_id"], event["detail"]) for event in events])

    def test_status_changes_and_late_runs_are_skipped_without_new_cancel_events(self):
        original = self.create_runs([1, 2])
        late_runs = []

        with codex_cancellation_races.changed_runs_during_prefetch(original, late_runs):
            result = service.cancel_reauthorization(account_ids=[1, 2])
        self.assertEqual(0, result["stopped_count"])
        self.assertEqual(["run_state_changed"] * 2, [item["reason_code"] for item in result["skipped"]])
        self.assertEqual("queued", integration_private_facts.operations_store_get_run(late_runs[0]["id"])["status"])
        observed_1 = codex_cancellation_collection_scenario.status_changes_and_late_runs_are_skipped_without_new_cancel_events_database_9()
        self.assertEqual(0, observed_1)

    def test_shared_cancel_preserves_per_run_reasons_and_terminal_idempotence(self):
        runs = self.create_runs([1, 2, 3])
        result = codex_cancellation_collection_transactions.shared_cancel_preserves_per_run_reasons_and_terminal_idempotence_database_2(runs)
        self.assertEqual("success", result[runs[2]["run_id"]]["status"])
        self.assertFalse(result[runs[2]["run_id"]].get("cancel_skipped"))
        self.assertEqual(["reason-one", "reason-two", None], [
            integration_private_facts.operations_store_get_run(run["run_id"])["cancel_reason"] for run in runs
        ])
        observed_1 = codex_cancellation_collection_scenario.shared_cancel_preserves_per_run_reasons_and_terminal_idempotence_database_6()
        self.assertEqual(['reason-one', 'reason-two'], observed_1)

    def test_shared_cancel_uses_native_event_source_for_empty_historical_source(self):
        run = self.create_runs([1])[0]
        observed_1 = codex_cancellation_collection_scenario.shared_cancel_uses_native_event_source_for_empty_historical_source_database_2(run)
        self.assertEqual('native_operations', observed_1)

    def test_shared_cancel_returns_the_original_log_path_for_local_reporting(self):
        run = self.create_runs([1])[0]
        original = integration_private_facts.operations_store_get_run(run["run_id"])
        self.assertTrue(original["log_file"])
        reply = codex_cancellation_collection_transactions.shared_cancel_returns_the_original_log_path_for_local_reporting_database_4(run)
        self.assertEqual(original["log_file"], reply["log_file"])
        self.assertEqual(original["task_id"], reply["task_id"])

    def test_missing_exact_run_is_reported_missing(self):
        original = self.create_runs([1])[0]
        result = codex_cancellation_collection_transactions.missing_exact_run_is_reported_missing_database_2(original)
        self.assertEqual({original["run_id"] + 99: None}, result)
        self.assertEqual("queued", integration_private_facts.operations_store_get_run(original["run_id"])["status"])

    def test_projection_failure_rolls_back_all_cancel_facts(self):
        original = self.create_runs([1, 2])
        with integration_failure_injection.fail_codex_projection():
            with self.assertRaises(RuntimeError):
                service.cancel_reauthorization(account_ids=[1, 2])
        self.assertEqual(["queued", "queued"], [
            integration_private_facts.operations_store_get_run(item["run_id"])["status"] for item in original
        ])

    def test_inner_failure_rolls_back_cancel_facts_but_retains_outer_write(self):
        original = self.create_runs([1, 2])
        with self.assertRaises(RuntimeError):
            codex_cancellation_races.cancel_after_outer_write_then_fail(original)
        self.assertEqual("caller-write", other_records.snapshot_account( 22)["note"])
        self.assertEqual(["queued", "queued"], [
            integration_private_facts.operations_store_get_run(item["run_id"])["status"] for item in original
        ])

    def test_idle_shared_connection_is_not_committed_before_the_caller(self):
        run = self.create_runs([1])[0]
        codex_cancellation_collection_transactions.idle_shared_connection_is_not_committed_before_the_caller_database_2(run)
        self.assertEqual("queued", integration_private_facts.operations_store_get_run(run["run_id"])["status"])

    def test_managed_cancellation_has_bounded_sql_and_updates_only_selected_target_facts(self):
        bulk.reset_ready()
        bulk.init()
        codex_cancellation_races.mark_cancellation_accounts_authorized()
        selection = bulk.create_selection(request_key=uuid.uuid4().hex,
            source={"kind": "ids", "ids": list(range(1, 23))}, operation_key="codex_retry",
            parameters={}, config_revision="fixture", config_snapshot={"oauth_driver": "protocol"})
        integration_private_facts.operations_bulk_freeze_selection(selection["id"])
        with patch("core.bulk_operations.catalog.capture_settings",
                   return_value={"config_revision": "fixture", "effective_settings": {}}):
            batch = bulk.create_batch(request_key=uuid.uuid4().hex, selection_id=selection["id"],
                selection_revision=1, operation_key="codex_retry", parameters={}, config_revision="fixture",
                max_concurrency=50)
        with patch("core.codex.operation_service._deployment_unavailable", return_value=None), \
             patch("core.codex.operation_service._feature_ready", return_value=(True, "")), \
             patch("core.operations.task_gateway.notify_dispatch"):
            self.assertEqual(22, bulk.process_batch(batch["id"], adapters.submit_chunk, limit=100)["submitted"])
        before = db_facts.managed_cancellation_has_bounded_sql_and_updates_only_selected_target_facts_facts()
        counts = []
        for ids in ([1], list(range(2, 22))):
            queries = []
            with integration_sql_observation.capture(queries), \
                 patch("core.storage.operations.runtime.request_run_cancel", side_effect=AssertionError("single cancel")), \
                 patch.object(bulk_runtime, "record_managed_change", side_effect=AssertionError("single fact hook")):
                result = service.cancel_reauthorization(account_ids=ids)
            self.assertEqual(len(ids), result["stopped_count"])
            counts.append(len(queries))
        self.assertEqual(counts[0], counts[1])
        self.assertLessEqual(counts[1], 25)
        print(f"受管 Codex 取消 SQL：1 Run={counts[0]}，20 Runs={counts[1]}")
        after = db_facts.managed_cancellation_has_bounded_sql_and_updates_only_selected_target_facts_facts_2()
        self.assertEqual([item["source_revision"] + (index < 21) for index, item in enumerate(before)],
                         [item["source_revision"] for item in after])
        self.assertEqual(["closed"] * 21 + ["not_started"], [item["chain_state"] for item in after])
