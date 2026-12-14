"""行级仓储的并发写入、导入和启动恢复回归。"""

from __future__ import annotations
from tests.storage_support import legacy_compatibility_probes as compat_probes

import threading
from unittest.mock import patch

from core import db
from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import record_reads
from tests.storage_support import storage_concurrent_writes_row_facts1


class ConcurrentWriteTests(PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        storage_concurrent_writes_row_facts1.setUp_init_1()

    def test_concurrent_create_jobs_use_database_generated_ids(self):
        barrier = threading.Barrier(8)
        ids: list[int] = []
        errors: list[str] = []
        lock = threading.Lock()

        def insert(index: int) -> None:
            try:
                barrier.wait(timeout=10)
                job = db.create_job(
                    "outlook",
                    data={"config_snapshot": {"plan_check_enabled": False}},
                )
                with lock:
                    ids.append(int(job["id"]))
            except Exception as exc:  # pragma: no cover - failure detail is asserted below
                with lock:
                    errors.append(f"{index}: {exc}")

        with compat_probes.observe_export_schedule():
            threads = [threading.Thread(target=insert, args=(index,)) for index in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=40)

        self.assertEqual(errors, [])
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(ids), 8)
        self.assertEqual(len(set(ids)), 8)
        self.assertEqual(record_reads.count_registration_jobs(), 8)

    def test_concurrent_distinct_field_updates_both_survive(self):
        account_id = record_fixtures.create_account({"email": "distinct-fields@example.test"})
        barrier = threading.Barrier(3)
        errors: list[str] = []

        def update_note() -> None:
            try:
                barrier.wait(timeout=10)
                self.assertTrue(db.update_account_note(account_id, "并发备注"))
            except Exception as exc:  # pragma: no cover - failure detail is asserted below
                errors.append(f"note: {exc}")

        def update_liveness() -> None:
            try:
                barrier.wait(timeout=10)
                self.assertTrue(
                    db.update_account_liveness(
                        account_id,
                        {"ok": True, "status": "live", "http_status": 200},
                    )
                )
            except Exception as exc:  # pragma: no cover - failure detail is asserted below
                errors.append(f"liveness: {exc}")

        def update_proxy() -> None:
            try:
                barrier.wait(timeout=10)
                self.assertTrue(
                    db.update_account_registration_proxy(
                        account_id,
                        provider="provider-test",
                        region="us",
                    )
                )
            except Exception as exc:  # pragma: no cover - failure detail is asserted below
                errors.append(f"proxy: {exc}")

        threads = [
            threading.Thread(target=update_note),
            threading.Thread(target=update_liveness),
            threading.Thread(target=update_proxy),
        ]
        with compat_probes.observe_export_schedule():
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=20)

        self.assertEqual(errors, [])
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        row = record_fixtures.snapshot_account(account_id)
        self.assertEqual(row["note"], "并发备注")
        self.assertEqual(row["live_check_status"], "live")
        self.assertEqual(row["live_check_http_status"], 200)
        self.assertEqual(row["registration_proxy_provider"], "provider-test")
        self.assertEqual(row["registration_proxy_region"], "US")

    def test_hot_business_writes_do_not_call_snapshot_helpers(self):
        account_id = record_fixtures.create_account({"email": "hot-path@example.test"})

        with (
            patch.object(db, "_load_accounts", side_effect=AssertionError("hot path loaded accounts")),
            patch.object(db, "_load_jobs", side_effect=AssertionError("hot path loaded jobs")),
            patch.object(db, "_sync_table", side_effect=AssertionError("hot path synced snapshot")),
            compat_probes.observe_export_schedule(),
        ):
            job = db.create_job("outlook")
            self.assertTrue(db.update_account_note(account_id, "boundary-note"))
            self.assertTrue(
                db.update_account_liveness(
                    account_id,
                    {"ok": True, "status": "success"},
                )
            )
            self.assertTrue(
                db.update_account_registration_proxy(
                    account_id,
                    provider="boundary-provider",
                    region="ca",
                )
            )

        self.assertIsNotNone(record_fixtures.snapshot_registration_job(job["id"]))
        account = record_fixtures.snapshot_account(account_id)
        self.assertEqual(account["note"], "boundary-note")
        self.assertEqual(account["live_check_status"], "success")
        self.assertEqual(account["registration_proxy_region"], "CA")

    def test_duplicate_retry_creation_returns_one_shared_child(self):
        source = db.create_job("outlook")
        db.update_job(source["id"], status="success")
        barrier = threading.Barrier(2)
        results: list[tuple[dict, bool]] = []
        errors: list[str] = []
        lock = threading.Lock()

        def create() -> None:
            try:
                barrier.wait(timeout=10)
                result = db.create_retry_job(
                    source["id"],
                    job_type="registration_resume",
                    email_source="outlook",
                    email="retry@example.test",
                )
                with lock:
                    results.append(result)
            except Exception as exc:  # pragma: no cover - failure detail is asserted below
                with lock:
                    errors.append(str(exc))

        threads = [threading.Thread(target=create) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(sum(1 for _row, created in results if created), 1)
        self.assertEqual(len({int(row["id"]) for row, _created in results}), 1)
        self.assertEqual(
            storage_concurrent_writes_row_facts1.duplicate_retry_creation_returns_one_shared_child_count_rows_2(
                (source["id"],)
            ),
            1,
        )

    def test_registered_import_uses_identity_and_is_idempotent(self):
        record = {
            "email": "imported@example.test",
            "password": "password-for-test",
            "client_id": "client-for-test",
            "refresh_token": "refresh-for-test",
            "access_token": "token-for-test",
        }

        with patch("core.email.email_butler.client._request") as remote:
            self.assertEqual(db.import_registered_email_accounts([record, record], "outlook"), (1, 1))
            self.assertIsNotNone(record_reads.find_account_by_email(record["email"]))
            self.assertEqual(db.import_registered_email_accounts([record], "outlook"), (0, 1))
        remote.assert_not_called()
        account = record_reads.find_account_by_email(record["email"], lower=True)
        pool = record_reads.find_outlook_mailbox_by_email(record["email"], lower=True)
        self.assertIsNotNone(account)
        self.assertEqual(pool["status"], "used")
        self.assertEqual(pool["registered_account_id"], account["id"])
        self.assertEqual(pool["service_sync_state"], "local_only")
        self.assertEqual(pool["service_fact_scope"], "local")
        self.assertEqual(record_reads.count_accounts(), 1)
        self.assertEqual(record_reads.count_outlook_mailboxes(), 1)

    def test_startup_recovery_only_changes_rows_and_never_deletes(self):
        job_ids = [
            record_fixtures.create_registration_job(
                {
                    "job_uuid": f"recovery-{status}",
                    "status": status,
                }
            )
            for status in ("success", "running", "queued")
        ]
        account_ids = [
            record_fixtures.create_account(
                {
                    "email": f"recovery-{index}@example.test",
                    "live_check_status": status,
                }
            )
            for index, status in enumerate(("success", "running"))
        ]
        before_jobs = record_reads.count_registration_jobs()
        before_accounts = record_reads.count_accounts()

        db.recover_interrupted_registration_jobs()
        db.recover_interrupted_live_checks()

        self.assertEqual(record_reads.count_registration_jobs(), before_jobs)
        self.assertEqual(record_reads.count_accounts(), before_accounts)
        self.assertEqual(record_fixtures.snapshot_registration_job(job_ids[0])["status"], "success")
        self.assertEqual(record_fixtures.snapshot_account(account_ids[0])["live_check_status"], "success")
