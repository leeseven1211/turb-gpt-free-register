"""用隔离 PostgreSQL 验证跨连接通知、队列兜底和维护线程的生命周期。"""
from __future__ import annotations

from contextlib import closing
import multiprocessing
import threading
import time
from unittest.mock import patch

from core.runtime import process
from core.runtime.context import RuntimeContext
from core.storage import postgres
from core.storage.teams import notifications, repository
from core.teams import maintenance, outbox
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as fixtures


def receive(listener, timeout=.2):
    with closing(listener.notifies(timeout=timeout, stop_after=1)) as stream:
        return next(stream, None)


def wait_until(predicate, timeout=4):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        threading.Event().wait(.02)
    return False


def consume_in_process(barrier, results, schema):
    if not schema.startswith('test_') or postgres.schema_name() != schema:
        raise RuntimeError('并发用例只能连接同一个隔离 schema')
    repository.init()
    barrier.wait(timeout=15)
    results.put(outbox.process_pending_outbox())


class NotificationTests(PostgresTestCase):
    def setUp(self):
        repository.init()
        self.listener = notifications.listen()
        self.addCleanup(self.listener.close)

    def test_committed_outbox_only_no_payload_and_rollback(self):
        with self.assertRaisesRegex(RuntimeError, '回滚'):
            with repository.transaction() as conn:
                repository.enqueue_outbox('team_sync', 'team', 1, {}, dedupe_key='rollback', conn=conn)
                self.assertIsNone(receive(self.listener, .05))
                raise RuntimeError('回滚')
        self.assertIsNone(receive(self.listener, .05))
        with repository.transaction() as conn:
            for i in range(2):
                repository.enqueue_outbox('team_sync', 'team', i + 1, {}, dedupe_key=str(i), conn=conn)
            self.assertIsNone(receive(self.listener, .05))
        notice = receive(self.listener, 1)
        self.assertEqual(notice.channel, notifications.channel())
        self.assertEqual(notice.payload, '')
        self.assertIsNone(receive(self.listener, .05))
        self.assertEqual(len(repository.claim_outbox()), 2)

    def test_notification_failure_keeps_transaction_and_durable_row(self):
        with patch.object(notifications, 'channel', return_value='x' * 80):
            repository.enqueue_outbox('team_sync', 'team', 2, {}, dedupe_key='fault')
        self.assertIsNone(receive(self.listener, .05))
        self.assertEqual(len(repository.claim_outbox()), 1)

    def test_pending_and_expired_lease_use_database_time(self):
        kinds = outbox._OUTBOX_KINDS
        self.assertEqual(notifications.next_delay(kinds, ceiling=30), 30)
        repository.enqueue_outbox('team_sync', 'team', 3, {}, dedupe_key='due')
        self.assertLess(notifications.next_delay(kinds, ceiling=30), .5)
        event, = repository.claim_outbox(lease_seconds=8)
        self.assertTrue(0 < notifications.next_delay(kinds, ceiling=30) <= 8)
        with repository.transaction() as conn:
            conn.execute(f"UPDATE {repository.table('team_outbox')} SET lease_until = now() - interval '1 second'")
        self.assertLess(notifications.next_delay(kinds, ceiling=30), .5)
        newer, = repository.claim_outbox()
        self.assertFalse(repository.complete_outbox(event['id'], event['lease_token']))
        self.assertTrue(repository.release_outbox(newer['id'], newer['lease_token'], delay_seconds=5))
        self.assertTrue(0 < notifications.next_delay(kinds, ceiling=30) <= 5)
        self.assertFalse(repository.claim_outbox())

    def test_different_schema_uses_distinct_listener(self):
        with patch.object(postgres, 'schema_name', return_value='test_somewhere_else'):
            with postgres.connect() as conn:
                notifications.signal_change(conn)
        self.assertIsNone(receive(self.listener, .1))


