"""Contract tests: fake external locks/PG only; no application imports or DB."""
from __future__ import annotations
import importlib.util
import logging
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tests.storage_support import instance_owner_offline as owner_offline
from tests.storage_support.instance_owner_offline import (
    owner_module, FakeConnection, FakeFileLease, TwoProbes,
)


class InstanceOwnerTestsCases2:
    def test_pause_discards_late_reply_and_only_fresh_lock_proof_resumes(self):
        paused = threading.Event()
        resumed = threading.Event()
        lost = threading.Event()
        conn = TwoProbes()
        owner, _, calls = self.make(connection=conn, monitor_interval=.02, probe_timeout=1.,
            on_lost=lost.set, on_pause=paused.set, can_resume=lambda: True, on_resume=resumed.set)
        owner.start()
        try:
            self.assertTrue(conn.entered[0].wait(1))
            verified = owner.status().last_verified_at
            with owner._mutex:
                owner._last_verified_mono -= 1.
            with self.assertRaisesRegex(owner_module.OwnerError, '^owner_probe_paused$'):
                owner.require_owner()
            self.assertTrue(paused.is_set())
            self.assertTrue(owner.status().file_lock_held)
            conn.release[0].set()
            self.assertTrue(conn.entered[1].wait(1))
            self.assertFalse(resumed.is_set())
            self.assertEqual(owner.status().last_verified_at, verified)
            self.assertFalse(owner.is_owner())
            conn.release[1].set()
            self.assertTrue(resumed.wait(1))
            self.assertTrue(owner.is_owner())
            self.assertFalse(lost.is_set())
            self.assertEqual(len(calls), 1)
            self.assertEqual(sum('pg_try_advisory_lock' in sql for sql, _ in conn.calls), 1)
        finally:
            for gate in conn.release:
                gate.set()

    def test_persistent_idle_veto_expires_at_original_deadline(self):
        lost = threading.Event()
        pause = threading.Event()
        resume = threading.Event()
        rechecked = threading.Event()
        checks = 0

        def can_resume():
            nonlocal checks
            checks += 1
            if checks == 2:
                rechecked.set()
            return False

        owner, conn, _ = self.make(monitor_interval=.02, probe_timeout=10.,
            on_lost=lost.set, on_pause=pause.set, can_resume=can_resume, on_resume=resume.set)
        with self.assertLogs(owner_module.__name__, level='WARNING') as captured:
            with owner._mutex:
                owner.start()
                owner._last_verified_mono -= 10.
                paused_proof = owner._last_verified_mono
            self.assertTrue(rechecked.wait(1))
            self.assertEqual(owner.status().state, 'paused')
            self.assertFalse(lost.is_set())
            with owner._mutex:
                self.assertEqual(owner._last_verified_mono, paused_proof)
                owner._last_verified_mono -= 10.
            self.assertTrue(lost.wait(1))
            self.assertEqual(owner.status().state, 'lost')
            self.assertTrue(owner.close(timeout=1))
        self.assertTrue(pause.is_set())
        self.assertEqual(owner.status().error_code, 'owner_probe_timeout')
        self.assertFalse(resume.is_set())
        self.assertFalse(conn.probe_entered.is_set())
        self.assertIn('retry=deadline last_idle_veto=before_probe', captured.records[-1].getMessage())

    def test_idle_veto_before_probe_can_settle_within_original_deadline(self):
        lost = threading.Event()
        resumed = threading.Event()
        vetoed = threading.Event()
        work_settled = threading.Event()

        def can_resume():
            if work_settled.is_set():
                return True
            vetoed.set()
            return False

        owner, conn, _ = self.make(monitor_interval=.02, probe_timeout=10.,
            on_lost=lost.set, on_pause=lambda: None, can_resume=can_resume, on_resume=resumed.set)
        with owner._mutex:
            owner.start()
            owner._last_verified_mono -= 10.
        self.assertTrue(vetoed.wait(1))
        self.assertEqual(owner.status().state, 'paused')
        self.assertFalse(conn.probe_entered.is_set())
        work_settled.set()
        self.assertTrue(resumed.wait(1))
        self.assertTrue(conn.probe_entered.is_set())
        self.assertTrue(owner.is_owner())
        self.assertFalse(lost.is_set())

    def test_missed_retry_deadline_loses_owner_while_probe_still_blocked(self):
        lost = threading.Event()
        paused = threading.Event()
        resumed = threading.Event()
        conn = FakeConnection()
        conn.probe_release = threading.Event()
        owner, _, _ = self.make(connection=conn, monitor_interval=.01, probe_timeout=.10,
            on_lost=lost.set, on_pause=paused.set, can_resume=lambda: True, on_resume=resumed.set)
        with self.assertLogs(owner_module.__name__, level='WARNING') as captured:
            owner.start()
            self.assertTrue(conn.probe_entered.wait(1))
            self.assertTrue(paused.wait(1))
            self.assertTrue(lost.wait(1))
            self.assertEqual(owner.status().error_code, 'owner_probe_timeout')
            conn.probe_release.set()
            self.assertTrue(owner.close(timeout=1))
        self.assertFalse(resumed.is_set())
        self.assertIn('retry=deadline', captured.records[-1].getMessage())
        self.assertRegex(captured.records[-1].getMessage(), r'\bverified_age_ms=\d+\b')
        self.assertRegex(captured.records[-1].getMessage(), r'\bprobe_schedule_lag_ms=\d+\b')
        self.assertRegex(captured.records[-1].getMessage(), r'\bprobe_db_ms=\d+\b')
        self.assertIn('probe_db_inflight=true', captured.records[-1].getMessage())

    def test_fresh_retry_cannot_resume_after_database_session_change(self):
        lost = threading.Event()
        paused = threading.Event()
        resumed = threading.Event()
        owner, conn, _ = self.make(monitor_interval=.03, probe_timeout=1.,
            on_lost=lost.set, on_pause=paused.set, can_resume=lambda: True, on_resume=resumed.set)
        owner.start()
        conn.backend_pid = 456
        with owner._mutex:
            owner._last_verified_mono -= 1.
        self.assertTrue(lost.wait(1))
        self.assertTrue(paused.is_set())
        self.assertEqual(owner.status().state, 'lost')
        self.assertFalse(resumed.is_set())

    def test_idle_veto_after_probe_discards_proof_and_requires_new_probe(self):
        lost = threading.Event()
        resumed = threading.Event()
        vetoed = threading.Event()
        conn = FakeConnection()
        conn.probe_release = threading.Event()
        work_settled = threading.Event()
        work_settled.set()
        resumed_after_probe = []

        def can_resume():
            if work_settled.is_set():
                return True
            vetoed.set()
            return False

        def on_resume():
            resumed_after_probe.append(sum('pg_locks' in sql for sql, _ in conn.calls))
            resumed.set()

        owner, _, _ = self.make(connection=conn, monitor_interval=.03, probe_timeout=10.,
            on_lost=lost.set, on_pause=lambda: None, can_resume=can_resume, on_resume=on_resume)
        with owner._mutex:
            owner.start()
            last_verified = owner.status().last_verified_at
            owner._last_verified_mono -= 10.
            paused_proof = owner._last_verified_mono
        self.assertTrue(conn.probe_entered.wait(1))
        self.assertEqual(owner.status().state, 'paused')
        work_settled.clear()
        conn.probe_release.set()
        self.assertTrue(vetoed.wait(1))
        self.assertFalse(resumed.is_set())
        paused_status = owner.status()
        self.assertEqual(paused_status.state, 'paused')
        self.assertEqual(paused_status.last_verified_at, last_verified)
        with owner._mutex:
            self.assertEqual(owner._last_verified_mono, paused_proof)
        work_settled.set()
        self.assertTrue(resumed.wait(1))
        self.assertEqual(resumed_after_probe, [2])
        self.assertTrue(owner.is_owner())
        self.assertFalse(lost.is_set())

    def test_fresh_retry_still_requires_advisory_lock(self):
        lost = threading.Event()
        resumed = threading.Event()
        conn = FakeConnection()
        conn.probe = False
        owner, _, _ = self.make(connection=conn, monitor_interval=.03, probe_timeout=1.,
            on_lost=lost.set, on_pause=lambda: None, can_resume=lambda: True, on_resume=resumed.set)
        owner.start()
        with owner._mutex:
            owner._last_verified_mono -= 1.
        self.assertTrue(lost.wait(1))
        self.assertEqual(owner.status().error_code, 'owner_lock_lost')
        self.assertFalse(resumed.is_set())

    def test_slow_resume_callback_cannot_publish_owner_past_grace_deadline(self):
        offset = 0.

        def monotonic():
            return time.monotonic() + offset

        def on_resume():
            # Model a descheduled process while finishing the admission change.
            nonlocal offset
            offset = 2.

        lost = threading.Event()
        owner, _, _ = self.make(monitor_interval=.03, probe_timeout=1.,
            on_lost=lost.set, on_pause=lambda: None, can_resume=lambda: True, on_resume=on_resume)
        with patch.object(owner_module, 'time', SimpleNamespace(monotonic=monotonic, time=time.time)):
            owner.start()
            verified_at = owner.status().last_verified_at
            with owner._mutex:
                owner._last_verified_mono -= 1.
            self.assertTrue(lost.wait(1))
            self.assertFalse(owner.is_owner())
            self.assertEqual(owner.status().error_code, 'owner_probe_timeout')
            self.assertEqual(owner.status().last_verified_at, verified_at)

    def test_metadata_failure_before_admission_releases_both_resources(self):
        owner, conn, _ = self.make()
        with patch.object(FakeFileLease,'write_metadata',side_effect=OSError('private-path')):
            with self.assertRaisesRegex(owner_module.OwnerError,'owner_start_failed'): owner.start()
        self.assertTrue(conn.closed); self.assertFalse(FakeFileLease.all[0].held)

    def test_monitor_checks_the_held_two_integer_lock_without_relocking(self):
        lost=threading.Event();conn=FakeConnection();conn.probe=False
        owner, _, _=self.make(connection=conn,on_lost=lost.set,monitor_interval=.01,probe_timeout=.2)
        owner.start();self.assertTrue(lost.wait(1))
        probe_sql,params=next((sql,params) for sql,params in conn.calls if 'pg_locks' in sql)
        self.assertIn('pg_backend_pid()',probe_sql);self.assertIn('objsubid = 2',probe_sql)
        self.assertTrue(all(0<=value<2**32 for value in params))
        self.assertEqual(sum('pg_try_advisory_lock' in sql for sql,_ in conn.calls),1)
