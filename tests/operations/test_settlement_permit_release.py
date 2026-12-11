"""原始执行许可的释放、恢复和物理退出回执。"""
from __future__ import annotations
import threading
import time
import inspect
from unittest.mock import patch
from core.operations import concurrency, permit_lifecycle, settlement
from core.storage.operations import permits
from tests.operations.support_settlement_permits import _Database, SettlementPermitFixture


class SettlementPermitTests(SettlementPermitFixture):
    def test_pending_responsibility_blocks_finally_and_does_not_mark_local_exit(self):
        context = self.execution()
        released = []
        with patch.object(permit_lifecycle, "release_permit", side_effect=lambda *args, **kwargs: released.append(args) or True):
            self.assertFalse(concurrency.release_execution(context))
        self.assertFalse(context.released)
        self.assertFalse(context._stop.is_set())
        self.assertEqual([], released)
        self.assertEqual(set(), permits._LOCAL_EXITS)
        self.assertEqual({}, permit_lifecycle._RELEASE_PENDING)

    def test_registry_registration_gap_retains_participating_permit(self):
        context = self.execution()
        # A committed ticket exists even if post-commit local registration failed.
        with patch.object(permit_lifecycle, "release_permit", return_value=True):
            self.assertFalse(concurrency.release_execution(context))
        self.assertFalse(context.released)

    def test_legacy_nonparticipant_still_releases_immediately(self):
        context = self.execution(participating=False)
        released = []
        with patch.object(permit_lifecycle, "release_permit", side_effect=lambda *args, **kwargs: released.append(args) or True):
            self.assertTrue(concurrency.release_execution(context))
        self.assertTrue(context.released)
        self.assertTrue(context._stop.is_set())
        self.assertEqual([("permit-original", "execution-original", "worker_exit")], released)
        self.assertEqual(set(), permits._LOCAL_EXITS)

    def test_confirmed_participant_failure_never_enters_legacy_retry_daemon(self):
        context = self.execution()
        with patch.object(settlement, "responsibility", return_value=object(), create=True), \
                patch.object(settlement, "release_eligible", return_value=True, create=True), \
                patch.object(permit_lifecycle, "release_permit", side_effect=OSError("synthetic unavailable")), \
                patch.object(permit_lifecycle.threading, "Thread") as thread:
            self.assertFalse(concurrency.release_execution(context))
        self.assertFalse(context.released)
        self.assertEqual({}, permit_lifecycle._RELEASE_PENDING)
        self.assertEqual(set(), permits._LOCAL_EXITS)
        thread.assert_not_called()

    def test_callback_thread_death_cannot_recover_participating_capacity(self):
        result, database = self.recover(self.row())
        self.assertEqual({"released": 0, "alive": 1, "unverified": 0}, result)
        self.assertFalse(any(row.get("released_at") for row in database.rows))

    def test_local_exit_marker_cannot_bypass_participating_responsibility(self):
        permits.mark_execution_exited("permit-original", "execution-original")
        result, database = self.recover(self.row())
        self.assertEqual(0, result["released"])
        self.assertFalse(any(row.get("released_at") for row in database.rows))

    def test_dead_process_without_cleanup_proof_retains_capacity(self):
        row = self.row()
        result, database = self.recover(row, owner_liveness={"return_value": "exited"})
        self.assertEqual(0, result["released"])
        self.assertEqual(1, result["unverified"])
        self.assertFalse(row.get("released_at"))

    def test_direct_release_cannot_bypass_durable_cleanup(self):
        row = self.row()
        database = _Database([row])
        with patch.object(permits.postgres, "connect", return_value=database), \
                patch.object(permits, "_cleanup_blocks_permit", return_value=True, create=True):
            self.assertFalse(permits.release("permit-original", "execution-original"))
        self.assertFalse(row.get("released_at"))

    def test_direct_release_ack_loss_can_confirm_exact_already_released_permit(self):
        row = self.row(released_at=True)
        database = _Database([row])
        with patch.object(permits.postgres, "connect", return_value=database):
            self.assertTrue(permits.release("permit-original", "execution-original"))
            self.assertFalse(permits.release("permit-original", "different-execution"))
        self.assertEqual([], database.writes)

    def test_two_finalizers_release_exact_participant_once(self):
        context = self.execution()
        entered, resume = threading.Event(), threading.Event()
        releases = []
        def release(*args, **kwargs):
            releases.append(args)
            entered.set()
            self.assertTrue(resume.wait(1))
            return True
        results = []
        with patch.object(settlement, "responsibility", return_value=object()), \
                patch.object(settlement, "release_eligible", return_value=True), \
                patch.object(permit_lifecycle, "release_permit", side_effect=release):
            first = threading.Thread(target=lambda: results.append(concurrency.release_execution(context)))
            second = threading.Thread(target=lambda: results.append(concurrency.release_execution(context)))
            first.start()
            self.assertTrue(entered.wait(1))
            second.start()
            resume.set()
            first.join(1)
            second.join(1)
        self.assertFalse(first.is_alive())
        self.assertFalse(second.is_alive())
        self.assertEqual([False, True], sorted(results))
        self.assertEqual(1, len(releases))

    def test_legacy_retry_pending_is_reported_and_blocks_clean_stop(self):
        context = self.execution(participating=False)
        permit_lifecycle._RELEASE_PENDING[("permit-original", "execution-original")] = (context, "worker_exit")
        status = getattr(concurrency, "release_runtime_status", lambda: {"pending": 0, "inflight": 0, "alive": False})()
        self.assertEqual(1, status["pending"])
        stop = getattr(concurrency, "stop_release_runtime", lambda deadline: True)
        self.assertFalse(stop(time.monotonic() - 1))

    def test_participating_release_propagates_absolute_deadline_to_checkout(self):
        row = self.row()
        database = _Database([row])
        deadline = time.monotonic() + 1
        checkouts = []
        def connect(*args, **kwargs):
            checkouts.append(kwargs.get("deadline"))
            return database
        # The probe still exercises the pre-deadline implementation so RED is
        # the lost checkout bound, rather than a missing-keyword TypeError.
        options = {"deadline": deadline} if "deadline" in inspect.signature(permits.release).parameters else {}
        with patch.object(permits.postgres, "connect", side_effect=connect), \
                patch.object(permits, "_ticket_liveness", return_value="exited"), \
                patch.object(permits, "_cleanup_blocks_permit", return_value=False):
            self.assertTrue(permits.release("permit-original", "execution-original", **options))
        self.assertEqual([deadline], checkouts)

    def test_release_deadline_bounds_waiting_for_another_finalizer(self):
        context = self.execution()
        locked = threading.Event()
        def holder():
            with context._release_lock:
                locked.set()
                threading.Event().wait(.25)
        thread = threading.Thread(target=holder)
        thread.start()
        self.assertTrue(locked.wait(1))
        started = time.monotonic()
        try:
            result = concurrency.release_execution(context, deadline=started + .02)
            elapsed = time.monotonic() - started
        finally:
            thread.join(1)
        self.assertFalse(result)
        self.assertLess(elapsed, .15)

    def test_cross_database_recovery_never_relabels_original_ticket_domain(self):
        from core.storage.operations import settlements
        with patch.object(settlements, "cleanup_blocks_permit", return_value=False):
            blocked = permits._cleanup_blocks_permit(
                self.row(), conn=object(), database_url="postgresql://offline/different", schema="permit_original",
            )
        self.assertTrue(blocked)

    def test_legacy_carrier_is_tracked_until_physical_thread_exit(self):
        returned, leave = threading.Event(), threading.Event()
        class ImmediateWait:
            def wait(self, _):
                return False
        def carrier():
            permit_lifecycle._retry_releases()
            returned.set()
            leave.wait(1)
        thread = threading.Thread(target=carrier)
        with patch.object(permit_lifecycle, "_RELEASE_RETRY_THREAD", thread), \
                patch.object(permit_lifecycle.threading, "Event", ImmediateWait):
            thread.start()
            try:
                self.assertTrue(returned.wait(1))
                self.assertTrue(concurrency.release_runtime_status()["alive"])
                self.assertFalse(concurrency.stop_release_runtime(time.monotonic()))
            finally:
                leave.set()
                thread.join(1)
