"""周期调度回归，测试依赖与生命周期用例按职责拆分。"""
from __future__ import annotations

import importlib
import threading
import types
import unittest
from contextlib import ExitStack, contextmanager
from unittest.mock import Mock, call, patch

from core.runtime import periodic, scheduler_state as scheduler, process
from core.storage import scheduler_state as scheduler_store
from core.storage.operations import projection
from tests.runtime import periodic_lifecycle_fakes as support
from tests.runtime.periodic_lifecycle_fakes import (
    RuntimeContextTestCase, FakeDatabase, FakeThread, ScriptedStop,
)

load = importlib.import_module


class SchedulerStorageTests(RuntimeContextTestCase):
    def test_storage_read_failure_is_unknown_not_a_fresh_task(self):
        with patch.object(scheduler_store.postgres_store, "load_collection", side_effect=OSError("unavailable")), \
             patch.object(scheduler_store.postgres_store, "ensure_schema", side_effect=OSError("unavailable")):
            with self.assertRaises(OSError):
                scheduler.last_run_at("task")

    def test_mark_only_changes_requested_task_and_locks_same_transaction(self):
        database = FakeDatabase()
        with patch.object(scheduler_store.postgres_store, "ensure_schema"), \
             patch.object(scheduler_store.postgres_store, "connect", database.connect), \
             patch.object(scheduler_store.postgres_store, "load_collection", return_value=(True, database.entries.copy())), \
             patch.object(scheduler_store.postgres_store, "save_collection") as legacy_save:
            scheduler.mark_ran("target")
            scheduler.mark_ran("target")
        self.assertEqual(database.entries["other"]["run_count"], 9)
        self.assertEqual(database.entries.get("target", {}).get("run_count"), 2)
        legacy_save.assert_not_called()
        for transaction in database.transactions:
            calls = [call for call in database.calls if call[0] is transaction]
            self.assertIn("pg_advisory_xact_lock", calls[0][1])
            self.assertTrue(any("jsonb_set" in call[1] for call in calls))
        self.assertEqual(database.calls[0][2], database.calls[4][2])

    def test_reset_and_mark_share_task_lock_and_preserve_other_tasks(self):
        database = FakeDatabase()
        with patch.object(scheduler_store.postgres_store, "ensure_schema"), \
             patch.object(scheduler_store.postgres_store, "connect", database.connect), \
             patch.object(scheduler_store.postgres_store, "load_collection", return_value=(True, database.entries.copy())), \
             patch.object(scheduler_store.postgres_store, "save_collection"):
            scheduler.mark_ran("target")
            scheduler.reset("target")
        self.assertNotIn("target", database.entries)
        self.assertEqual(database.entries["other"]["run_count"], 9)
        locks = [call for call in database.calls if "pg_advisory_xact_lock" in call[1]]
        self.assertEqual(len(locks), 2)
        self.assertEqual(locks[0][2], locks[1][2])

    def test_describe_unknown_state_does_not_invent_next_run(self):
        with patch.object(scheduler, "last_run_at", side_effect=OSError("unavailable")):
            try:
                result = scheduler.describe("task", 3600)
            except OSError:
                self.fail("describe must expose unavailable state without inventing a due time")
        self.assertIsNone(result["last_run_at"])
        self.assertIsNone(result["next_run_at"])
        self.assertIsNone(result["seconds_until_due"])
        self.assertFalse(result["state_available"])

    def test_malformed_timestamp_does_not_become_due(self):
        database = FakeDatabase()
        database.entries["target"] = {"last_run_at": "broken", "run_count": 4}
        with patch.object(scheduler_store.postgres_store, "ensure_schema"), \
             patch.object(scheduler_store.postgres_store, "connect", database.connect), \
             patch.object(scheduler_store.postgres_store, "load_collection", return_value=(True, database.entries)):
            with self.assertRaises(ValueError):
                scheduler.seconds_until_due("target", 3600)

    def test_lock_namespace_separates_tasks_and_schemas(self):
        self.assertTrue(callable(getattr(scheduler_store, "_lock_key", None)))
        with patch.object(scheduler_store.postgres_store, "schema_name", return_value="test_a"):
            first = scheduler_store._lock_key("target")
            self.assertEqual(first, scheduler_store._lock_key("target"))
            self.assertNotEqual(first, scheduler_store._lock_key("other"))
        with patch.object(scheduler_store.postgres_store, "schema_name", return_value="test_b"):
            self.assertNotEqual(first, scheduler_store._lock_key("target"))

    def test_mark_preserves_existing_task_metadata(self):
        database = FakeDatabase()
        database.entries["target"] = {"run_count": 3, "last_run_at": "2026-01-01T00:00:00",
                                      "custom_metadata": "keep"}
        with patch.object(scheduler_store.postgres_store, "ensure_schema"), \
             patch.object(scheduler_store.postgres_store, "connect", database.connect), \
             patch.object(scheduler_store.postgres_store, "load_collection", return_value=(True, database.entries)), \
             patch.object(scheduler_store.postgres_store, "save_collection"):
            scheduler.mark_ran("target")
        self.assertEqual(database.entries["target"]["run_count"], 4)
        self.assertEqual(database.entries["target"]["custom_metadata"], "keep")

    def test_mark_storage_failure_is_not_swallowed(self):
        with patch.object(scheduler_store.postgres_store, "ensure_schema", side_effect=OSError("unavailable")), \
             patch.object(scheduler_store.postgres_store, "load_collection", side_effect=OSError("unavailable")), \
             patch.object(scheduler_store.postgres_store, "save_collection", side_effect=OSError("unavailable")):
            with self.assertRaises(OSError):
                scheduler.mark_ran("target")


