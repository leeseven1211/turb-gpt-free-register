"""派生地址认证租约、重入、候选代次与过期执行隔离。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from contextvars import copy_context
from datetime import datetime, timedelta, timezone
import inspect
import os
import subprocess
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.auth import email_guard as guard
from core.storage.email import address_allocations as store
from tests.support_pg import PostgresTestCase


from tests.storage_support import ancillary_record_facts


class DerivedEmailAuthGuardTestsCases1:
    def test_same_thread_reenters_and_candidate_is_only_offered(self):
        sessions = []

        @guard.serialize_email_auth
        def nested(email):
            sessions.append(guard.current_session())
            current = guard.begin_generation(100)
            self.assertEqual(current["id"], guard.begin_generation("100")["id"])
            offered = guard.observe_candidate("mailbox:uidvalidity:uid", {"recipient": email, "header": "Received"}, {"uid": "2"})
            self.assertEqual(offered["state"], "active")
            self.assertEqual(offered["submission_state"], "offered")
            return {"ok": True}

        @guard.serialize_email_auth
        def outer(email):
            sessions.append(guard.current_session())
            self.assertEqual(len(store.list_otp_requests(email)), 1)
            return nested(email)

        self.assertEqual(outer(self.email), {"ok": True})
        self.assertIs(sessions[0], sessions[1])
        self.assertFalse(sessions[0].heartbeat_thread.is_alive())
        self.assertIsNone(guard.current_session())
        latest, prepared = store.list_otp_requests(self.email)
        self.assertEqual(prepared["state"], "superseded")
        self.assertEqual(latest["state"], "confirmed")
        self.assertEqual(latest["submission_state"], "offered")
        self.assertNotIn("code", latest)
        self.assertIsNone(store.find_active_otp_request(self.email))

    def test_failure_keeps_unknown_fact_and_same_attempt_can_rerun(self):
        sessions = []

        @guard.serialize_email_auth
        def failing(email):
            sessions.append(guard.current_session())
            guard.begin_generation(100)
            guard.observe_candidate("message-1", {"recipient": email})
            raise RuntimeError("远端回执中断")

        @guard.serialize_email_auth
        def resumed(email):
            sessions.append(guard.current_session())
            guard.begin_generation(101)
            return {"ok": True}

        with patch("core.registration.service.registration_fact_context", return_value={"attempt_id": 77, "job_id": 91}):
            with self.assertRaisesRegex(RuntimeError, "远端回执中断"):
                failing(self.email)
            unknown = store.list_otp_requests(self.email)[0]
            self.assertEqual((unknown["state"], unknown["submission_state"]), ("cancelled", "result_unknown"))
            self.assertIsNone(store.find_active_otp_request(self.email))
            resumed(self.email)
        self.assertEqual(sessions[0].owner_id, "77")
        self.assertEqual(sessions[1].owner_id, "77")
        self.assertNotEqual(sessions[0].execution_token, sessions[1].execution_token)
        self.assertTrue(all(not session.heartbeat_thread.is_alive() for session in sessions))
        self.assertEqual(store.get_otp_request(unknown["id"])["submission_state"], "result_unknown")

    def test_pg_concurrency_rejects_same_owner_other_execution_and_allows_sibling(self):
        entered, release = threading.Event(), threading.Event()
        remote_calls = []

        @guard.serialize_email_auth
        def holding(email):
            remote_calls.append(email)
            entered.set()
            self.assertTrue(release.wait(10), "等待释放测试执行超时")
            return {"ok": True}

        @guard.serialize_email_auth
        def other(email):
            remote_calls.append(email)
            return {"ok": True}

        with patch("core.registration.service.registration_fact_context", return_value={"attempt_id": 99}), ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(holding, self.email)
            try:
                self.assertTrue(entered.wait(5))
                with self.assertRaises(store.OtpLeaseBusy):
                    other(self.email)
                self.assertEqual(pool.submit(other, self.sibling_email).result(timeout=5), {"ok": True})
            finally:
                release.set()
            self.assertEqual(first.result(timeout=5), {"ok": True})
        self.assertEqual(remote_calls.count(self.email), 1)
        self.assertEqual(remote_calls.count(self.sibling_email), 1)

    def test_copied_context_in_other_thread_cannot_reenter_original_execution(self):
        with guard.email_auth_session(self.email):
            context = copy_context()
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(context.run, lambda: guard.serialize_email_auth(lambda email: {"ok": True})(self.email))
                with self.assertRaises(store.OtpLeaseBusy):
                    future.result(timeout=5)

    def test_another_process_observes_existing_auth_lease(self):
        script = """
