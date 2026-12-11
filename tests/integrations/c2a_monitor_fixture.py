import base64
import importlib.util
import json
import os
import time
from contextlib import ExitStack
from unittest.mock import Mock, patch

from config import c2a as config
from core import db
from core.integrations.c2a import client
from core.storage import postgres, records
from core.storage.operations import bulk, runtime


def at(email, *, issued, expires):
    claims = {"iat": issued, "exp": expires, "https://api.openai.com/profile": {"email": email}}
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"eyJhbGciOiJub25lIn0.{payload}.isolated-test-signature"


def remote(remote_id, email, **changes):
    return {
        "id": remote_id, "email": email, "enabled": True, "backend_status": "正常", "status_category": "abnormal",
        "status_reason_code": "credentials_unavailable", "credential_availability": "unavailable",
        "access_token_status": "invalid", **changes,
    }


class C2AMonitorFixture:
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("core.integrations.c2a.monitor"), "C2A 巡检尚未实现")
        from core.integrations.c2a import monitor
        from core.storage import c2a

        self.monitor = monitor
        self.store = c2a
        self.backend = "a" * 64
        self.now = int(time.time())
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(config, "C2A_MONITOR_ENABLED", True, create=True))
        self.stack.enter_context(patch.object(config, "C2A_MONITOR_COOLDOWN_SECONDS", 300, create=True))
        self.stack.enter_context(patch.object(client, "configured_backend_identity", return_value=self.backend))
        self.stack.enter_context(patch("core.bulk_operations.catalog.capture_settings", return_value={
            "parameters": {}, "config_revision": "12", "config_snapshot": {},
        }))
        self.stack.enter_context(patch("core.accounts.liveness.service.deployment_unavailable", return_value=None))
        self.remote_list = self.stack.enter_context(patch.object(client, "list_configured_accounts", return_value=[], create=True))
        self.queued_upload = Mock(side_effect=self._queue_target)
        # 状态机用例隔离受理边界；真实集合事务由 test_c2a_monitor_submission 覆盖。
        self.stack.enter_context(patch.object(
            monitor.monitor_submission, "queue_targets",
            side_effect=lambda targets, *, expected_backend, trigger: [
                self.queued_upload(account, remote_id, expected_backend=expected_backend,
                                   idempotency_key=key, trigger=trigger)
                for account, remote_id, key in targets
            ],
        ))
        self.store.init()
        bulk.init()

    def _queue_target(self, account, remote_id, *, expected_backend, idempotency_key, trigger):
        created = runtime.create_runtime_task(
            task_type="c2a_session_reimport", account_id=account["id"], email=account["email"],
            trigger=trigger, source_id=idempotency_key,
            data={"backend_identity": expected_backend, "remote_account_id": remote_id, "monitor_managed": True},
        )
        return {"accepted": True, "task_id": created["id"], "run_id": created["run"]["id"]}

    def _scan(self, **options):
        return self.monitor._scan(self.backend, **options)

    def _seed_account(self, email, *, fresh=False):
        token = at(email, issued=self.now - (120 if fresh else 7200), expires=self.now + (3600 if fresh else -60))
        return self.seed(records.ACCOUNTS, [{"email": email, "status": "success", "access_token": token}])[0]

    def _start_refresh(self, rows):
        self.remote_list.return_value = rows
        previous = {row["id"] for row in bulk.list_batches()["items"]}
        result = self._scan()
        batch_ids = {int(ref["batch_id"]) for ref in result["batch_refs"]} - previous
        self.assertEqual(len(batch_ids), 1)
        return batch_ids.pop()

    def _leave_refresh_pending(self):
        with patch.object(self.monitor, "execution_allowed", return_value=False):
            self._scan()
        return self.store.list_repairs(self.backend)[0]

    def _set_refresh_receipt(self, run_id, receipt_state):
        table = postgres.qualified("operation_runs")
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {table} SET data=data || %s::jsonb WHERE id=%s",
                (json.dumps({"remote_intent": {"kind": "remote_write", "action": "token_refresh", "receipt_state": receipt_state}}), run_id),
            )

    def _finish_refreshed(self, account_id, email, run_id):
        self.assertTrue(db.update_account_liveness(account_id, {
            "ok": True, "status": "live",
            "access_token": at(email, issued=self.now, expires=self.now + 7200),
        }))
        self._set_refresh_receipt(run_id, "confirmed")
        runtime.finish_run(run_id, status="success", result_summary={
            "ok": True, "remote_receipt_state": "confirmed", "validation_method": "email_otp",
        })
        bulk.project_pending()

    def _fail_refresh(self, batch_id, *, receipt_unknown=False):
        from core.bulk_operations.adapters import submit_chunk

        self.assertEqual(bulk.process_batch(batch_id, submit_chunk)["submitted"], 1)
        target = bulk.list_targets(batch_id)["items"][0]
        run_id = target["run_id"]
        run = runtime.claim_run(run_id, execution_id=f"c2a-test-failure-{run_id}", worker_pid=os.getpid())
        self.assertEqual(run["status"], "running")
        if receipt_unknown:
            self._set_refresh_receipt(run_id, "started")
        # 在终结 Run 前模拟真实刷新 worker 对查活阶段的写回。
        self.assertTrue(db.update_account_liveness(target["account_id"], {
            "ok": False, "status": "failed", "error": "invalid_credentials",
        }))
        finished = runtime.finish_run(run_id, status="failed", result_summary={"error_code": "invalid_credentials"})
        if receipt_unknown:
            self.assertEqual(finished["status"], "attention_required")
            self.assertEqual(finished["result_summary"]["outcome"], "request_unknown")
        bulk.project_pending()
        self.assertEqual(bulk.list_targets(batch_id)["items"][0]["outcome"], "failed")
        return target

    def _fail_second_refresh(self, *, receipt_unknown=False):
        retry_at = self.store.list_repairs(self.backend)[0]["next_attempt_at"]
        with patch.object(self.monitor.time, "time", return_value=retry_at + 1):
            batch_id = self._start_refresh(self.remote_list.return_value)
            target = self._fail_refresh(batch_id, receipt_unknown=receipt_unknown)
            self._scan()
        return batch_id, target

    def _selection_count(self):
        selections = postgres.qualified("operation_selections")
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {selections}")
            return cur.fetchone()[0]
