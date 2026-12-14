# -*- coding: utf-8 -*-
"""异常巡检只调用替身网络入口，修复阶段使用独立 PostgreSQL schema。"""
import importlib
import json
from contextlib import ExitStack
from unittest.mock import patch

from core.operations import task_gateway
from core.storage import codex
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import record_fixtures
from tests.storage_support import integration_record_reads
from tests.storage_support import integration_lifecycle


from tests.integrations.sub2api_monitor_reauthorization_cases import Sub2ApiMonitorReauthorizationCases
from tests.integrations.sub2api_monitor_continuation_cases import Sub2ApiMonitorContinuationCases
from tests.integrations.sub2api_monitor_scheduler_cases import Sub2ApiMonitorSchedulerCases

class Sub2ApiMonitorTests(Sub2ApiMonitorReauthorizationCases, Sub2ApiMonitorContinuationCases, Sub2ApiMonitorSchedulerCases, PostgresTestCase):
    def setUp(self):
        self.monitor = importlib.import_module("core.integrations.sub2api.monitor")
        self.store = importlib.import_module("core.storage.sub2api")
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.account = {"id": 42, "email": "monitor@example.test", "extra_json": {"account_password": "saved-password"}}
        self.content = {"email": self.account["email"], "account_id": "fixture-workspace", "user_id": "fixture-member",
                        "access_token": "local-access", "refresh_token": "local-refresh"}
        self.credential = {"filename": "monitor.json", "email": self.account["email"], "archived": False}
        self.remote = [{"id": 7, "status": "error", "credentials": {
            "email": "MONITOR@example.test", "chatgpt_account_id": "fixture-workspace", "chatgpt_user_id": "fixture-member",
        }, "error_message": "401 unauthorized"}]
        self.patch("client.configured_backend_identity", return_value="test-backend")
        self.fetch = self.patch("client.list_configured_error_accounts", side_effect=lambda **_: self.remote)
        self.drain = self.patch("jobs.enqueue_due", return_value={"queued": 0})
        self.sync = self.patch("jobs.queue_sync", return_value={"accepted": True, "pending": True, "items": [{"status": "queued"}]})
        self.refresh = self.patch("token_refresh_service.enqueue_refresh", return_value={"accepted": True, "run_id": 11, "task_id": 10})
        self.oauth = self.patch("operation_service.enqueue_oauth", return_value={"accepted": True, "run_id": 21, "task_id": 20}, create=True)
        self.patch("db.list_codex_accounts", side_effect=lambda **_: [self.credential])
        self.patch("db.get_account_by_email", side_effect=lambda email: self.account if email.lower() == self.account["email"] else None)
        self.patch("db.get_account", side_effect=lambda account_id: self.account if account_id == 42 else None)
        self.patch("db.read_codex_credential", side_effect=lambda _: (json.dumps(self.content), ""))
        self.active = self.patch("operation_runtime_store.active_run_for_account", return_value=None)
        self.run = self.patch("operation_runtime_store.get_run", return_value={"id": 11, "status": "running"})
        self.stack.enter_context(patch.object(self.monitor.collection_store, "accounts", side_effect=self.collection_accounts))
        self.stack.enter_context(patch.object(self.monitor.collection_store, "snapshot", side_effect=self.collection_snapshot))
        self.stack.enter_context(patch.object(self.monitor.collection_store, "enqueue_due_many",
            side_effect=lambda *args, **kwargs: self.drain()))
        self.stack.enter_context(patch.object(self.monitor.monitor_collections.Scan, "flush", self.collection_flush()))
        self.patch("_now", return_value=1000.0)
        for key, value in {"SUB2API_MONITOR_ENABLED": True, "SUB2API_MONITOR_INTERVAL_SECONDS": 300,
                           "SUB2API_MONITOR_COOLDOWN_SECONDS": 300, "SUB2API_MONITOR_MAX_PER_CYCLE": 20,
                           "SUB2API_MONITOR_GROUP_IDS": "3", "SUB2API_UPLOAD_GROUP_IDS": "9"}.items():
            self.stack.enter_context(patch.object(self.monitor._cfg, key, value, create=True))

    def patch(self, name, **kwargs):
        return self.stack.enter_context(patch("core.integrations.sub2api.monitor." + name, **kwargs))

    def collection_accounts(self, account_ids, emails):
        """旧状态机 fixture 迁到集合读边界；真实 SQL 行为另由集合 PG 测试验证。"""
        result = {}
        for address in emails:
            row = self.monitor.db.get_account_by_email(address)
            if row:
                result[row["id"]] = row
        for account_id in account_ids:
            row = self.monitor.db.get_account(account_id)
            if row:
                result[row["id"]] = row
        return list(result.values())

    def collection_snapshot(self, backend, account_ids):
        states = {row["account_id"]: row for row in self.store.list_repairs(backend, active_only=False)
                  if row["account_id"] in account_ids}
        credentials = []
        for raw in self.monitor.db.list_codex_accounts(archived="all"):
            try:
                content = json.loads(self.monitor.db.read_codex_credential(raw["filename"])[0])
            except Exception:
                content = None
            credentials.append({**raw, "id": 1, "content": content})
        run_ids = {int(row.get("run_id") or 0) for row in states.values()} - {0}
        return {"states": states, "credentials": credentials,
                "runs": {key: self.run(key) for key in run_ids},
                "active": {key: value for key in account_ids if (value := self.active(key))},
                "jobs": []}

    def collection_flush(self):
        fixture = self

        def flush(scan, summary, **kwargs):
            for account_id, state in list(scan.changed.items()):
                fields = {key: value for key, value in state.items() if key in fixture.store._REPAIR_FIELDS}
                fixture.store.save_repair(scan.backend, account_id, **fields)
            for account, state in scan.oauth:
                result = fixture.oauth(account["id"], trigger="sub2api_monitor",
                    remote_account_ids=state["remote_account_ids"], backend_identity=scan.backend)
                if result.get("accepted") or result.get("busy"):
                    fixture.store.save_repair(scan.backend, account["id"], stage="reauth_wait",
                        run_id=result.get("run_id"), task_id=result.get("task_id"), last_code="reauth_pending")
                    summary["reauth_queued"] += int(bool(result.get("accepted")))
            for item in scan.sync:
                result = fixture.sync(item["filename"], remote_account_ids=item["remote_account_ids"],
                    trigger="sub2api_monitor", expected_backend=scan.backend)
                items = result.get("items") or []
                if any(row.get("status") in {"cancelled", "blocked_archived", "blocked_missing_credential",
                                             "blocked_credential_identity"} or (
                        not fixture.monitor._enabled() and row.get("status") == "pending"
                        and row.get("error_code") and not row.get("dispatch_requested")) for row in items):
                    code = "sub2api_sync_cancelled" if any(row.get("status") == "cancelled" for row in items) else "sync_requires_manual_review"
                    fixture.store.save_repair(scan.backend, item["account_id"], stage="waiting_manual",
                        manual_requested=False, last_code=code, next_attempt_at=fixture.monitor._now() + fixture.monitor._cooldown())

        return flush

    def seed_refresh_wait(self, *, manual_requested=False, targets=None):
        return self.store.save_repair("test-backend", 42, stage="refresh_wait", run_id=11,
            remote_account_ids=targets or [7], source_generation=self.monitor.jobs.credential_generation(self.content),
            source_credential={"credential_id": 1, "email": self.account["email"], "account_id": "fixture-workspace",
                               "user_id": "fixture-member", "targets": targets or [7]},
            manual_requested=manual_requested)


