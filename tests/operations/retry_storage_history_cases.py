"""TaskCenterRetryStorageTests 的History回归场景。"""
from __future__ import annotations
from core.storage.operations import store
from tests.storage_support import operations_retry_history as history
from tests.storage_support.operations_retry_transaction import retry_scope
from tests.storage_support import operations_legacy_retry_probe as probe
from tests.storage_support import record_fixtures


class HistoryTaskCenterRetryStorageCases:
    def test_hundred_append_runs_use_constant_sql_and_preserve_history(self):
        created = self.tasks(100)
        before = history.run_history()
        with retry_scope() as work, probe.count_statements() as statements:
            reply = work.retry([{"task_id": row["task_id"],
                "data": {"shared": "request", "request_only": "present"}} for row in created])
        print(f"任务中心 100 个原生 Task 重试 SQL={len(statements)}")
        self.assertEqual(len(reply), 100)
        self.assertTrue(all(row["accepted"] for row in reply.values()))
        self.assertLessEqual(len(statements), 12, f"实际 SQL：{len(statements)}")
        self.assertEqual(history.run_history(attempt=1), before)
        queued = history.run_history(attempt=2)
        self.assertEqual(len(queued), 100)
        for old, new in zip(before, queued, strict=True):
            self.assertEqual(new["task_id"], old["task_id"])
            self.assertEqual(new["status"], "queued")
            self.assertEqual(new["source_system"], old["source_system"])
            self.assertNotEqual(new["source_id"], old["source_id"])
            self.assertEqual(new["resource_family"], old["resource_family"])
            self.assertEqual(new["data"]["previous_only"], "preserved")
            self.assertEqual(new["data"]["task_only"], "preserved")
            self.assertEqual(new["data"]["shared"], "request")
            self.assertEqual(new["data"]["retry_trigger"], "manual_retry")
            self.assertNotIn("remote_intent", new["data"])
            self.assertNotIn("remote_receipt", new["data"])
            self.assertTrue(reply[new["task_id"]]["log_file"])
        self.assertEqual(len(history.event_history(queued_only=True)), 200)


    def test_mixed_rejections_and_duplicate_ids_do_not_touch_unselected_tasks(self):
        created = self.tasks(5)
        ids = [row["task_id"] for row in created]
        with retry_scope() as work:
            work.mark_task_running(ids[1])
            work.mark_task_deactivated(ids[2])
            work.mark_task_legacy(ids[3])
        unselected = history.task_history(task_id=ids[4])[0]
        with retry_scope() as work:
            reply = work.retry([{"task_id": ident} for ident in (ids[0], ids[0], ids[1], ids[2], ids[3], 999999)])
        self.assertEqual(len(reply), 5)
        self.assertTrue(reply[ids[0]]["accepted"])
        self.assertEqual(reply[ids[1]]["error"], "任务仍在执行")
        self.assertEqual(reply[ids[2]]["error"], "账号已废号，禁止重跑")
        self.assertIn("历史兼容任务", reply[ids[3]]["error"])
        self.assertEqual(reply[999999]["error"], "任务不存在")
        self.assertEqual(history.task_history(task_id=ids[4])[0], unselected)
        self.assertEqual(len(history.run_history(appended_only=True)), 1)


    def test_stage_reset_keeps_old_no_guard_and_current_trigger(self):
        plan = self.tasks(task_type="plan_check")[0]
        live = self.tasks(task_type="token_refresh", account_offset=1)[0]
        with retry_scope() as work:
            work.update_account(1, {'plan_check_status': 'running', 'plan_check_deadline_at': '2099-01-01T00:00:00', 'plan_check_queued_at': 'old', 'current_plan_type': 'plus'})
            work.update_account(2, {'live_check_status': 'running', 'live_check_queued_at': 'old', 'live_check_http_status': 503})
            reply = work.retry([{"task_id": plan["task_id"]},
                {"task_id": live["task_id"], "trigger": "custom_manual_retry"}])
        self.assertTrue(all(row["accepted"] for row in reply.values()))
        plan_account = record_fixtures.snapshot_account(1)
        self.assertEqual(plan_account["plan_check_status"], "queued")
        self.assertIsNone(plan_account["plan_check_deadline_at"])
        self.assertEqual(plan_account["current_plan_type"], "plus")
        live_account = record_fixtures.snapshot_account(2)
        self.assertEqual(live_account["live_check_status"], "queued")
        self.assertEqual(live_account["live_check_trigger"], "custom_manual_retry")
        self.assertIsNone(live_account["live_check_http_status"])


    def test_codex_state_keeps_asset_status_and_updates_promoted_timestamp(self):
        created = self.tasks(3, task_type="codex_retry")
        with retry_scope() as work:
            for ident, asset, legacy in ((1, "valid", "failed"), (2, "pending_confirmation", "failed"), (3, "", "success")):
                work.update_account(ident, {'codex_credential_state': asset, 'codex_status': legacy, 'codex_last_run_status': 'failed', 'updated_at': '2000-01-01T00:00:00'})
            reply = work.retry([{"task_id": row["task_id"], "codex_state": True} for row in created])
        for ident, legacy in ((1, "success"), (2, "pending_confirmation"), (3, "success")):
            account = record_fixtures.snapshot_account(ident)
            self.assertEqual(account["codex_status"], legacy)
            self.assertEqual(account["codex_execution_status"], "queued")
            self.assertEqual(account["codex_active_run_id"], reply[created[ident - 1]["task_id"]]["run_id"])
            self.assertEqual(account["codex_last_run_status"], "failed")
            self.assertNotEqual(account["updated_at"], "2000-01-01T00:00:00")


    def test_event_failure_rolls_back_append_task_and_account_state(self):
        created = self.tasks(3, task_type="plan_check")
        before_runs = history.run_history()
        before_tasks = history.task_history()
        before_account = record_fixtures.snapshot_account(1)
        with self.assertRaisesRegex(RuntimeError, "队列事件写入故障"):
            with retry_scope() as work, probe.fail_event_write(message="队列事件写入故障"):
                work.retry([{"task_id": row["task_id"]} for row in created])
        self.assertEqual(history.run_history(), before_runs)
        self.assertEqual(history.task_history(), before_tasks)
        self.assertEqual(record_fixtures.snapshot_account(1), before_account)


    def test_latest_attempt_and_expected_previous_id_are_checked_after_task_lock(self):
        original = self.tasks()[0]
        with retry_scope() as work:
            second = work.retry([{"task_id": original["task_id"]}])[original["task_id"]]
            work.fail_ninth_attempt(second['run_id'])
            work.set_task_status(original['task_id'], "failed")
            stale = work.retry([{"task_id": original["task_id"], "expected_previous_run_id": original["run_id"]}])
            self.assertTrue(stale[original["task_id"]]["dependency_stale"])
            third = work.retry([{"task_id": original["task_id"]}])[original["task_id"]]
        self.assertEqual(store.get_run(third["run_id"])["run_no"], 10)


    def test_other_task_unique_conflict_is_per_item_and_does_not_queue_its_account(self):
        created = self.tasks(2, task_type="plan_check")
        conflict = store.create_runtime_task(task_type="fixture_busy", account_id=1,
            email="center-retry-1@example.test")
        with retry_scope() as work:
            work.update_account(1, {'plan_check_status': 'failed'})
            reply = work.retry([{"task_id": row["task_id"]} for row in created])
        self.assertFalse(reply[created[0]["task_id"]]["accepted"])
        self.assertTrue(reply[created[0]["task_id"]]["busy"])
        self.assertTrue(reply[created[1]["task_id"]]["accepted"])
        self.assertEqual(record_fixtures.snapshot_account(1)["plan_check_status"], "failed")
        self.assertEqual(store.get_run(conflict["run"]["id"])["status"], "queued")
        self.assertEqual(len(history.run_history(task_id=created[0]['task_id'], appended_only=True)), 0)


    def test_helper_savepoint_rolls_back_partial_writes_if_caller_catches_failure(self):
        created = self.tasks(task_type="plan_check")[0]
        with retry_scope() as work:
            work.update_account(2, {'note': '调用方之前写入'})
            try:
                with probe.fail_event_write(message="回执写入失败"):
                    work.retry([{"task_id": created["task_id"]}])
            except RuntimeError:
                pass
        self.assertEqual(record_fixtures.snapshot_account(2)["note"], "调用方之前写入")
        self.assertEqual(len(history.run_history()), 1)
        self.assertEqual(history.task_history()[0]["last_run_id"], created["run_id"])


    def test_idle_shared_connection_does_not_commit_before_caller(self):
        created = self.tasks(task_type="plan_check")[0]
        with self.assertRaisesRegex(RuntimeError, "调用方回滚"):
            with retry_scope() as work:
                reply = work.retry([{"task_id": created["task_id"]}])
                self.assertTrue(reply[created["task_id"]]["accepted"])
                raise RuntimeError("调用方回滚")
        self.assertEqual(len(history.run_history()), 1)
        self.assertEqual(history.task_history()[0]["last_run_id"], created["run_id"])


    def test_parent_reopens_waiting_run_without_rewriting_previous_terminal_evidence(self):
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="parent@example.test", resource_family="completion_coordinator")
        child = store.create_runtime_task(task_type="twofa_setup", account_id=1,
            email="center-retry-1@example.test", source_system="webui_runtime",
            parent_task_id=parent["id"])
        with retry_scope() as work:
            work.set_run_status(parent['run']['id'], "partial_success")
            work.set_task_status(parent['id'], "partial_success")
            work.set_run_status(child['run']['id'], "failed")
            work.set_task_status(child['id'], "failed")
            reply = work.retry([{"task_id": child["id"]}])
        self.assertTrue(reply[child["id"]]["accepted"])
        self.assertEqual(store.get_run(parent["run"]["id"])["status"], "partial_success")
        after = history.task_history(task_id=parent['id'])[0]
        self.assertEqual(after["status"], "waiting")
        self.assertNotEqual(after["last_run_id"], parent["run"]["id"])
        self.assertEqual(store.get_run(after["last_run_id"])["status"], "waiting")
