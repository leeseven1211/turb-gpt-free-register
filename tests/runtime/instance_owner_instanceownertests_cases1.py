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


class InstanceOwnerTestsCases1:
    def test_web_never_creates_either_execution_lock(self):
        owner, conn, calls = self.make(mode='web')
        self.assertEqual(owner.start().state, 'disabled')
        self.assertFalse(owner.is_owner()); self.assertEqual(calls, [])
        self.assertEqual(FakeFileLease.all, []); self.assertTrue(owner.close())

    def test_lock_identity_is_stable_distinct_and_path_safe(self):
        key = owner_module.lock_identity('test_fixture', 'fixture')
        self.assertEqual(key, owner_module.lock_identity('test_fixture', 'fixture'))
        self.assertNotEqual(key, owner_module.lock_identity('test_other', 'fixture'))
        self.assertNotEqual(key, owner_module.lock_identity('test_fixture', 'second'))
        self.assertRegex(key.filename, r'^execution-owner-[a-f0-9]{64}\.lock$')
        self.assertTrue(all(-(2**31) <= value < 2**31 for value in key.advisory_key))
        for bad in ['../escape', '', '/root', '.', 'a/b']:
            with self.subTest(bad=bad), self.assertRaises(ValueError): owner_module.lock_identity('test_fixture', bad)
        with self.assertRaises(ValueError): owner_module.lock_identity('x; DROP SCHEMA', 'fixture')

    def test_relative_instance_path_rejected_before_connections(self):
        with self.assertRaises(ValueError):
            owner_module.ExecutionOwner(mode='worker',instance_id='fixture',schema='test_fixture',stable_dir=Path('release/logs'),connect_dedicated=lambda: self.fail('must not connect'),on_lost=lambda: None)

    def test_duplicate_start_does_not_stack_session_lock(self):
        owner, conn, calls = self.make(); first = owner.start(); second = owner.start()
        self.assertEqual(first.identity, second.identity); self.assertTrue(owner.is_owner())
        owner.require_owner(); self.assertEqual(len(calls), 1)
        self.assertEqual(sum('pg_try_advisory_lock' in sql for sql,_ in conn.calls), 1)
        self.assertTrue(conn.autocommit)

    def test_combined_and_worker_share_lock_before_any_second_connection(self):
        first, _, _ = self.make(); first.start()
        second, _, calls = self.make(mode='combined')
        with self.assertRaisesRegex(owner_module.OwnerError, 'owner_file_busy'): second.start()
        self.assertEqual(calls, []); self.assertTrue(first.is_owner())

    def test_database_busy_releases_only_the_unadmitted_local_handle(self):
        owner, conn, _ = self.make(connection=FakeConnection(acquire=False))
        with self.assertRaisesRegex(owner_module.OwnerError, 'owner_database_busy'): owner.start()
        self.assertTrue(conn.closed); self.assertFalse(FakeFileLease.all[0].held)
        self.assertFalse(owner.is_owner())

    def test_database_connect_failure_redacts_and_releases_startup_file(self):
        def fail(): raise OSError('postgres://secret@private')
        owner, _, _ = self.make(connector=fail)
        with self.assertRaisesRegex(owner_module.OwnerError, '^owner_connect_failed$'): owner.start()
        self.assertFalse(FakeFileLease.all[0].held)
        self.assertNotIn('secret', repr(owner.status()))

    def test_transactional_or_closed_connection_is_never_admitted(self):
        for conn in [FakeConnection(autocommit=False), FakeConnection()]:
            owner_offline.close_autocommit_if_needed(conn)
            owner, _, _ = self.make(connection=conn)
            with self.assertRaisesRegex(owner_module.OwnerError, 'owner_connection_invalid'): owner.start()
            self.assertFalse(owner.is_owner()); self.assertFalse(FakeFileLease.all[-1].held)

    def test_probe_failure_closes_admission_once_but_holds_local_fence(self):
        lost = threading.Event(); seen = []
        def on_lost(): seen.append(owner.status().state); lost.set()
        conn = FakeConnection(); conn.probe = OSError('private-dsn')
        owner, _, _ = self.make(connection=conn,on_lost=on_lost,monitor_interval=.01,probe_timeout=.2)
        owner.start(); self.assertTrue(lost.wait(1)); self.assertEqual(seen, ['lost'])
        self.assertFalse(owner.is_owner()); self.assertTrue(FakeFileLease.all[0].held)
        self.assertEqual(owner.status().error_code, 'owner_connection_lost')
        with self.assertRaises(owner_module.OwnerError): owner.require_owner()
        with self.assertRaises(owner_module.OwnerError): owner.start()
        second, _, calls = self.make()
        with self.assertRaisesRegex(owner_module.OwnerError, 'owner_file_busy'): second.start()
        self.assertEqual(calls, [])

    def test_missing_session_lock_is_loss_even_when_connection_answers(self):
        lost = threading.Event(); conn = FakeConnection(); conn.probe = False
        owner, _, _ = self.make(connection=conn,on_lost=lost.set,monitor_interval=.01,probe_timeout=.2)
        owner.start(); self.assertTrue(lost.wait(1)); self.assertFalse(owner.is_owner())
        self.assertEqual(owner.status().error_code, 'owner_lock_lost')
        self.assertTrue(FakeFileLease.all[0].held)

    def test_owner_loss_diagnostic_is_once_and_outside_its_state_lock(self):
        callbacks = []
        owner, _, _ = self.make(on_lost=lambda: callbacks.append('closed'))
        owner.start()
        observed = []
        class Capture(logging.Handler):
            def emit(self, record):
                observed.append((record, owner._mutex._is_owned(), list(callbacks), owner.status().state))
        diagnostic = logging.getLogger(owner_module.__name__)
        handler = Capture()
        diagnostic.addHandler(handler)
        self.addCleanup(diagnostic.removeHandler, handler)
        with self.assertLogs(diagnostic, level='WARNING') as captured:
            # assertLogs replaces handlers, so keep the lock/ordering observer too.
            diagnostic.addHandler(handler)
            owner._lose('owner_connection_lost')
            owner._lose('owner_probe_timeout')
        self.assertEqual(len(captured.records), 1)
        self.assertEqual(len(observed), 1)
        record, mutex_owned, callbacks_at_log, state_at_log = observed[0]
        self.assertFalse(mutex_owned)
        self.assertEqual(callbacks_at_log, ['closed'])
        self.assertEqual(state_at_log, 'lost')
        self.assertIn('code=owner_connection_lost', record.getMessage())
        self.assertIsNone(record.exc_info)
        for private in ('host-fixture', 'start-fixture', 'nonce-fixture', 'test_fixture'):
            self.assertNotIn(private, record.getMessage())
        self.assertEqual(owner.status().error_code, 'owner_connection_lost')

    def test_owner_loss_diagnostic_redacts_unrecognized_reason_text(self):
        owner, _, _ = self.make(); owner.start()
        private_reason = 'postgres://private-user:private-password@private-host/private-db'
        with self.assertLogs(owner_module.__name__, level='WARNING') as captured:
            owner._lose(private_reason)
        self.assertEqual(len(captured.records), 1)
        self.assertIn('code=owner_lost', captured.records[0].getMessage())
        self.assertNotIn(private_reason, captured.records[0].getMessage())
        self.assertIsNone(captured.records[0].exc_info)
        self.assertEqual(owner.status().error_code, private_reason)

    def test_rechecking_held_owner_logs_expiry_outside_its_state_lock(self):
        owner, _, _ = self.make(); owner.start()
        observed = []
        class Capture(logging.Handler):
            def emit(self, record):
                observed.append(owner._mutex._is_owned())
        diagnostic = logging.getLogger(owner_module.__name__)
        handler = Capture()
        with self.assertLogs(diagnostic, level='WARNING') as captured:
            diagnostic.addHandler(handler)
            with owner._mutex:
                owner._last_verified_mono -= 600
            with self.assertRaisesRegex(owner_module.OwnerError, 'owner_probe_timeout'):
                owner.start()
        self.assertEqual(len(captured.records), 1)
        self.assertEqual(observed, [False])

    def test_diagnostic_failure_cannot_change_owner_loss_or_callback(self):
        callbacks = []
        owner, _, _ = self.make(on_lost=lambda: callbacks.append('closed'))
        owner.start()
        with patch.object(logging.getLogger(owner_module.__name__), 'warning',
                          side_effect=OSError('private-log-destination')):
            owner._lose('owner_lock_lost')
        self.assertEqual(owner.status().state, 'lost')
        self.assertEqual(owner.status().error_code, 'owner_lock_lost')
        self.assertEqual(callbacks, ['closed'])

    def test_probe_blackhole_has_independent_watchdog_and_close_cannot_release_early(self):
        lost = threading.Event(); conn = FakeConnection(); conn.probe_release = threading.Event()
        owner, _, _ = self.make(connection=conn,on_lost=lost.set,monitor_interval=.01,probe_timeout=.05)
        owner.start(); self.assertTrue(conn.probe_entered.wait(1)); self.assertTrue(lost.wait(1))
        self.assertEqual(owner.status().error_code, 'owner_probe_timeout'); self.assertFalse(owner.is_owner())
        self.assertFalse(owner.close(timeout=.01)); self.assertTrue(FakeFileLease.all[0].held)
        self.assertFalse(conn.closed); conn.probe_release.set()
        self.assertTrue(owner.close(timeout=1)); self.assertFalse(FakeFileLease.all[0].held)

    def test_lost_callback_exception_never_reopens_or_reacquires_owner(self):
        lost = threading.Event()
        def fail(): lost.set(); raise RuntimeError('callback failed')
        conn = FakeConnection(); conn.probe = False
        owner, _, calls = self.make(connection=conn,on_lost=fail,monitor_interval=.01,probe_timeout=.1)
        owner.start(); self.assertTrue(lost.wait(1)); self.assertFalse(owner.is_owner())
        self.assertEqual(len(calls),1); self.assertTrue(FakeFileLease.all[0].held)

    def test_close_is_idempotent_and_does_not_release_a_later_owner(self):
        old, conn, _ = self.make(); old.start(); self.assertTrue(old.close()); self.assertTrue(old.close())
        new, _, _ = self.make(); new.start(); self.assertTrue(old.close())
        self.assertEqual(conn.close_count,1); self.assertTrue(new.is_owner())
        self.assertTrue(FakeFileLease.all[-1].held)
        with self.assertRaises(owner_module.OwnerError): old.start()

    def test_connection_close_failure_retains_file_fence(self):
        owner, conn, _ = self.make(); owner.start(); conn.close_failure = True
        self.assertFalse(owner.close()); self.assertTrue(FakeFileLease.all[0].held)
        self.assertFalse(owner.is_owner()); conn.close_failure = False; self.assertTrue(owner.close())

    def test_forked_identity_cannot_admit_or_close_parent_owner(self):
        owner, conn, _ = self.make(); owner.start()
        with patch.object(owner_module.os, 'getpid', return_value=os.getpid()+1000):
            self.assertFalse(owner.is_owner())
            with self.assertRaisesRegex(owner_module.OwnerError, 'owner_process_changed'): owner.require_owner()
            with self.assertRaisesRegex(owner_module.OwnerError, 'owner_process_changed'): owner.close()
        self.assertFalse(conn.closed); self.assertTrue(FakeFileLease.all[0].held)

    def test_foreign_pid_rejected_before_acquiring_inherited_owner_mutex(self):
        owner, _, _ = self.make()
        owner.start()

        class InheritedLockedMutex:
            def __enter__(self):
                raise AssertionError('inherited mutex may block forever in a child')

        foreign_pid = os.getpid() + 1000
        with patch.object(owner_module.os, 'getpid', return_value=foreign_pid), \
                patch.object(owner, '_mutex', InheritedLockedMutex()):
            with self.assertRaisesRegex(owner_module.OwnerError, 'owner_process_changed'):
                owner.require_owner()

    def test_startup_interrupt_cleans_unadmitted_resources_and_preserves_signal(self):
        def interrupt(): raise KeyboardInterrupt()
        owner, _, _ = self.make(connector=interrupt)
        with self.assertRaises(KeyboardInterrupt): owner.start()
        self.assertFalse(FakeFileLease.all[0].held)
        self.assertFalse(owner.is_owner())

    def test_late_probe_cannot_mask_timeout_if_watchdog_scheduling_is_delayed(self):
        lost=threading.Event();conn=FakeConnection();conn.probe_release=threading.Event()
        owner, _, _=self.make(connection=conn,on_lost=lost.set,monitor_interval=.01,probe_timeout=.05)
        # Model a paused watchdog; only the returned probe can notice its deadline.
        with patch.object(owner,'_watchdog',side_effect=lambda: owner._stop.wait(1)):
            owner.start();self.assertTrue(conn.probe_entered.wait(1))
            with owner._mutex:owner._last_verified_mono-=1
            conn.probe_release.set();self.assertTrue(lost.wait(.5))
        self.assertEqual(owner.status().error_code,'owner_probe_timeout')

    def test_probe_deadline_is_not_refreshed_by_a_late_success(self):
        lost = threading.Event(); conn = FakeConnection(); conn.probe_release = threading.Event()
        owner, _, calls = self.make(connection=conn,on_lost=lost.set,monitor_interval=.01,probe_timeout=.05)
        owner.start(); self.assertTrue(conn.probe_entered.wait(1)); self.assertTrue(lost.wait(1))
        previous=owner.status().last_verified_at; conn.probe_release.set()
        self.assertFalse(owner.is_owner()); self.assertEqual(len(calls),1)
        self.assertTrue(owner.close(timeout=1)); self.assertEqual(owner.status().last_verified_at,previous)