import sys
from core.auth.email_guard import email_auth_session
from core.storage.email.address_allocations import OtpLeaseBusy
try:
    with email_auth_session(sys.argv[1]):
        raise AssertionError('不得进入远端动作')
except OtpLeaseBusy:
    print('busy')
"""
        with guard.email_auth_session(self.email):
            result = subprocess.run([sys.executable, "-c", script, self.email], env=dict(os.environ), capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "busy")

    def test_expired_execution_fence_cannot_offer_late_candidate_or_modify_new_owner(self):
        replacement = None
        try:
            with self.assertRaises(store.StaleOtpFence):
                with guard.email_auth_session(self.email) as session:
                    previous = guard.begin_generation(100)
                    past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
                    ancillary_record_facts.update_email_otp_requests(previous["id"], {"lease_expires_at": past})
                    replacement = store.acquire_otp_request(address=self.email, owner_kind=session.owner_kind, owner_id=session.owner_id, execution_token="new-execution", lease_seconds=180)
                    guard.observe_candidate("late-message", {"recipient": self.email})
            self.assertIsNone(store.get_otp_request(replacement["id"]).get("candidate_message_key"))
            self.assertEqual(store.get_otp_request(replacement["id"])["state"], "active")
        finally:
            if replacement:
                store.finish_otp_request(replacement["id"], execution_token=replacement["execution_token"], fence=replacement["fence"], state="cancelled")

    def test_generation_changes_do_not_reuse_old_candidate_or_challenge(self):
        with guard.email_auth_session(self.email):
            first = guard.begin_generation(100)
            guard.observe_candidate("first-message", {"recipient": self.email})
            second = guard.begin_generation(101)
            self.assertNotEqual(first["challenge_id"], second["challenge_id"])
            self.assertGreater(second["send_generation"], first["send_generation"])
            self.assertIsNone(second.get("candidate_message_key"))
            self.assertEqual(second["submission_state"], "not_started")
            self.assertEqual(store.get_otp_request(first["id"])["submission_state"], "offered")

    def test_heartbeat_renews_and_stops_on_exit(self):
        renewed = threading.Event()
        original = store.renew_otp_lease
        sessions = []

        def heartbeat(*args, **kwargs):
            result = original(*args, **kwargs)
            renewed.set()
            return result

        with patch.object(guard, "HEARTBEAT_SECONDS", 0.02), patch.object(store, "renew_otp_lease", side_effect=heartbeat):
            with guard.email_auth_session(self.email) as session:
                sessions.append(session)
                self.assertTrue(renewed.wait(3))
                guard.checkpoint()
        self.assertFalse(sessions[0].heartbeat_thread.is_alive())
        self.assertIsNone(store.find_active_otp_request(self.email))

    def test_heartbeat_loss_prevents_accepting_remote_result_and_cleans_context(self):
        sessions = []
        with patch.object(guard, "HEARTBEAT_SECONDS", 0.01), patch.object(store, "renew_otp_lease", side_effect=store.StaleOtpFence("资格失效")):
            with self.assertRaises(store.StaleOtpFence):
                with guard.email_auth_session(self.email) as session:
                    sessions.append(session)
                    session.heartbeat_thread.join(timeout=3)
                    self.assertFalse(session.heartbeat_thread.is_alive())
                    guard.checkpoint()
        self.assertIsNone(guard.current_session())
        self.assertEqual(store.list_otp_requests(self.email)[0]["submission_state"], "result_unknown")
        self.assertIsNone(store.find_active_otp_request(self.email))

    def test_normal_nested_address_does_not_record_candidate_in_other_mailbox(self):
        @guard.serialize_email_auth
        def ordinary(email):
            self.assertIsNone(guard.current_session())
            self.assertIsNone(guard.observe_candidate("ordinary-message"))
            return {"ok": True}

        with guard.email_auth_session(self.email) as session:
            ordinary("ordinary@example.test")
            self.assertIs(guard.current_session(), session)
            self.assertIsNone(store.get_otp_request(session.row["id"]).get("candidate_message_key"))

    def test_ordinary_target_masks_observer_but_preserves_old_derived_auth_reentry(self):
        with guard.email_auth_session(self.email) as original:
            with guard.email_auth_session("ordinary-target@example.test"):
                self.assertIsNone(guard.current_session())
                with guard.email_auth_session(self.email) as reentered:
                    self.assertIs(reentered, original)
                    self.assertIs(guard.current_session(), original)
                    guard.begin_generation(100)
                    guard.observe_candidate("old-address-reauth", {"recipient": self.email})
                self.assertIsNone(guard.current_session())
            self.assertIs(guard.current_session(), original)
            self.assertEqual(len(store.list_otp_requests(self.email)), 2)
