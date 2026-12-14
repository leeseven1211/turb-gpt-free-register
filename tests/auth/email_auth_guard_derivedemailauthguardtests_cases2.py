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


class DerivedEmailAuthGuardTestsCases2:
    def test_explicit_observer_handoff_records_worker_candidate_without_cross_thread_reentry(self):
        def fetch(email):
            self.assertIsNotNone(guard.current_session())
            guard.begin_generation(100)
            guard.observe_candidate("worker-message", {"recipient": email})
            return "fixture-result"

        with guard.email_auth_session(self.email) as session, ThreadPoolExecutor(max_workers=1) as pool:
            observed = guard.bind_auth_observer(fetch)
            self.assertEqual(pool.submit(observed, self.email).result(timeout=5), "fixture-result")
            self.assertEqual(session.row["candidate_message_key"], "worker-message")
            self.assertEqual(session.row["submission_state"], "offered")
        self.assertIsNone(guard.current_session())
        self.assertIsNone(guard._OBSERVER_REQUEST.get())

    def test_late_worker_from_superseded_generation_cannot_offer_into_new_challenge(self):
        entered, release = threading.Event(), threading.Event()

        def fetch(email):
            guard.begin_generation(100)
            entered.set()
            self.assertTrue(release.wait(5))
            guard.observe_candidate("old-worker-message", {"recipient": email})

        with guard.email_auth_session(self.email), ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(guard.bind_auth_observer(fetch), self.email)
            try:
                self.assertTrue(entered.wait(5))
                current = guard.begin_generation(101)
            finally:
                release.set()
            with self.assertRaises(store.StaleOtpFence):
                future.result(timeout=5)
            guard.checkpoint()
            self.assertIsNone(store.get_otp_request(current["id"]).get("candidate_message_key"))

    def test_candidate_without_provider_message_identity_remains_explicitly_unknown(self):
        with guard.email_auth_session(self.email) as session:
            guard.begin_generation(100)
            observed = guard.observe_candidate("", {"recipient": self.email}, {"message_mapping": "unknown"})
            self.assertEqual(observed["submission_state"], "offered")
            self.assertEqual(observed["candidate_evidence"]["message_mapping"], "unknown")
            self.assertTrue(observed["candidate_message_key"].startswith("unknown:"))
            session.set_result({"ok": True})
        latest = store.list_otp_requests(self.email)[0]
        self.assertEqual(latest["state"], "cancelled")
        self.assertEqual(latest["submission_state"], "result_unknown")

    def test_outer_registration_success_cannot_confirm_failed_nested_codex_generation(self):
        @guard.serialize_email_auth
        def codex(email):
            guard.begin_generation(101)
            guard.observe_candidate("codex-message", {"recipient": email})
            return {"ok": False, "status": "failed"}

        @guard.serialize_email_auth
        def registration(email):
            guard.begin_generation(100)
            guard.observe_candidate("registration-message", {"recipient": email})
            codex(email)
            return {"success": True, "registration_success": True, "postprocess_success": False}

        registration(self.email)
        current = store.list_otp_requests(self.email)[0]
        self.assertEqual(current["candidate_message_key"], "codex-message")
        self.assertEqual(current["state"], "cancelled")
        self.assertEqual(current["submission_state"], "result_unknown")

    def test_observer_callback_cannot_start_after_auth_session_has_closed(self):
        called = Mock()
        with guard.email_auth_session(self.email):
            observed = guard.bind_auth_observer(called)
        with self.assertRaises(store.StaleOtpFence):
            observed()
        called.assert_not_called()
