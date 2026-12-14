"""执行类 Codex 批量受理使用集合数据库事实，不调用外部服务。"""
from unittest.mock import patch

from core.storage.operations import store as operations
from core.operations import task_gateway
from core.codex import operation_service, token_refresh_service
from core.integrations.sub2api import client, manual_upload
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records
from tests.storage_support import codex_bulk_submission_facts as db_facts
from tests.storage_support import codex_bulk_submission_scenario
from tests.storage_support import integration_lifecycle
from tests.storage_support import integration_private_facts
from tests.storage_support import integration_failure_injection
from tests.storage_support import integration_sql_observation, codex_cancellation_races


class CodexBulkSubmissionTests(PostgresTestCase):
    def setUp(self):
        from core.codex import bulk_submission
        self.service = bulk_submission
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        self.names = []
        self.ids = []
        for index in range(20):
            email = f"bulk-{index}@example.test"
            self.ids.append(other_records.create_account( {"email": email, "codex_status": "success"}))
            name = f"codex-{index}.json"
            self.names.append(name)
            other_records.create_codex_credential( {
                "filename": name, "email": email,
                "content": {
                    "email": email, "account_id": f"workspace-{index}", "chatgpt_user_id": f"member-{index}",
                    "access_token": "private-at", "refresh_token": "private-rt",
                },
                "oauth_status": "valid",
            })
        for context in (
            patch.object(task_gateway, "notify_dispatch"),
            patch.object(token_refresh_service, "_snapshot_for_submission", return_value={"CODEX_REQUEST_TIMEOUT": 30}),
            patch.object(operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(operation_service, "_deployment_unavailable", return_value=None),
            patch.object(operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(client, "configured_backend_identity", return_value="test-backend"),
        ):
            self.enterContext(context)

    def measured(self, call):
        statements = []
        with integration_sql_observation.capture(statements):
            result = call()
        return result, statements

    def test_refresh_bulk_has_bounded_sql_and_keeps_secrets_out_of_tasks(self):
        with (
            patch.object(token_refresh_service, "enqueue_refresh", side_effect=AssertionError("single enqueue")),
            patch.object(token_refresh_service, "_request_refresh", side_effect=AssertionError("remote refresh")),
        ):
            result, queries = self.measured(lambda: self.service.submit_refresh(self.names))
        self.assertEqual(result["started_count"], 20)
        self.assertLess(len(queries), 25, queries)
        self.assertEqual(integration_sql_observation.operation_task_insert_count(queries), 1)
        for item in result["started"]:
            run = integration_private_facts.operations_store_get_run(item["run_id"])
            self.assertEqual(run["task_type"], "codex_token_refresh")
            self.assertNotIn("private-", str(run["data"]))
            self.assertEqual(run["data"]["config_snapshot"]["request_timeout"], 30)
            self.assertEqual(run["batch_id"], result["batch_id"])

    def test_mixed_submission_keeps_skipped_facts_and_partial_batch_status(self):
        result = self.service.submit_reauthorization(account_ids=[self.ids[0], 999999])
        batch = db_facts.mixed_submission_keeps_skipped_facts_and_partial_batch_status_facts(result)
        self.assertEqual(dict(batch), {"skipped_count": 1, "queued_count": 1, "status": "queued"})
        operations.finish_run(result["started"][0]["run_id"], status="success", result_summary={"ok": True})
        batch = db_facts.mixed_submission_keeps_skipped_facts_and_partial_batch_status_facts_2(result)
        self.assertEqual(dict(batch), {
            "status": "partial_success", "skipped_count": 1, "success_count": 1, "queued_count": 0,
        })

    def test_requested_count_counts_each_unique_input_once_before_classification(self):
        cases = (
            {"account_ids": [self.ids[0], 999999, "bad", self.ids[0]]},
            {"filenames": [self.names[0], "codex-missing.json", "../bad.json", self.names[0]]},
        )
        for targets in cases:
            with self.subTest(targets=targets):
                result = self.service.submit_reauthorization(**targets)
                self.assertEqual(codex_cancellation_races.requested_batch_count(result["batch_id"]), 3)

    def test_reauthorization_by_filename_deduplicates_registered_accounts(self):
        with patch.object(operation_service, "submit", side_effect=AssertionError("single submit")):
            result, queries = self.measured(lambda: self.service.submit_reauthorization(
                account_ids=[self.ids[0]], filenames=[self.names[0], self.names[1], "codex-missing.json"]))
        self.assertEqual(result["started_count"], 2)
        self.assertEqual(len(result["skipped"]), 1)
        self.assertLess(len(queries), 25, queries)
        account = other_records.snapshot_account( self.ids[0])
        self.assertEqual(account["codex_status"], "success")
        self.assertEqual(account["codex_execution_status"], "queued")

    def test_upload_bulk_binds_original_generation_and_does_not_upload(self):
        with (
            patch.object(manual_upload, "queue_filename", side_effect=AssertionError("single queue")),
            patch.object(client, "upload_configured_codex_oauth_credential", side_effect=AssertionError("remote upload")),
        ):
            result, queries = self.measured(lambda: manual_upload.queue_filenames(self.names))
        self.assertEqual(result["queued_count"], 20)
        self.assertLess(len(queries), 25, queries)
        first = integration_private_facts.operations_store_get_run(result["queued"][0]["run_id"])
        self.assertEqual(first["task_type"], manual_upload.TASK_TYPE)
        self.assertEqual(first["data"]["backend_identity"], "test-backend")
        self.assertGreater(first["data"]["credential_id"], 0)
        self.assertNotIn("private-", str(first["data"]))

    def test_upload_backend_config_failure_keeps_both_bulk_routes_classified(self):
        from webui.app import create_app

        app_client = create_app(auth_code="synthetic-auth").test_client()
        for endpoint, body, identity in (
            ("/api/accounts/codex/upload-sub2-bulk",
             {"account_ids": [self.ids[0], "bad", 999999]}, {"id": str(self.ids[0])}),
            ("/api/codex/upload-sub2-bulk",
             {"filenames": [self.names[0], "../bad.json", "codex-missing.json"]},
             {"filename": self.names[0]}),
        ):
            with self.subTest(endpoint=endpoint), \
                    patch("webui.routes.account_routes.integrations._feature_unavailable", return_value=None), \
                    patch.object(client, "configured_backend_identity",
                                 side_effect=client.Sub2ApiSyncError(
                                     "configuration", "sub2api_config_invalid",
                                     "private-synthetic-secret")) as capture, \
                    patch.object(task_gateway, "notify_dispatch") as notify:
                response = app_client.post(
                    endpoint, json=body, headers={"X-Auth-Code": "synthetic-auth"},
                )
            self.assertEqual(response.status_code, 202)
            self.assertEqual(response.json["queued_count"], 0)
            self.assertEqual(response.json["failed_count"], 1)
            self.assertEqual(response.json["skipped_count"], 2)
            self.assertEqual(response.json["failed"][0]["error_code"], "sub2api_config_invalid")
            self.assertEqual({key: response.json["failed"][0][key] for key in identity}, identity)
            self.assertNotIn("private-synthetic-secret", response.get_data(as_text=True))
            capture.assert_called_once()
            notify.assert_not_called()
        observed_1, observed_2 = codex_bulk_submission_scenario.upload_backend_config_failure_keeps_both_bulk_routes_classified_database_4()
        self.assertEqual(observed_1, 0)
        self.assertEqual(observed_2, 0)

    def test_busy_missing_deactivated_and_refresh_unknown_are_stable_skips(self):
        other_records.update_account( self.ids[1], {"account_status": "deactivated"})
        other_records.update_codex_credential( 3, {"oauth_refresh_error": token_refresh_service.REQUEST_UNKNOWN})
        integration_private_facts.operations_store_create_runtime_task(task_type="plan_check", account_id=self.ids[0], email="bulk-0@example.test")
        result = self.service.submit_refresh([*self.names[:4], self.names[3], "codex-missing.json", "../bad.json"])
        self.assertEqual(result["started_count"], 1)
        self.assertEqual({item["reason_code"] for item in result["skipped"]},
                         {"account_busy", "account_deactivated", "refresh_reconciliation_required",
                          "credential_missing", "invalid_filename"})

    def test_refresh_durable_unknown_fence_blocks_without_local_marker(self):
        prior = integration_private_facts.operations_store_create_runtime_task(task_type="codex_token_refresh", account_id=self.ids[0],
                                               email="bulk-0@example.test")
        db_facts.refresh_durable_unknown_fence_blocks_without_local_marker_fixture(prior)
        result = self.service.submit_refresh(self.names[:1])
        self.assertEqual(result["started_count"], 0)
        self.assertEqual(result["skipped"][0]["reason_code"], "refresh_reconciliation_required")

    def test_failed_set_creation_rolls_back_batch_tasks_and_account_projection(self):
        with integration_failure_injection.fail_codex_task_creation():
            with self.assertRaises(RuntimeError):
                self.service.submit_reauthorization(account_ids=self.ids)
        observed_1 = codex_bulk_submission_scenario.failed_set_creation_rolls_back_batch_tasks_and_account_projection_database_3()
        self.assertEqual(observed_1, 0)
        self.assertFalse(other_records.snapshot_account( self.ids[0]).get("codex_execution_status"))

    def test_cancel_reauthorization_prefetches_runs_and_cancels_only_selected(self):
        first = integration_private_facts.operations_store_create_runtime_task(
            task_type="codex_retry", account_id=self.ids[0], email="bulk-0@example.test",
        )
        second = integration_private_facts.operations_store_create_runtime_task(
            task_type="codex_retry", account_id=self.ids[1], email="bulk-1@example.test",
        )
        other_records.update_account( self.ids[0], {"codex_active_run_id": first["run"]["id"]})
        other_records.update_account( self.ids[1], {"codex_active_run_id": second["run"]["id"]})
        result = self.service.cancel_reauthorization(account_ids=[self.ids[0], self.ids[1], 999999])
        self.assertEqual(result["stopped_count"], 2)
        self.assertEqual({item["run_id"] for item in result["stopped"]},
                         {first["run"]["id"], second["run"]["id"]})
        self.assertEqual(result["skipped"][0]["reason_code"], "account_missing")
        self.assertEqual(integration_private_facts.operations_store_get_run(first["run"]["id"])["status"], "cancelled")
        self.assertEqual(integration_private_facts.operations_store_get_run(second["run"]["id"])["status"], "cancelled")
        self.assertEqual(other_records.snapshot_account( self.ids[0])["codex_execution_status"], "empty")
        self.assertIsNone(other_records.snapshot_account( self.ids[0])["codex_active_run_id"])

    def test_cancel_reauthorization_skips_other_task_types_sources_and_unselected_runs(self):
        created = [
            integration_private_facts.operations_store_create_runtime_task(
                task_type=task_type, source_system=source_system,
                account_id=self.ids[index], email=f"bulk-{index}@example.test",
                resource_family="completion_coordinator" if task_type == "account_completion" else "openai_interactive",
            )
            for index, (task_type, source_system) in enumerate([
                ("codex_token_refresh", "native_operations"),
                ("plan_check", "native_operations"),
                ("codex_retry", "legacy_fixture"),
                ("account_completion", "webui_runtime"),
                ("codex_retry", "native_operations"),
            ])
        ]
        result = self.service.cancel_reauthorization(account_ids=self.ids[:4])
        self.assertEqual(result["stopped_count"], 0)
        self.assertEqual(len(result["skipped"]), 4)
        for queued in created:
            self.assertEqual(integration_private_facts.operations_store_get_run(queued["run"]["id"])["status"], "queued")

    def test_stop_does_not_overwrite_result_when_run_finishes_after_prefetch(self):
        queued = integration_private_facts.operations_store_create_runtime_task(task_type="codex_retry", account_id=self.ids[0],
                                               email="bulk-0@example.test")
        other_records.update_account( self.ids[0], {"codex_active_run_id": queued["run"]["id"]})
        with codex_cancellation_races.finish_before_cancellation(queued, self.ids[0]):
            result = self.service.cancel_reauthorization(account_ids=self.ids[:1])
        self.assertEqual(result["stopped_count"], 0)
        self.assertEqual(result["skipped"][0]["reason_code"], "run_state_changed")
        self.assertEqual(other_records.snapshot_account( self.ids[0])["codex_last_run_status"], "success")

    def test_upload_uses_content_email_for_original_credential_identity(self):
        other_records.update_codex_credential( 1, {
            "content": {"email": "bulk-1@example.test", "access_token": "private-at", "refresh_token": "private-rt"},
        })
        result = manual_upload.queue_filenames(self.names[:1])
        run = integration_private_facts.operations_store_get_run(result["queued"][0]["run_id"])
        self.assertEqual(run["account_id"], self.ids[1])
        self.assertEqual(run["email_snapshot"], "bulk-1@example.test")
        bound = manual_upload._bound_reference(run["data"], expected_email=run["email_snapshot"])
        self.assertEqual(bound["filename"], self.names[0])

    def test_refresh_and_retry_fall_back_to_content_email_for_legacy_rows(self):
        other_records.update_codex_credential( 1, {"email": ""})
        result = self.service.submit_refresh(self.names[:1])
        self.assertEqual(result["started_count"], 1)
        self.assertEqual(result["started"][0]["account_id"], self.ids[0])
        other_records.update_codex_credential( 2, {"email": ""})
        result = self.service.submit_reauthorization(filenames=self.names[1:2])
        self.assertEqual(result["started_count"], 1)
        self.assertEqual(result["started"][0]["account_id"], self.ids[1])

    def test_non_integral_and_out_of_postgres_range_ids_are_skipped(self):
        result = self.service.submit_reauthorization(account_ids=[1.9, True, "1.5", 2**63, self.ids[0]])
        self.assertEqual(result["started_count"], 1)
        self.assertEqual(len(result["skipped"]), 4)
        self.assertEqual({item["reason_code"] for item in result["skipped"]}, {"invalid_id"})

    def test_reused_refresh_keeps_original_batch_and_frozen_snapshot(self):
        first = self.service.submit_refresh(self.names[:1])
        queued = first["started"][0]
        db_facts.reused_refresh_keeps_original_batch_and_frozen_snapshot_fixture(queued)
        with patch.object(token_refresh_service, "_snapshot_for_submission",
                          return_value={"revision": 2, "CODEX_REQUEST_TIMEOUT": 45}):
            second = self.service.submit_refresh(self.names[:1])
        self.assertEqual(second["batch_id"], first["batch_id"])
        self.assertEqual(second["started"][0]["run_id"], queued["run_id"])
        self.assertTrue(second["started"][0]["reused"])
        self.assertEqual(integration_private_facts.operations_store_get_run(queued["run_id"])["data"]["config_snapshot"]["request_timeout"], 30)
        observed_1 = codex_bulk_submission_scenario.reused_refresh_keeps_original_batch_and_frozen_snapshot_database_9()
        self.assertEqual(observed_1, 1)

    def test_bulk_submission_never_registers_executable_handlers_in_web_process(self):
        with (
            patch.object(operation_service, "register_handler", side_effect=AssertionError("web OAuth handler")),
            patch.object(token_refresh_service, "_register_worker", side_effect=AssertionError("web refresh handler")),
            patch.object(manual_upload, "register_handler", side_effect=AssertionError("web upload handler")),
            patch.object(task_gateway, "register_operation_handler", side_effect=AssertionError("web executable handler")),
        ):
            self.assertEqual(self.service.submit_refresh(self.names[:1])["started_count"], 1)
            self.assertEqual(self.service.submit_reauthorization(account_ids=self.ids[1:2])["started_count"], 1)
            self.assertEqual(manual_upload.queue_filenames(self.names[2:3])["queued_count"], 1)
