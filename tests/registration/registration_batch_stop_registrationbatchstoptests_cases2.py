"""按场景拆分的回归用例；由原测试类组合并收集。"""
from tests.storage_support import legacy_compatibility_probes as compat_probes
from tests.storage_support import account_record_access

from threading import Event
import threading
import json
from unittest.mock import patch
from core import db
from core.registration import service
from core.storage import records, registration
from core.storage.registration import bulk_submission
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_stop_observations
from tests.storage_support import registration_batch_stop_dbfacts1
from tests.storage_support import registration_batch_stop_registrationbatchstoptests_cases2_observer15


class RegistrationBatchStopTestsCases2:
    def test_orphan_registration_run_closes_use_bounded_statements(self):
        """501 个 Run 按 500+1 更新，后续块失败时连同 Job 整批回滚。"""
        jobs = self._batch("orphan-run-chunks", 501)
        job_ids = [job["id"] for job in jobs]
        registration_stop_observations.mark_jobs_running(job_ids)
        sizes = []
        fail_second_chunk = True
        owner_thread = threading.get_ident()

        with (
            patch.object(service, "_ACTIVE_JOBS", set()),
            patch.object(service, "_STOP_EVENTS", {}),
            registration_stop_observations.orphan_run_chunks(sizes, fail_second_chunk),
        ):
            with self.assertRaisesRegex(RuntimeError, "第二块 Run 收口故障"):
                service.request_stop_batch("orphan-run-chunks")
        for size in sizes:
            self.assertLessEqual(size, 500)
        self.assertEqual([500, 1], sizes)
        observed_4_1, observed_4_3 = (
            registration_batch_stop_dbfacts1.facts_orphan_registration_run_closes_use_bounded_statements_4(job_ids)
        )
        self.assertEqual(501, observed_4_1)
        self.assertEqual(501, observed_4_3)

        fail_second_chunk = False
        sizes.clear()
        with (
            patch.object(service, "_ACTIVE_JOBS", set()),
            patch.object(service, "_STOP_EVENTS", {}),
            registration_stop_observations.orphan_run_chunks(sizes, fail_second_chunk),
        ):
            result = service.request_stop_batch("orphan-run-chunks")
        self.assertEqual(501, result["stopped"])
        self.assertEqual([500, 1], sizes)
        observed_5_1 = registration_batch_stop_dbfacts1.facts_orphan_registration_run_closes_use_bounded_statements_5(
            job_ids
        )
        self.assertEqual(501, observed_5_1)

    def test_missing_sources_are_resolved_once_for_the_selected_orphans(self):
        from core.email import provider
        from core.storage import records
        from core.storage.email import provider_orders

        provider_orders.init()
        counts = []
        owner_thread = threading.get_ident()
        for index, count in enumerate((1, 5)):
            batch_id = f"missing-source-budget-{index}"
            jobs = self._batch(batch_id, count)
            for ordinal, job in enumerate(jobs):
                email = f"missing-source-{index}-{ordinal}@example.test"
                team_registration_records.update_registration_job(
                    job["id"], {"status": "running", "email": email, "email_source": None}
                )
                team_registration_records.create_account({"email": email, "email_source": "outlook"})
                team_registration_records.create_generic_api_mailbox({"email": email, "status": "available"})
            statements = []

            with (
                patch.object(service, "_ACTIVE_JOBS", set()),
                patch.object(service, "_STOP_EVENTS", {}),
                patch.object(provider, "resolve_email_source", side_effect=AssertionError("per-email source lookup")),
                patch.object(provider, "remember_email_source", wraps=provider.remember_email_source) as remember,
                registration_batch_stop_registrationbatchstoptests_cases2_observer15.observe_execute(
                    owner_thread, statements
                ),
            ):
                result = service.request_stop_batch(batch_id)
            self.assertEqual(count, result["stopped"])
            self.assertTrue(all(call.args[1] == "outlook" for call in remember.call_args_list))
            self.assertEqual(count, remember.call_count)
            counts.append(len(statements))
        self.assertTrue(0 < counts[0] == counts[1], counts)

    def test_stopping_legacy_unprojected_jobs_creates_the_original_task_run_mapping(self):
        from core.storage import records, registration
        from core.storage.operations import store

        account_record_access.initialize_record_schema()
        sources = []
        for index in range(2):
            row = compat_probes.new_registration_row(
                email_source="outlook",
                email=f"unprojected-stop-{index}@example.test",
                batch_id="unprojected-stop",
                batch_workers=3,
                batch_index=index + 1,
                batch_size=2,
            )
            row["status"] = "running"
            row["progress_steps"] = {
                "network": {"state": "success", "detail": "fixture-network", "occurred_at": "2026-11-24T12:00:00+00:00"}
            }
            sources.append(team_registration_records.create_registration_job(row))
        with patch.object(service, "_ACTIVE_JOBS", set()), patch.object(service, "_STOP_EVENTS", {}):
            result = service.request_stop_batch("unprojected-stop")
        self.assertEqual(2, result["stopped"])
        for source_id in sources:
            source = db.get_job(source_id)
            task = store.find_task_by_source("registration_jobs", str(source_id), include_runs=True)
            self.assertIsNotNone(task)
            self.assertEqual("stopped", task["status"])
            self.assertEqual(source_id, task["next_actions"][0]["source_job_id"])
            self.assertEqual("user.interrupted", task["error_code"])
            self.assertEqual(source["attempt_id"], task["attempt_id"])
            self.assertEqual([], registration.list_runs(source["attempt_id"]))
            run = store.get_run(task["last_run_id"])
            self.assertEqual(1, run["diagnostic_revision"])
            self.assertEqual(str(run["id"]), run["diagnostic"]["scope"]["run_id"])
            self.assertEqual("user.interrupted", run["diagnostic"]["primary"]["reason_code"])
            event = registration_batch_stop_dbfacts1.facts_stopping_legacy_unprojected_jobs_creates_the_original_task_run_mapping_6(
                source_id
            )
            self.assertEqual("fixture-network", event["message"])
            self.assertTrue(event["detail"]["event_time_known"])

    def test_missing_stop_projection_rolls_back_with_the_status_update(self):
        from core.storage import records
        from core.storage.operations import common
        from core.storage.registration import batch_stop_projection

        account_record_access.initialize_record_schema()
        row = compat_probes.new_registration_row(
            email_source="outlook", email="unprojected-rollback@example.test", batch_id="unprojected-stop-rollback"
        )
        row["status"] = "running"
        source_id = team_registration_records.create_registration_job(row)
        original = batch_stop_projection.ensure_missing

        def create_then_fail(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError("injected projection failure")

        with (
            patch.object(service, "_ACTIVE_JOBS", set()),
            patch.object(service, "_STOP_EVENTS", {}),
            patch.object(batch_stop_projection, "ensure_missing", side_effect=create_then_fail),
        ):
            with self.assertRaisesRegex(RuntimeError, "injected projection failure"):
                service.request_stop_batch("unprojected-stop-rollback")
        self.assertEqual("running", db.get_job(source_id)["status"])
        self.assertIsNone(db.get_job(source_id)["attempt_id"])
        observed_7_1 = (
            registration_batch_stop_dbfacts1.facts_missing_stop_projection_rolls_back_with_the_status_update_7()
        )
        self.assertEqual(0, observed_7_1)

    def test_missing_stop_projection_advances_the_existing_attempt_account_facts(self):
        from core.storage import records, registration
        from core.storage.operations import store

        account_record_access.initialize_record_schema()
        account_id = team_registration_records.create_account(
            {
                "email": "unprojected-account@example.test",
                "access_token": "fixture-at",
                "codex_status": "failed",
            }
        )
        row = compat_probes.new_registration_row(
            email_source="outlook",
            email="unprojected-account@example.test",
            account_id=account_id,
            batch_id="unprojected-account",
        )
        row["status"] = "running"
        source_id = team_registration_records.create_registration_job(row)
        attempt = registration.create_attempt(row["email"], root_job_id=source_id, email_source="outlook")
        with patch.object(service, "_ACTIVE_JOBS", set()), patch.object(service, "_STOP_EVENTS", {}):
            service.request_stop_batch("unprojected-account")
        latest = registration.get_attempt(attempt["id"])
        self.assertEqual("account_available", latest["target_status"])
        self.assertEqual("core_persisted", latest["checkpoint"])
        self.assertEqual(account_id, latest["account_id"])
        task = store.find_task_by_source("registration_jobs", str(source_id), include_runs=True)
        self.assertEqual("codex_retry", task["next_actions"][0]["action"])

    def test_501_unprojected_same_root_jobs_use_bounded_payloads_and_monotonic_runs(self):
        from core.storage import records
        from core.storage.operations import store

        account_record_access.initialize_record_schema()
        root = compat_probes.new_registration_row(
            email_source="outlook", email="large-unprojected@example.test", batch_id="large-unprojected"
        )
        root.update(status="stopped")
        root_id = team_registration_records.create_registration_job(root)
        jobs = []
        jobs = registration_batch_stop_dbfacts1.facts_501_unprojected_same_root_jobs_use_bounded_payloads_and_monotonic_runs_8(
            root, root_id
        )
        sizes = []
        owner_thread = threading.get_ident()

        with (
            patch.object(service, "_ACTIVE_JOBS", set()),
            patch.object(service, "_STOP_EVENTS", {}),
            registration_stop_observations.projection_payload_sizes(sizes),
        ):
            result = service.request_stop_batch("large-unprojected")
        for size in sizes:
            self.assertLessEqual(size, 500)
        self.assertEqual(501, result["stopped"])
        self.assertIn(500, sizes)
        self.assertIn(1, sizes)
        task = store.find_task_by_source("registration_jobs", str(jobs[-1]), include_runs=True)
        count, observed_9_1 = (
            registration_batch_stop_dbfacts1.facts_501_unprojected_same_root_jobs_use_bounded_payloads_and_monotonic_runs_9(
                jobs, task
            )
        )
        self.assertEqual(str(jobs[-1]), observed_9_1)
        self.assertEqual((501, 502), (count["n"], count["highest"]))

    def test_unprojected_job_prelocks_its_existing_batch_and_missing_queue_anchor(self):
        from core.storage import records
        from core.storage.operations import common

        self._batch("existing-batch-before-unprojected")
        row = compat_probes.new_registration_row(
            email_source="outlook",
            email="prelock-unprojected@example.test",
            batch_id="existing-batch-before-unprojected",
        )
        row["status"] = "running"
        source_id = team_registration_records.create_registration_job(row)
        batch_id = registration_batch_stop_dbfacts1.facts_unprojected_job_prelocks_its_existing_batch_and_missing_queue_anchor_10()
        observed = []

        with (
            patch.object(service, "_ACTIVE_JOBS", set()),
            patch.object(service, "_STOP_EVENTS", {}),
            registration_stop_observations.batch_lock_before_job_read(batch_id, observed),
        ):
            result = service.request_stop_batch("existing-batch-before-unprojected")
        for error in observed:
            with self.assertRaises(Exception) as blocked:
                raise error
            self.assertEqual("55P03", getattr(blocked.exception, "sqlstate", None))
        self.assertTrue(observed)
        self.assertEqual(1, result["stopped"])
        self.assertEqual("stopped", db.get_job(source_id)["status"])
