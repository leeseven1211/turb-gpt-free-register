"""按场景拆分的回归用例；由原测试类组合并收集。"""
from tests.storage_support import legacy_compatibility_probes as compat_probes
from tests.storage_support import account_record_access
import threading
from unittest.mock import patch
from core import db
from core.registration import service
from core.storage import records, registration
from core.storage.operations import store as operation_store
from core.storage.registration import bulk_retry
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import other_records
from tests.storage_support import registration_retry_bulk_facts as db_facts
from tests.storage_support import registration_retry_bulk_observer11


class RegistrationRetryBulkTestsCases2:
    def test_legacy_backfill_and_retry_roll_back_together(self):
        account_record_access.initialize_record_schema()
        row = compat_probes.new_registration_row(
            email_source="outlook",
            email="legacy-rollback@example.test",
            batch_id="legacy-rollback",
            data={"config_snapshot": {"registration_driver": "protocol_oss_2"}},
        )
        row["status"] = "failed"
        source_id = other_records.create_registration_job(row)
        source = db.get_job(source_id)
        plan = bulk_retry.RetryAdmission(
            source=source,
            root=source,
            attempt=None,
            action="registration",
            email=source["email"],
            email_source="outlook",
            account=None,
            batch_id=source["batch_id"],
            batch_index=1,
            batch_size=1,
            workers=3,
            config_snapshot=source["config_snapshot"],
            debug_enabled=False,
        )
        with patch.object(bulk_retry, "_insert_facts", side_effect=RuntimeError("injected retry write failure")):
            with self.assertRaisesRegex(RuntimeError, "injected retry write failure"):
                bulk_retry.admit([plan])
        for table, count in db_facts.legacy_retry_fact_counts().items():
            assert count == 0, table
        assert db.get_job(source_id)["attempt_id"] is None


    def test_historical_attempt_with_only_root_job_id_keeps_run_sequence(self):
        root = self._root("root-id-only@example.test", "root-id-only")
        db_facts.historical_attempt_with_only_root_job_id_keeps_run_sequence_fixture(root)
        body = self._request([root["id"]])
        assert body["started_count"] == 1, body
        [item] = body["started"]
        assert item["job"]["attempt_id"] == root["attempt_id"]
        runs = registration.list_runs(root["attempt_id"])
        assert [row["run_no"] for row in runs] == [2, 1]
        assert registration.get_attempt(root["attempt_id"])["source_root_job_id"] is None


    def test_historical_root_id_only_attempt_with_active_run_is_not_retried(self):
        root = self._root("root-id-active@example.test", "root-id-active")
        db_facts.historical_root_id_only_attempt_with_active_run_is_not_retried_fixture(root)
        body = self._request([root["id"]])
        assert body["started_count"] == 0, body
        assert "Attempt" in body["skipped"][0]["reason"]
        assert len(registration.list_runs(root["attempt_id"])) == 1