class SchedulerLoopTests(RuntimeContextTestCase):
    def tearDown(self):
        support.CONTEXT, support.ADMITTED = None, False

    def run_loop(self, work, stop, enabled=lambda: True, *, lifecycle=None):
        scheduler.run_periodic(task="task", label="Test", work=work, enabled=enabled,
                               interval_seconds=lambda: 3600, initial_delay_seconds=0,
                               stop=stop, lifecycle=lifecycle)

    def test_managed_closed_gate_never_reads_schedule_or_runs_work(self):
        support.CONTEXT, support.ADMITTED = types.SimpleNamespace(executes=True), False
        stop = ScriptedStop(lambda event, n: event.set() if n >= 2 else None)
        calls = []
        with patch.object(scheduler, "seconds_until_due", side_effect=lambda *a: 3600 if stop.is_set() else 0) as read, \
             patch.object(scheduler, "mark_ran"):
            self.run_loop(lambda: (calls.append("ran"), stop.set()), stop)
        self.assertEqual(calls, [])
        read.assert_not_called()

    def test_gate_closing_during_schedule_read_prevents_cycle(self):
        support.CONTEXT, support.ADMITTED = types.SimpleNamespace(executes=True), True
        stop = ScriptedStop(lambda event, n: event.set() if n >= 2 else None)
        calls = []
        def due(*args):
            support.ADMITTED = False
            return 3600 if stop.is_set() else 0
        with patch.object(scheduler, "seconds_until_due", side_effect=due), \
             patch.object(scheduler, "mark_ran"):
            self.run_loop(lambda: (calls.append("ran"), stop.set()), stop)
        self.assertEqual(calls, [])

    def test_storage_read_failure_backs_off_without_work(self):
        stop = ScriptedStop(lambda event, n: event.set() if n >= 2 else None)
        calls = []
        with patch.object(scheduler, "seconds_until_due", side_effect=OSError("unavailable")), \
             patch.object(scheduler, "mark_ran") as mark:
            self.run_loop(lambda: calls.append("ran"), stop)
        self.assertEqual(calls, [])
        mark.assert_not_called()
        self.assertEqual(stop.waits, [0.0, 60.0])

    def test_work_failure_still_records_attempt_even_when_stop_requested(self):
        stop = ScriptedStop()
        def work():
            stop.set()
            raise RuntimeError("expected")
        with patch.object(scheduler, "seconds_until_due", side_effect=lambda *a: 3600 if stop.is_set() else 0), \
             patch.object(scheduler, "mark_ran") as mark:
            self.run_loop(work, stop)
        mark.assert_called_once_with("task")

    def test_cancelled_cycle_does_not_record_completion(self):
        stop = ScriptedStop()
        def work():
            stop.set()
            raise scheduler.PeriodicCycleCancelled()
        with patch.object(scheduler, "seconds_until_due", return_value=0), \
             patch.object(scheduler, "mark_ran") as mark:
            self.run_loop(work, stop)
        mark.assert_not_called()

    def test_retry_pending_keeps_cycle_due_and_uses_a_stop_aware_wait(self):
        lifecycle = Mock()
        stop = ScriptedStop(lambda event, n: event.set() if n >= 2 else None)
        work = Mock(side_effect=lambda: self._raise_cycle_retry())
        with patch.object(scheduler, "seconds_until_due", return_value=0), \
             patch.object(scheduler, "mark_ran") as mark, \
             patch.object(scheduler.logger, "warning") as warning:
            self.run_loop(work, stop, lifecycle=lifecycle)
        mark.assert_not_called()
        work.assert_called_once_with()
        self.assertEqual([0.0, scheduler._POLL_CAP_SECONDS], stop.waits)
        self.assertEqual([
            call.work_started(),
            call.record_error("scheduler_cycle_retry_pending"),
            call.work_finished(),
        ], lifecycle.mock_calls)
        warning.assert_called_once_with(
            "[%s] scheduled cycle will retry: code=%s", "Test", "scheduler_cycle_retry_pending",
        )

    def test_retry_pending_runs_due_work_after_backoff_and_marks_only_success(self):
        stop = ScriptedStop(lambda event, n: event.set() if n >= 3 else None)
        attempts = []

        def work():
            attempts.append(len(stop.waits))
            if len(attempts) == 1:
                self._raise_cycle_retry()
            stop.set()

        with patch.object(scheduler, "seconds_until_due", return_value=0), \
             patch.object(scheduler, "mark_ran") as mark:
            self.run_loop(work, stop)
        self.assertEqual([1, 2], attempts)
        self.assertEqual([0.0, scheduler._POLL_CAP_SECONDS], stop.waits)
        mark.assert_called_once_with("task")

    @staticmethod
    def _raise_cycle_retry():
        raise scheduler.PeriodicCycleRetry("private exception detail")

    def test_write_failure_does_not_repeat_cycle_after_sixty_seconds(self):
        stop = ScriptedStop(lambda event, n: event.set() if n >= 4 else None)
        calls = []
        with patch.object(scheduler, "seconds_until_due", return_value=0), \
             patch.object(scheduler, "mark_ran", side_effect=OSError("unavailable")), \
             patch("time.monotonic", side_effect=[100.0] * 30):
            self.run_loop(lambda: calls.append("ran"), stop)
        self.assertEqual(calls, ["ran"])

    def test_unmanaged_legacy_call_still_runs(self):
        stop = ScriptedStop()
        calls = []
        def work():
            calls.append("ran")
            stop.set()
        with patch.object(scheduler, "seconds_until_due", side_effect=lambda *a: 3600 if stop.is_set() else 0), \
             patch.object(scheduler, "mark_ran"):
            self.run_loop(work, stop)
        self.assertEqual(calls, ["ran"])

    def test_disabled_service_never_reads_schedule(self):
        stop = ScriptedStop(lambda event, n: event.set() if n >= 2 else None)
        calls = []
        with patch.object(scheduler, "seconds_until_due") as read:
            self.run_loop(lambda: calls.append("ran"), stop, enabled=lambda: False)
        self.assertEqual(calls, [])
        read.assert_not_called()

    def test_pending_completion_write_recovers_without_repeating_work(self):
        stop = ScriptedStop(lambda event, n: event.set() if n >= 3 else None)
        calls = []
        with patch.object(scheduler, "seconds_until_due", return_value=0), \
             patch.object(scheduler, "mark_ran", side_effect=[OSError("unavailable"), None]) as mark, \
             patch("time.monotonic", return_value=100):
            self.run_loop(lambda: calls.append("ran"), stop)
        self.assertEqual(calls, ["ran"])
        self.assertEqual(mark.call_count, 2)



if __name__ == "__main__":
    unittest.main(verbosity=2)