class MaintenanceTests(PostgresTestCase):
    def setUp(self):
        fixtures.TeamExecutionTests.setUp(self)
        worker = maintenance.PeriodicThread('team-maintenance-test')
        self.enterContext(patch.object(maintenance, '_thread', worker))

    tearDown = fixtures.TeamExecutionTests.tearDown
    bind = fixtures.TeamExecutionTests.bind
    run_task = fixtures.TeamExecutionTests.run_task

    def run_listener(self):
        self.enterContext(patch.object(maintenance.execution_access, 'execution_allowed', return_value=True))
        before = maintenance.status()['checks']
        self.assertTrue(maintenance.start())
        self.addCleanup(self.stop_listener)
        self.assertFalse(maintenance.start())
        self.assertTrue(wait_until(lambda: maintenance.status()['checks'] > before))

    def stop_listener(self):
        self.assertTrue(maintenance.stop(timeout=4))
        self.assertFalse(maintenance.status()['alive'])
        self.assertFalse(maintenance.status()['listening'])

    def count(self, table):
        with postgres.connect() as conn:
            return conn.execute(f'SELECT count(*) FROM {repository.table(table)}').fetchone()[0]

    def test_idle_recovery_and_maintenance_never_create_business_work(self):
        tables = ('operation_tasks', 'operation_runs', 'operation_events', 'operation_execution_permits',
                  'operation_settlement_receipts', 'operation_settlement_cleanup')
        baseline = [self.count(t) for t in tables]
        with patch.object(maintenance.execution_access, 'execution_allowed', return_value=True):
            self.assertEqual(outbox.recover_pending(), 0)
            self.assertEqual(outbox.recover_pending(), 0)
            for _ in range(10):
                self.assertEqual(maintenance.run_once(), 30.0)
        self.assertEqual([self.count(t) for t in tables], baseline)

    def test_committed_event_wakes_and_replay_reuses_durable_task(self):
        self.run_listener()
        self.assertTrue(maintenance.status()['listening'])
        before = maintenance.status()['processed']
        team = self.bind()
        self.assertTrue(wait_until(lambda: maintenance.status()['processed'] > before))
        self.stop_listener()
        self.assertEqual(self.execution.process_pending_outbox(), 0)
        self.assertEqual(self.count('operation_tasks'), 1)
        self.assertIsNotNone(team['id'])

    def test_legacy_job_is_terminal_and_wakes_projection_check(self):
        submitted = self.execution.enqueue_operation(None, 'team_outbox_drain', {'request_key': 'old-job'})
        with notifications.listen() as listener:
            self.assertEqual(self.run_task('team_outbox_drain', submitted['run_id'])['status'], 'success')
            self.assertIsNotNone(receive(listener, 1))
        self.assertEqual(self.execution.recover_pending(), 0)
        self.assertEqual(self.count('operation_runs'), 1)

    def test_no_work_while_draining_and_no_worker_in_web(self):
        with patch.object(maintenance.execution_access, 'execution_allowed', return_value=False), \
             patch.object(maintenance.execution_recovery, 'reconcile_execution_projections') as reconcile:
            maintenance.run_once()
            reconcile.assert_not_called()
            self.assertTrue(maintenance.idle_for_owner_retry())
        with patch.object(process, 'get_runtime_context', return_value=RuntimeContext('web')):
            self.assertFalse(maintenance.start())

    def test_missed_notification_caught_by_periodic_check(self):
        self.enterContext(patch.object(maintenance, '_FALLBACK_SECONDS', .3))
        self.run_listener()
        before = maintenance.status()['processed']
        with patch('core.storage.teams.outbox_queue.signal_change'):
            self.bind()
        self.assertTrue(wait_until(lambda: maintenance.status()['processed'] > before))
        self.stop_listener()
        self.assertEqual(self.count('operation_tasks'), 1)

    def test_reconnect_and_recheck_after_failed_listen(self):
        self.enterContext(patch.object(maintenance, '_RECONNECT_SECONDS', .5))
        real = notifications.listen
        first = threading.Event()

        def connect():
            if not first.is_set():
                first.set()
                raise OSError('模拟首次断线')
            return real()

        self.enterContext(patch.object(notifications, 'listen', side_effect=connect))
        self.run_listener()
        before = maintenance.status()['checks']
        self.assertTrue(wait_until(lambda: maintenance.status()['listening'] and maintenance.status()['checks'] > before))

    def test_disconnect_after_listen_replays_commits_during_gap(self):
        self.enterContext(patch.object(maintenance, '_RECONNECT_SECONDS', .4))
        real = notifications.listen
        listening = []
        disconnected = threading.Event()

        class BrokenListener:
            def notifies(self, **kwargs):
                disconnected.set()
                raise OSError('模拟已建立的连接中断')

            def close(self):
                listening[0].close()

        def connect():
            listening.append(real())
            return BrokenListener() if len(listening) == 1 else listening[-1]

        self.enterContext(patch.object(notifications, 'listen', side_effect=connect))
        self.run_listener()
        self.assertTrue(disconnected.wait(3))
        before = maintenance.status()['processed']
        with patch('core.storage.teams.outbox_queue.signal_change'):
            self.bind()
        self.assertTrue(wait_until(lambda: len(listening) >= 2 and maintenance.status()['processed'] > before))
        self.stop_listener()
        self.assertTrue(all(c.closed for c in listening))
        self.assertEqual(self.count('operation_tasks'), 1)

    def test_heartbeat_fields_are_bounded(self):
        from core.storage import runtime_workers
        status = {**maintenance.status(), 'private_value': 'not-for-export'}
        saved = runtime_workers.normalize_status({'components': {'team_maintenance': status}})
        component = saved['components']['team_maintenance']
        self.assertNotIn('private_value', component)
        for key in ('listening', 'checks', 'idle_checks', 'processed', 'reconciled', 'failures'):
            self.assertEqual(component[key], status[key])

    def test_admission_closed_before_processing_leaves_claim_for_lease_recovery(self):
        self.bind()
        self.assertEqual(outbox.process_pending_outbox(admitted=lambda: False), 0)
        self.assertEqual(self.count('operation_tasks'), 0)
        with repository.transaction() as conn:
            conn.execute(f"UPDATE {repository.table('team_outbox')} SET lease_until = now() - interval '1 second'")
        self.assertEqual(outbox.process_pending_outbox(), 1)
        self.assertEqual(self.count('operation_tasks'), 1)

    def test_duplicate_notifications_two_consumers_only_submit_once(self):
        self.bind()
        for _ in range(3):
            outbox.wake_outbox()
        ctx = multiprocessing.get_context('spawn')
        start = ctx.Barrier(2)
        results = ctx.Queue()
        workers = [ctx.Process(target=consume_in_process, args=(start, results, self.schema)) for _ in range(2)]
        try:
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(timeout=25)
            self.assertEqual([worker.exitcode for worker in workers], [0, 0])
            self.assertEqual(sorted(results.get(timeout=2) for _ in workers), [0, 1])
        finally:
            for worker in workers:
                if worker.is_alive():
                    worker.terminate()
                    worker.join(timeout=5)
            results.close()
        self.assertEqual(self.count('operation_tasks'), 1)
        self.assertEqual(self.count('operation_runs'), 1)
        self.assertEqual(outbox.process_pending_outbox(), 0)

    def test_legacy_terminal_skips_existing_history_and_retry_writes_once(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from core.operations import run_log
        from core.storage.operations import settlement_run_log as logs, store
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, '_LOG_ROOT', root))
        self.enterContext(patch.object(run_log, '_TASK_LOG_ROOT', root / 'tasks'))
        old = self.execution.enqueue_operation(None, 'team_outbox_drain', {'request_key': 'last-round'})
        path = Path(store.get_run(old['run_id'])['log_file'])
        self.assertTrue(path.is_relative_to(root))
        with path.open('ab') as handle:
            handle.write(b'{"message":"history"}\n' * 1000)
        before = path.stat().st_size
        with patch.object(logs, '_contains_event', wraps=logs._contains_event) as scans:
            self.assertEqual(self.run_task('team_outbox_drain', old['run_id'])['status'], 'success')
        self.assertTrue(any(call.args[1] >= before for call in scans.call_args_list))
        with repository.transaction() as conn:
            row = conn.execute(f"""SELECT * FROM {repository.table('operation_settlement_cleanup')}
                WHERE run_id=%s AND action_kind='run_log'""", (old['run_id'],)).fetchone()
        self.assertEqual(row['state'], 'done')
        logs.append_log_once(row, row['payload'], row['disposition'])
        with path.open('rb') as handle:
            handle.seek(before)
            events = [json.loads(line) for line in handle]
        self.assertEqual(sum(e.get('event_uuid') == row['resource_identity'] for e in events), 1)
