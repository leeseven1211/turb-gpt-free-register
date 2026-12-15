"""GETs read deployed schemas, including when the database login can write."""
from tests.storage_support import legacy_compatibility_probes as compat_probes
import logging
import os
from contextlib import contextmanager
from unittest.mock import patch

from flask import Flask

from core import account_task_store, operation_task_store
from core.operations import query_service
from core.storage import registration
from tests.support_pg import PostgresTestCase, drop_schema, temporary_schema_name
from webui.routes.accounts import create_accounts_blueprint
from webui.routes.jobs import create_jobs_blueprint
from webui.routes.operations import create_operations_blueprint
from webui.runtime import WebUIContext
from tests.storage_support import record_fixtures, isolation
from tests.storage_support import operations_readonly as fixture


class TaskCenterReadonlyTests(PostgresTestCase):
    def setUp(self):
        legacy_schema = patch.object(account_task_store, "_SCHEMA", self.schema)
        legacy_schema.start()
        self.addCleanup(legacy_schema.stop)
        app = Flask(__name__)
        context = WebUIContext(app, logging.getLogger(__name__))
        for blueprint in (create_operations_blueprint, create_accounts_blueprint, create_jobs_blueprint):
            app.register_blueprint(blueprint(context))
        self.client = app.test_client()

    @contextmanager
    def _read_sql_only(self):
        with fixture.trace_read_statements() as statements:
            yield
        self.assertTrue(statements)
        self.assertEqual([], [row for row in statements if not row["read_only"]])

    def test_cold_reads_match_writable_queries_without_attempting_maintenance(self):
        task = operation_task_store.create_runtime_task(
            task_type="test_read_only", account_id=None, email="", trigger="test",
        )
        task_id, run_id = task["id"], task["run"]["id"]
        legacy = account_task_store.create_task(task_type="test_legacy", account_id=None, email="", trigger="test")
        operation_task_store.sync_account_task(legacy)
        mapped = operation_task_store.find_task_by_source("account_action_tasks", str(legacy))["id"]
        routes = [
            (f"/api/operations?task_id={task_id}", lambda p: (p["total"], p["items"][0]["id"], p["facets"])),
            (f"/api/operations/{task_id}", lambda p: (p["task"]["id"], p["task"]["runs"][0]["id"])),
            (f"/api/operations/{task_id}/runs/{run_id}/progress", lambda p: p["progress"]["outcome"]),
            (f"/api/operations/{task_id}/runs/{run_id}/events", lambda p: p["items"]),
            ("/api/operations?type=test_legacy", lambda p: (p["items"][0]["id"], p["total"])),
            (f"/api/operations/{mapped}", lambda p: (p["task"]["id"], p["task"]["runs"][0]["source_id"])),
            (f"/api/operations/{task_id}/runs/{run_id}/logs", lambda p: p["items"]),
        ]
        expected = [project(self.client.get(path).get_json()) for path, project in routes]
        self.assertEqual((1, task_id), expected[0][:2])
        self.assertEqual((task_id, run_id), expected[1])
        self.assertEqual((mapped, 1), expected[4])
        self.assertEqual((mapped, str(legacy)), expected[5])
        isolation.reset_cache()
        ready = compat_probes.legacy_cache_keys()
        with fixture.reader_scope(readonly=True), self._read_sql_only():
            for (path, project), data in zip(routes, expected):
                with self.subTest(path=path):
                    response = self.client.get(path)
                    self.assertEqual(200, response.status_code)
                    self.assertEqual(data, project(response.get_json()))
        self.assertEqual(ready, compat_probes.legacy_cache_keys())

    def _linked_job(self):
        operation_task_store.init()
        email = "linked-reader@example.test"
        account = record_fixtures.create_account({"email": email})
        job = record_fixtures.create_registration_job({
            "status": "failed", "job_type": "registration", "batch_id": "linked", "batch_index": 1,
            "email": email, "account_id": account,
        })
        attempt = registration.create_attempt(email, root_job_id=job)
        record_fixtures.update_registration_job(job, {"attempt_id": attempt["id"]})
        operation_task_store.sync_registration_job(job)
        task = operation_task_store.find_task_by_source("registration_chains", f"{job}:registration")
        return account, job, task["id"]

    @staticmethod
    def _card_identity(payload):
        card, = payload["progress_batch"]["items"]
        return card["id"], card["operation_task_id"]

    def test_cold_gets_with_linked_attempt_work_under_jobs_read_lock(self):
        account, job, task = self._linked_job()
        routes = (
            ("/api/accounts", lambda p: (p["items"][0]["id"], p["items"][0]["registration_retry"]["source_job_id"]), (account, job)),
            ("/api/jobs?view=batch", self._card_identity, (job, task)),
            (f"/api/jobs/{job}/progress", lambda p: (p["job"]["id"], p["job"]["operation_task_id"]), (job, task)),
            ("/api/operations?type=registration", lambda p: p["items"][0]["id"], task),
            (f"/api/operations/{task}", lambda p: p["task"]["id"], task),
        )
        # Each DSN is a fresh in-process cache key. Bound the old bug's wait.
        with fixture.hold_registration_read_lock():
            for readonly in ("off", "on"):
                with fixture.reader_scope(readonly=readonly == "on", bounded=True):
                    for path, project, expected in routes:
                        with self.subTest(readonly=readonly, path=path), self._read_sql_only():
                            response = self.client.get(path)
                            self.assertEqual(200, response.status_code)
                            self.assertEqual(expected, project(response.get_json()))

    def test_optional_registration_facts_and_progress_can_be_unavailable(self):
        _, job, task = self._linked_job()
        email = "legacy@example.test"
        account = record_fixtures.create_account({"email": email, "codex_status": "failed"})
        other = record_fixtures.create_registration_job({
            "status": "failed", "job_type": "registration", "batch_id": "linked", "batch_index": 2,
            "email": email, "account_id": account,
        })
        fixture.hide_optional_registration_facts()
        try:
            for path in ("/api/jobs?view=batch", f"/api/jobs/{job}/progress", "/api/accounts"):
                with self.subTest(path=path), self._read_sql_only():
                    response = self.client.get(path)
                    self.assertEqual(200, response.status_code)
                    payload = response.get_json()
                    if path.startswith("/api/accounts"):
                        self.assertFalse(any(row["registration_retry"]["available"] for row in payload["items"]))
                    else:
                        if "job" in payload:
                            item = payload["job"]
                            self.assertNotIn("operation_task_id", item)
                        else:
                            by_id = {row["id"]: row for row in payload["progress_batch"]["items"]}
                            self.assertTrue(by_id[other]["retryable"])
                            item = by_id[job]
                            # 终态卡片只需日志绑定，缺少事件表仍能定位已映射的任务。
                            self.assertEqual(task, item["operation_task_id"])
                        self.assertIs(item.get("retryable", False), False)
        finally:
            fixture.restore_optional_registration_facts()

    def test_batch_card_omits_log_binding_when_projection_tasks_are_missing(self):
        _, job, _ = self._linked_job()
        fixture.hide_projected_tasks()
        try:
            with self._read_sql_only():
                response = self.client.get("/api/jobs?view=batch&progress_detail=0")
            self.assertEqual(200, response.status_code)
            card, = response.get_json()["progress_batch"]["items"]
            self.assertEqual(job, card["id"])
            self.assertNotIn("operation_task_id", card)
        finally:
            fixture.restore_projected_tasks()

    def test_failed_registration_keeps_verified_retry_reason_on_cold_reader(self):
        operation_task_store.init()
        stamp = "2026-01-02T03:04:05"
        email = "task-reader@example.test"
        job = {"job_type": "registration", "created_at": stamp, "updated_at": stamp, "email": email}
        job_id = record_fixtures.create_registration_job(dict(job, status="failed"))
        attempt = registration.create_attempt(email, root_job_id=job_id)
        record_fixtures.update_registration_job(job_id, {"attempt_id": attempt["id"]})
        retry_id = record_fixtures.create_registration_job(dict(job, status="success", root_job_id=job_id))
        operation_task_store.sync_registration_job(job_id)
        path = "/api/operations?type=registration"
        for readonly in (False, True):
            with fixture.reader_scope(readonly=readonly):
                item = self.client.get(path).get_json()["items"][0]
                for task in (item, self.client.get(f"/api/operations/{item['id']}").get_json()["task"]):
                    self.assertFalse(task["retryable"])
                    self.assertEqual(f"后续重试任务 #{retry_id} 已成功", task["retry_reason"])
                    self.assertEqual([], task["next_actions"])

    def test_warm_list_reuses_its_query_connection(self):
        operation_task_store.init()
        path = "/api/operations"
        wrapped = query_service.list_operations
        counts = []
        for read in (wrapped.__wrapped__, wrapped):
            with patch.object(query_service, "list_operations", read), fixture.count_connection_borrows() as borrow:
                self.assertEqual(200, self.client.get(path).status_code)
                counts.append(len(borrow))
        # 一条连接读列表与 facets，另一条读 batches。
        self.assertEqual([2, 2], counts)

    def test_missing_read_schema_returns_unavailable_even_on_writable_database(self):
        empty = temporary_schema_name("task_query_missing")
        self.addCleanup(drop_schema, empty)
        with patch.dict(os.environ, TURB_DB_SCHEMA=empty), patch.object(account_task_store, "_SCHEMA", empty):
            for readonly in (True, False):
                with fixture.reader_scope(readonly=readonly):
                    for path in ("/api/operations", "/api/accounts", "/api/jobs?view=batch", "/api/jobs/1/progress"):
                        with self.subTest(path=path), self._read_sql_only():
                            response = self.client.get(path)
                            self.assertEqual(503, response.status_code)
                            self.assertEqual("task_schema_not_ready", response.get_json()["error_code"])
            self.assertIsNone(fixture.namespace_exists(empty))
