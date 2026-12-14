"""注册补跑收口的主题行为回归。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from unittest.mock import patch
from core import db
from core.storage.operations import store as operation
from core.registration import service
from tests.storage_support import operations_followup_facts as fixture


class FollowupFencesCases:
    def test_late_child_success_does_not_overwrite_cancelled_or_stopped_parent_run(self):
        for terminal_status in ("cancelled", "stopped"):
            with self.subTest(terminal_status=terminal_status):
                queued = self.enqueue_child(source_tag=f"late-parent-{terminal_status}")
                parent_before = operation.get_task(self.parent_id, include_events=False)
                parent_run_id = int(parent_before["last_run_id"])
                parent_batch_id = int(parent_before["batch_id"])
                db.update_job(
                    self.job["id"],
                    status="partial_success",
                    email=self.email,
                    account_id=self.account_id,
                    error="历史 2FA 失败",
                )
                fixture.mark_parent_terminal(self.parent_id, parent_run_id, terminal_status)
                operation.finish_run(
                    queued["run_id"],
                    status="success",
                    result_summary={"ok": True},
                )

                parent_after, parent_run_after = self.persisted_task_run(self.parent_id, parent_run_id)
                self.assertEqual(terminal_status, parent_after["status"])
                self.assertEqual(terminal_status, parent_run_after["status"])
                self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])
                self.assertEqual("历史 2FA 失败", db.get_job(self.job["id"])["error_message"])
                self.assertEqual(parent_batch_id, parent_after["batch_id"])


    def test_closeout_defers_while_parent_batch_lock_is_held_then_repairs(self):
        queued = self.enqueue_child()
        from core.storage.operations import registration_completion

        with patch.object(
            registration_completion,
            "reconcile_parent_registration_job_for_child",
            return_value=False,
        ):
            operation.finish_run(queued["run_id"], status="success", result_summary={"ok": True})
        parent = operation.get_task(self.parent_id, include_events=False)
        batch_id = int(parent["batch_id"])

        def invoke_helper() -> bool:
            return fixture.reconcile_child(queued)

        for lock_kind in ("row", "advisory"):
            with self.subTest(lock_kind=lock_kind):
                db.update_job(
                    self.job["id"],
                    status="partial_success",
                    email=self.email,
                    account_id=self.account_id,
                    error="锁竞争下待收口",
                )
                batch_lock = fixture.ParentBatchLock(batch_id, lock_kind)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    holder = pool.submit(batch_lock.hold)
                    self.assertTrue(batch_lock.locked.wait(5))
                    helper = pool.submit(invoke_helper)
                    try:
                        changed = helper.result(timeout=2)
                    except TimeoutError:
                        self.fail(f"helper 在 {lock_kind} 锁竞争下阻塞")
                    finally:
                        batch_lock.release.set()
                    holder.result(timeout=5)
                self.assertFalse(changed)
                self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])

                closed = service.close_jobs_for_completed_account_tasks(limit=50)
                self.assertGreaterEqual(closed, 1)
                task_after, run_after = self.persisted_task_run(
                    self.parent_id, int(parent["last_run_id"]),
                )
                self.assertEqual("success", task_after["status"])
                self.assertEqual("success", run_after["status"])
                self.assertEqual("success", db.get_job(self.job["id"])["status"])
                batch = next(item for item in operation.list_batches() if item["id"] == batch_id)
                self.assertEqual(1, batch["success_count"])


    def test_late_child_success_does_not_reopen_cancelled_or_stopped_job(self):
        for terminal_status in ("cancelled", "stopped"):
            with self.subTest(terminal_status=terminal_status):
                queued = self.enqueue_child()
                expected_error = f"原注册任务已{terminal_status}"
                db.update_job(
                    self.job["id"],
                    status=terminal_status,
                    email=self.email,
                    account_id=self.account_id,
                    error=expected_error,
                )
                operation.finish_run(queued["run_id"], status="success", result_summary={"ok": True})

                closed = db.get_job(self.job["id"])
                self.assertEqual(terminal_status, closed["status"])
                self.assertEqual(expected_error, closed["error_message"])
