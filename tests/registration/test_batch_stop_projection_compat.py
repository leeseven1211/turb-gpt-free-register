"""历史停止补投影与原单项投影器的事实对照。"""
from __future__ import annotations
from tests.storage_support import legacy_compatibility_probes as compat_probes
from tests.storage_support import account_record_access

from core import db
from core.registration import service
from core.storage import records
from core.storage.operations import common, projection, store
from core.storage.registration import batch_stop
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records
from tests.storage_support import batch_stop_projection_compat_facts as db_facts


class BatchStopProjectionCompatibilityTests(PostgresTestCase):
    def setUp(self):
        account_record_access.initialize_record_schema()
        store.reset_ready()
        store.init()

    def _source(self, *, email, batch_id, **changes):
        row = compat_probes.new_registration_row(email_source="outlook", email=email, batch_id=batch_id)
        row.update(status="running", **changes)
        ident = other_records.create_registration_job( row)
        return other_records.snapshot_registration_job( ident)

    def _snapshot(self, task_id):
        return db_facts._snapshot_facts(task_id)

    def test_existing_task_without_source_run_gets_original_binding_updates(self):
        email = "stop-stale-task@example.test"
        account_id = other_records.create_account( {
            "email": email, "access_token": "isolated-test-at", "codex_status": "failed",
        })
        source = self._source(email=email, batch_id="stale-binding", account_id=account_id,
                              config_snapshot={"registration_driver": "protocol_oss_2"})
        identity = f"{source['id']}:registration"
        task_id = db_facts.stale_registration_task(identity)
        batch_stop.request_stops([source["id"]], active_job_ids=set(), now_iso=service._now_iso())
        actual = self._snapshot(task_id)
        self.assertIsNotNone(actual["attempt_id"])
        self.assertIsNotNone(actual["batch_id"])
        self.assertEqual(account_id, actual["account_id"])
        self.assertEqual(email, actual["email_snapshot"])
        self.assertEqual("account_available", actual["target_status"])
        self.assertEqual("keep", actual["data"]["retained_fact"])
        projection.sync_registration_job(source["id"])
        self.assertEqual(self._snapshot(task_id), actual)

    def _same_root_last_run(self, old_state):
        root = self._source(email=f"stop-prior-{old_state}@example.test", batch_id=f"prior-{old_state}")
        projection.sync_registration_job(root["id"])
        task = store.find_task_by_source("registration_jobs", str(root["id"]), include_runs=True)
        db_facts._same_root_last_run_fixture(old_state, task)
        other_records.update_registration_job(root["id"], {"status": old_state})
        selected = self._source(
            email=root["email"], batch_id=f"prior-{old_state}", root_job_id=root["id"],
            parent_job_id=root["id"], retry_attempt=1,
        )
        batch_stop.request_stops([selected["id"]], active_job_ids=set(), now_iso=service._now_iso())
        actual = self._snapshot(task["id"])
        self.assertEqual("stopped", actual["status"])
        self.assertEqual(str(selected['id']), db_facts.run_source_id(actual['last_run_id']))
        projection.sync_registration_job(selected["id"])
        self.assertEqual(self._snapshot(task["id"]), actual)

    def test_old_waiting_run_does_not_replace_new_stopped_run(self):
        self._same_root_last_run("waiting")

    def test_old_stopping_run_does_not_replace_new_stopped_run(self):
        self._same_root_last_run("stopping")

    def test_other_batch_active_run_keeps_its_actions_and_errors(self):
        root = self._source(email="stop-active-root@example.test", batch_id="original-active-batch")
        projection.sync_registration_job(root["id"])
        task = store.find_task_by_source("registration_jobs", str(root["id"]), include_runs=True)
        prior = self._snapshot(task["id"])
        selected = self._source(
            email=root["email"], batch_id="selected-retry-batch", root_job_id=root["id"],
            parent_job_id=root["id"], retry_attempt=1,
        )
        batch_stop.request_stops([selected["id"]], active_job_ids=set(), now_iso=service._now_iso())
        actual = self._snapshot(task["id"])
        self.assertEqual(prior["last_run_id"], actual["last_run_id"])
        self.assertEqual("running", actual["status"])
        for field in ("next_actions", "error_category", "error_code", "error_message"):
            self.assertEqual(prior[field], actual[field], field)
        projection.sync_registration_job(selected["id"])
        self.assertEqual(self._snapshot(task["id"]), actual)

    def test_existing_child_without_run_rejoins_original_parent_and_root(self):
        root = self._source(email="stop-child-parent@example.test", batch_id="existing-root")
        projection.sync_registration_job(root["id"])
        parent = store.find_task_by_source("registration_jobs", str(root["id"]), include_runs=True)
        selected = self._source(
            email=root["email"], batch_id="existing-child", root_job_id=root["id"],
            parent_job_id=root["id"], job_type="codex_retry", retry_attempt=1,
        )
        identity = f"{root['id']}:codex_retry"
        task_id = db_facts.child_task_without_run(identity)
        batch_stop.request_stops([selected["id"]], active_job_ids=set(), now_iso=service._now_iso())
        actual = self._snapshot(task_id)
        self.assertEqual(parent["id"], actual["parent_task_id"])
        self.assertEqual(parent["id"], actual["root_task_id"])
        projection.sync_registration_job(selected["id"])
        self.assertEqual(self._snapshot(task_id), actual)
