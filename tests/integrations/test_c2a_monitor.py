import os
from unittest.mock import Mock, patch

from config import c2a as config
from core.integrations.c2a import client
from core.operations import task_gateway
from core.storage.operations import bulk, runtime
from tests.support_pg import PostgresTestCase
from tests.integrations.c2a_monitor_fixture import C2AMonitorFixture, remote
from tests.storage_support import c2a_monitor_facts as db_facts
from tests.storage_support import integration_private_facts


class C2AMonitorTests(C2AMonitorFixture, PostgresTestCase):
    def test_hourly_scan_submits_refresh_in_the_same_run(self):
        account_id = self._seed_account("hourly@example.test")
        self.remote_list.return_value = [remote("original", "hourly@example.test")]

        with patch.object(config, "C2A_MONITOR_INTERVAL_SECONDS", 3600):
            result = self._scan()
            self.assertEqual(result["refresh_queued"], 1)
            batch_id = int(result["batch_refs"][0]["batch_id"])
            self.assertEqual(bulk.list_targets(batch_id)["items"][0]["account_id"], account_id)
            self.assertEqual(self._scan()["refresh_queued"], 0)

        self.assertEqual(self._selection_count(), 1)

    def _assert_scan_recovers_expired_refresh_selection(self, *, cleaned):
        account_id = self._seed_account("expired-selection@example.test")
        self.remote_list.return_value = [remote("original", "expired-selection@example.test")]
        with patch.object(bulk, "freeze_selection", side_effect=task_gateway.OperationCancelled("合成取消")):
            with self.assertRaises(task_gateway.OperationCancelled):
                self._scan()
        intent = self.store.list_repairs(self.backend)[0]
        old_id = bulk.find_selection_request(f"{intent['refresh_key']}:selection")["id"]
        integration_private_facts.operations_bulk_freeze_selection(old_id)
        db_facts._assert_scan_recovers_expired_refresh_selection_fixture(old_id)
        if cleaned:
            self.assertEqual(bulk.expire_selections(), 1)

        result = self._scan()

        self.assertEqual(result["refresh_queued"], 1)
        row = self.store.list_repairs(self.backend)[0]
        self.assertEqual(row["account_id"], account_id)
        self.assertNotEqual(row["selection_id"], old_id)
        self.assertEqual(row["refresh_failure_count"], 0)
        self.assertEqual(self._selection_count(), 2)

    def test_scan_recovers_an_expired_refresh_selection_in_place(self):
        self._assert_scan_recovers_expired_refresh_selection(cleaned=True)

    def test_scan_recovers_overdue_selection_before_expiry_cleanup(self):
        self._assert_scan_recovers_expired_refresh_selection(cleaned=False)

    def test_batches_expired_accounts_and_syncs_confirmed_item_while_batch_active(self):
        from core.bulk_operations.adapters import submit_chunk

        first = self._seed_account("first@example.test")
        second = self._seed_account("second@example.test")
        batch_id = self._start_refresh([
            remote("remote-1", "first@example.test"),
            remote("remote-1b", "first@example.test"),
            remote("remote-2", "second@example.test"),
        ])
        targets = bulk.list_targets(batch_id)["items"]
        self.assertEqual({row["outcome"] for row in targets}, {"pending_submit"})
        self._scan()
        self.assertEqual(self.monitor.status()["repair_stages"], {"refresh_wait": 2})
        self.assertEqual(bulk.process_batch(batch_id, submit_chunk)["submitted"], 2)
        targeted = bulk.list_targets(batch_id)["items"]
        self.assertEqual({row["account_id"] for row in targeted}, {first, second})
        first_run = next(row["run_id"] for row in targeted if row["account_id"] == first)
        self._scan()
        self.assertFalse(self.queued_upload.called, "等待中的刷新不得产生 C2A 写入任务")

        def finish_then_read(*args, **kwargs):
            self._finish_refreshed(first, "first@example.test", first_run)
            return list_targets(*args, **kwargs)

        list_targets = bulk.list_targets
        with patch.object(config, "C2A_MONITOR_ENABLED", False), patch.object(bulk, "list_targets", side_effect=finish_then_read):
            self.remote_list.side_effect = AssertionError("关闭后不能重新扫描远端")
            result = self._scan(continuation_only=True)
        self.assertEqual([call.args[1] for call in self.queued_upload.call_args_list], ["remote-1"])
        self.assertEqual(result["batch_refs"], [{"batch_id": str(batch_id), "round_id": str(bulk.get_batch(batch_id)["initial_round_id"])}])
        job = self.store.list_repairs(self.backend)[0]["targets"]["remote-1"]
        self.assertEqual(result["child_tasks"], [{
            "task_id": str(job["task_id"]), "run_id": str(job["run_id"]), "task_type": "c2a_session_reimport", "status": "queued",
        }])
        self.assertEqual(self.monitor.status()["repair_stages"], {"refresh_wait": 1, "sync_wait": 1})
        runtime.finish_run(job["run_id"], status="success", result_summary={"ok": True})
        self._scan(continuation_only=True)
        self.assertEqual([call.args[1] for call in self.queued_upload.call_args_list], ["remote-1", "remote-1b"])

    def test_remote_list_error_still_advances_persisted_sync(self):
        self._seed_account("latest@example.test", fresh=True)
        self.remote_list.return_value = [remote("existing", "latest@example.test", access_token_issued_at=self.now - 1800)]
        self._scan()
        self.assertEqual(len(self.queued_upload.call_args_list), 1)
        job = self.store.list_repairs(self.backend)[0]["targets"]["existing"]
        runtime.finish_run(job["run_id"], status="success", result_summary={"ok": True})
        self.remote_list.side_effect = client.C2AError("scan_accounts", "c2a_timeout", "合成错误")
        result = self._scan()
        self.assertEqual(result["error_code"], "c2a_timeout")
        self.assertEqual(self.monitor.status()["repair_stages"], {"done": 1})

    def test_unknown_upload_retries_after_cooldown_and_reuses_persisted_generation(self):
        self._seed_account("retry@example.test", fresh=True)
        self.remote_list.return_value = [remote("existing", "retry@example.test", access_token_issued_at=self.now - 1800)]
        self._scan()
        first_call = self.queued_upload.call_args
        job = self.store.list_repairs(self.backend)[0]["targets"]["existing"]
        runtime.finish_run(job["run_id"], status="attention_required", result_summary={"outcome": "request_unknown"})
        self._scan()
        self._scan()
        self.assertEqual(self.queued_upload.call_count, 1)
        retry_at = self.store.list_repairs(self.backend)[0]["targets"]["existing"]["next_attempt_at"]
        with patch.object(self.monitor.time, "time", return_value=retry_at + 1):
            self._scan()
        self.assertEqual(self.queued_upload.call_count, 2)
        self.assertEqual(self.queued_upload.call_args.args[1], "existing")
        self.assertNotEqual(self.queued_upload.call_args.kwargs["idempotency_key"], first_call.kwargs["idempotency_key"])

    def test_cancelled_upload_is_reopened_only_by_manual_scan(self):
        self._seed_account("stop@example.test", fresh=True)
        self.remote_list.return_value = [remote("original", "stop@example.test", access_token_issued_at=self.now - 1800)]
        self._scan()
        job = self.store.list_repairs(self.backend)[0]["targets"]["original"]
        runtime.request_run_cancel(job["run_id"], reason="用户取消")
        self._scan()
        retry_at = self.store.list_repairs(self.backend)[0]["next_attempt_at"]
        with patch.object(self.monitor.time, "time", return_value=retry_at + 1):
            self._scan()
            self.assertEqual(self.queued_upload.call_count, 1)
            self.assertEqual(self.monitor.status()["repair_stages"], {"cancelled": 1})
            self._scan(force=True)
        self.assertEqual(self.queued_upload.call_count, 2)

    def test_remote_non_credential_failures_are_not_reauthenticated(self):
        self.remote_list.return_value = [
            remote("disabled", "disabled@example.test", backend_status="禁用", status_category="disabled", enabled=False),
            remote("limited", "limited@example.test", status_reason_code="rate_limited"),
            remote("quota", "quota@example.test", backend_status="限流", status_reason_code="image_quota_exhausted"),
            remote("error", "error@example.test", status_reason_code="remote_check_failed", credential_availability="usable",
                   access_token_status="valid", access_token_expires_at=self.now + 3600),
            remote("pending", "pending@example.test", status_reason_code="verification_pending", credential_availability="usable",
                   access_token_status="valid", access_token_expires_at=self.now + 3600),
            remote("unexpected", "unexpected@example.test", access_token_status="valid", credential_availability="usable",
                   backend_status="异常", status_reason_code=""),
        ]
        result = self._scan()
        self.assertEqual(result["reasons"], {
            "c2a_remote_account_disabled": 1,
            "c2a_remote_rate_limited": 1,
            "c2a_remote_quota_exhausted": 1,
            "c2a_remote_temporarily_unavailable": 1,
            "c2a_remote_verification_pending": 1,
            "c2a_remote_diagnostic_missing": 1,
        })
        self.assertEqual(self.store.list_repairs(self.backend), [])

    def test_hard_credential_failure_takes_priority_over_inconclusive_probe(self):
        accounts = [self._seed_account(email) for email in ("pending@example.test", "check@example.test")]
        self.remote_list.return_value = [
            remote("pending", "pending@example.test", status_reason_code="verification_pending", credential_availability="recoverable",
                   access_token_status="valid", access_token_expires_at=self.now - 30),
            remote("check", "check@example.test", status_reason_code="remote_check_failed", credential_availability="recoverable"),
        ]
        self._scan()
        self.assertEqual([row["account_id"] for row in self.store.list_repairs(self.backend)], accounts)

    def test_result_summary_keeps_reason_codes_after_persistence(self):
        self._seed_account("unchanged@example.test")
        batch_id = self._start_refresh([remote("original", "unchanged@example.test")])
        from core.bulk_operations.adapters import submit_chunk

        bulk.process_batch(batch_id, submit_chunk)
        run_id = bulk.list_targets(batch_id)["items"][0]["run_id"]
        runtime.claim_run(run_id, execution_id="c2a-test-unchanged", worker_pid=os.getpid())
        self._set_refresh_receipt(run_id, "confirmed")
        runtime.finish_run(run_id, status="success", result_summary={"ok": True, "remote_receipt_state": "confirmed"})
        bulk.project_pending()
        context = Mock(run={"data": {"backend_identity": self.backend}})
        result = self.monitor._handle_scan(context)
        scan_id = integration_private_facts.operations_runtime_create_runtime_task(
            task_type=self.monitor.TASK_TYPE, account_id=None, email="", source_id="c2a-test-reason-scrub",
        )["run"]["id"]
        runtime.finish_run(scan_id, status=result.status, result_summary=result.summary)
        self.assertEqual(runtime.get_run(scan_id)["result_summary"]["reasons"], [{
            "code": "c2a_refresh_token_unchanged", "count": 1,
        }])
        self.assertEqual(self.store.list_repairs(self.backend)[0].get("refresh_failure_count"), 1)

    def test_cycle_limit_is_shared_by_refresh_and_upload(self):
        previous = self._seed_account("previous@example.test")
        self.remote_list.return_value = [remote("previous", "previous@example.test")]
        row = self._leave_refresh_pending()
        row.update(stage="refresh_retry", next_attempt_at=self.now)
        self.store.save_repairs(self.backend, [row])
        self._seed_account("fresh@example.test", fresh=True)
        self.remote_list.return_value.append(remote("fresh", "fresh@example.test", access_token_issued_at=self.now - 1800))
        with patch.object(config, "C2A_MONITOR_MAX_PER_CYCLE", 1), patch.object(
            self.monitor.bulk_service, "create_selection", wraps=self.monitor.bulk_service.create_selection,
        ) as select:
            self._scan()
            self.assertEqual(select.call_count, 1)
            self.assertEqual(select.call_args.args[0]["source"]["ids"], [previous])
            self.assertFalse(self.queued_upload.called)

    def test_parallel_scan_does_not_report_an_empty_success(self):
        with self.store.scan_lock(self.backend) as acquired:
            self.assertTrue(acquired)
            result = self._scan()
        self.assertFalse(result["ok"])
        self.assertEqual(result["error_code"], "c2a_scan_in_progress")
        self.assertFalse(self.remote_list.called)

    def test_uncertain_local_submission_reuses_intent_after_cancellation(self):
        self._seed_account("resume@example.test", fresh=True)
        self.remote_list.return_value = [remote("original", "resume@example.test", access_token_issued_at=self.now - 1800)]
        context = Mock()
        context.checkpoint.side_effect = [None, task_gateway.OperationCancelled("合成取消")]
        with self.assertRaises(task_gateway.OperationCancelled):
            self._scan(context=context)
        self.assertFalse(self.queued_upload.called)
        target = self.store.list_repairs(self.backend)[0]["targets"]["original"]
        self.assertTrue(target["key"])
        self._scan(continuation_only=True)
        self.assertEqual(self.queued_upload.call_args.kwargs["idempotency_key"], target["key"])

    def test_backend_change_after_listing_preserves_existing_intents(self):
        self._seed_account("bound@example.test", fresh=True)
        self.remote_list.return_value = [remote("original", "bound@example.test", access_token_issued_at=self.now - 1800)]
        self._scan()
        before = self.store.list_repairs(self.backend)
        with patch.object(client, "configured_backend_identity", return_value="b" * 64):
            result = self._scan()
        self.assertEqual(result["error_code"], "c2a_backend_changed")
        self.assertEqual(self.store.list_repairs(self.backend), before)
        self.assertEqual(self.queued_upload.call_count, 1)