from tests.integrations.sub2api_monitor_filtering_cases import Sub2ApiMonitorFilteringCases

class ManualSub2ApiContinuationTests(Sub2ApiMonitorFilteringCases, PostgresTestCase):
    """手动巡检的后续阶段走真实任务、凭据和补传表。"""

    def setUp(self):
        from core.integrations.sub2api import monitor
        from core.storage import sub2api
        self.monitor, self.store = monitor, sub2api
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        self.email = "manual-monitor@example.test"
        self.account_id = record_fixtures.create_account( {"email": self.email})
        self.filename = "codex-manual-monitor.json"
        self.content = {"email": self.email, "account_id": "stable-chatgpt-account", "user_id": "stable-member",
                        "access_token": "old-access", "refresh_token": "old-refresh"}
        codex.save_codex_credential_record(self.filename, self.content)
        self.scan = self.stack.enter_context(patch.object(monitor.client, "list_configured_error_accounts", return_value=[
            {"id": remote_id, "credentials": {"email": self.email, "chatgpt_account_id": "stable-chatgpt-account",
                                                "chatgpt_user_id": "stable-member"},
             "error_message": "401 unauthorized"} for remote_id in (71, 72)
        ]))
        self.stack.enter_context(patch.object(monitor.client, "configured_backend_identity", return_value="manual-backend"))
        self.stack.enter_context(patch.object(monitor.client, "configured_upload_options", return_value={}))
        self.stack.enter_context(patch.object(task_gateway, "notify_dispatch"))
        self.refresh = self.stack.enter_context(patch.object(monitor.token_refresh_service, "enqueue_refresh", side_effect=self.enqueue_refresh))
        self.oauth = self.stack.enter_context(patch.object(monitor.operation_service, "enqueue_oauth"))
        self.stack.enter_context(patch.object(monitor, "_automatic_login_ready", return_value=True))
        self.stack.enter_context(patch.object(monitor.operation_service, "_config_snapshot",
            return_value={"oauth_driver": "protocol"}))
        self.stack.enter_context(patch.object(monitor.operation_service, "_feature_ready", return_value=(True, "")))
        self.stack.enter_context(patch.object(monitor.operation_service, "_deployment_unavailable", return_value=None))
        for key in ("SUB2API_MONITOR_ENABLED", "SUB2API_SYNC_RETRY_ENABLED"):
            self.stack.enter_context(patch.object(monitor._cfg, key, False))
        self.settlement_fixture = install_native_settlement_fixture(self, timeout=10)

    def tearDown(self):
        self.settlement_fixture.close()

    def execute(self, run_id):
        result = task_gateway._execute_operation_handler("sub2api_sync", run_id)
        self.settlement_fixture.wait_for_run_released(run_id)
        return result

    def enqueue_refresh(self, filename, **kwargs):
        return task_gateway.submit_durable_operation(task_type="codex_token_refresh", account_id=self.account_id,
            email=self.email, trigger="sub2api_monitor", dispatch=False)

    def seed_legacy_refresh_wait(self):
        run = self.enqueue_refresh(self.filename)
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        return self.store.save_repair("manual-backend", self.account_id, stage="refresh_wait",
            run_id=run["run_id"], task_id=run["task_id"], manual_requested=True, remote_account_ids=[71, 72],
            source_generation=self.monitor.jobs.credential_generation(self.content),
            source_credential={"credential_id": credential["id"], "email": self.email,
                               "account_id": "stable-chatgpt-account", "user_id": "stable-member", "targets": [71, 72]})
