"""原生事务回滚、提交回执丢失及重复结算用例。"""
from __future__ import annotations

from contextlib import contextmanager
from unittest.mock import patch
from core.operations.settlement_contracts import OperationSettlementConflict
from core.storage.operations import common, settlements
from core.storage.operations import settlement_receipts
from core.storage import postgres
from psycopg.rows import dict_row


class NativeTransactionCases:
    @contextmanager
    def _connection_fault(self, *, boundary):
        """Inject one driver boundary around the real native transaction.

            BEGIN/SQL/precommit failures roll back through the actual pooled
            connection context. ACK loss is raised only after real commit.
            """
        from psycopg import OperationalError
        from psycopg.errors import SerializationFailure
        original=common._connect
        fired=[]
        class CursorProxy:
            def __init__(self,cur):
                self._cur=cur
            def __getattr__(self,name):
                return getattr(self._cur,name)
            def __enter__(self):
                self._cur.__enter__()
                return self
            def __exit__(self,*args):
                return self._cur.__exit__(*args)
            def execute(self,query,params=None,**kwargs):
                normalized=' '.join(str(query).split())
                should_fail=(
                    boundary=='first_write' and normalized.startswith('UPDATE')
                        and '"operation_runs"' in normalized
                    or boundary=='projection' and normalized.startswith('UPDATE')
                        and '"operation_tasks"' in normalized
                    or boundary=='final_delete' and normalized.startswith('DELETE')
                        and '"account_operation_leases"' in normalized
                )
                if should_fail and not fired:
                    fired.append(boundary)
                    raise SerializationFailure('injected_known_rollback')
                self._cur.execute(query,params,**kwargs)
                return self
        class ConnectionProxy:
            def __init__(self,conn):
                self._conn=conn
            def __getattr__(self,name):
                return getattr(self._conn,name)
            def cursor(self,*args,**kwargs):
                return CursorProxy(self._conn.cursor(*args,**kwargs))
        @contextmanager
        def connect():
            with original() as conn:
                if boundary=='begin' and not fired:
                    with conn.cursor() as cur:
                        cur.execute('BEGIN')
                    fired.append(boundary)
                    raise SerializationFailure('injected_known_begin_rollback')
                yield ConnectionProxy(conn)
                if boundary=='precommit' and not fired:
                    fired.append(boundary)
                    raise SerializationFailure('injected_known_precommit_rollback')
            if boundary=='commit_ack_lost' and not fired:
                fired.append(boundary)
                raise OperationalError('injected_commit_ack_lost')
        with patch.object(common,'_connect',side_effect=connect):
            yield fired

    def test_s02_known_transaction_failures_keep_exact_success_request_and_rollback(self):
        from psycopg.errors import SerializationFailure
        for boundary in ('begin','first_write','projection','precommit'):
            with self.subTest(boundary=boundary):
                task,run,origin=self._leased_claim()
                intent=self._intent(origin,status='success',message='sealed success',
                                    result_summary={'observed_result':'confirmed'})
                digest=intent.request_digest
                before=self._execution_snapshot(task['id'],run['id'])
                with self._connection_fault(boundary=boundary) as fired:
                    with self.assertRaises(SerializationFailure):
                        settlements.submit_intent(intent,domain=self.domain)
                self.assertEqual([boundary],fired)
                self.assertEqual(before,self._execution_snapshot(task['id'],run['id']))
                self.assertEqual(0,self._transition_counts(run['id'])['receipts'])
                self.assertIsNone(settlements.read_receipt(intent,domain=self.domain))
                receipt=settlements.submit_intent(intent,domain=self.domain)
                self.assertEqual(digest,receipt['request_digest'])
                self.assertEqual('success',receipt['status'])
                self.assertEqual('sealed success',dict(intent.payload)['message'])
                self.assertEqual(1,self._transition_counts(run['id'])['transitions'])

    def test_s04_final_exact_delete_failure_rolls_back_terminal_and_defer_atomically(self):
        from psycopg.errors import SerializationFailure
        for kind in ('terminal','defer'):
            with self.subTest(kind=kind):
                task,run,origin=self._leased_claim()
                intent=(self._intent(origin,status='success') if kind=='terminal' else
                        self._intent(origin,kind='defer',reason='saved order continuation',
                            delay_seconds=0,stage='remote_sync',data={'original_order_id':'order-one'}))
                before=self._execution_snapshot(task['id'],run['id'])
                with self._connection_fault(boundary='final_delete') as fired:
                    with self.assertRaises(SerializationFailure):
                        settlements.submit_intent(intent,domain=self.domain)
                self.assertEqual(['final_delete'],fired)
                self.assertEqual(before,self._execution_snapshot(task['id'],run['id']))
                self.assertEqual(0,self._transition_counts(run['id'])['receipts'])
                receipt=settlements.submit_intent(intent,domain=self.domain)
                self.assertEqual('success' if kind=='terminal' else 'queued',receipt['status'])
                self.assertEqual('deleted_exact_token',receipt['lease_disposition'])
                self.assertEqual([],self._execution_snapshot(task['id'],run['id'])['leases'])
                self.assertEqual(1,self._transition_counts(run['id'])['transitions'])

    def test_s05_terminal_and_defer_commit_ack_loss_only_reads_original_receipt(self):
        from psycopg import OperationalError
        for kind in ('terminal','defer'):
            with self.subTest(kind=kind):
                task,run,origin=self._leased_claim(task_type='plan_check',
                    data={'continuation_pending':True,
                          'original_order_id':'existing-order'} if kind=='defer' else None)
                intent=(self._intent(origin,status='success') if kind=='terminal' else
                        self._intent(origin,kind='defer',reason='continue existing order',
                            delay_seconds=0,stage='remote_sync',data={'original_order_id':'existing-order'}))
                with self._connection_fault(boundary='commit_ack_lost') as fired:
                    with self.assertRaises(OperationalError):
                        settlements.submit_intent(intent,domain=self.domain)
                self.assertEqual(['commit_ack_lost'],fired)
                before=self._execution_snapshot(task['id'],run['id'])
                counts=self._transition_counts(run['id'])
                self.assertEqual([],before['leases'])
                with patch.object(settlement_receipts,'_permit_fence',side_effect=AssertionError('ACK readback reentered fence')), \
                     patch.object(settlement_receipts,'_lock_original_managed_target',side_effect=AssertionError('ACK readback locked target')), \
                     patch('core.operations.run_log.append',side_effect=AssertionError('ACK readback appended log')), \
                     patch('core.operations.task_gateway.notify_dependency_ready',side_effect=AssertionError('ACK readback notified')):
                    confirmed=settlements.read_receipt(intent,domain=self.domain)
                    duplicate=settlements.submit_intent(intent,domain=self.domain)
                self.assertEqual(confirmed['receipt_id'],duplicate['receipt_id'])
                self.assertEqual(confirmed['transition_event_uuid'],duplicate['transition_event_uuid'])
                self.assertEqual(counts,self._transition_counts(run['id']))
                self.assertEqual(before,self._execution_snapshot(task['id'],run['id']))

    def test_s06_two_native_consumers_and_twenty_duplicates_commit_one_transition(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        task,run,origin=self._leased_claim()
        intent=self._intent(origin,status='success',result_summary={'observed':'one'})
        original_read=settlements._read_cur
        barrier=threading.Barrier(2)
        thread_seen=set()
        lock=threading.Lock()
        def synchronized_read(cur,*args,**kwargs):
            with lock:
                first=threading.get_ident() not in thread_seen
                thread_seen.add(threading.get_ident())
            if first:
                # Both genuine native transactions start before either
                # permit/business lock can serialize first persistence.
                barrier.wait(timeout=5)
            return original_read(cur,*args,**kwargs)
        with patch.object(settlement_receipts,'_read_cur',side_effect=synchronized_read):
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures=[pool.submit(settlements.submit_intent,intent,domain=self.domain) for _ in range(2)]
                receipts=[future.result(timeout=10) for future in futures]
        self.assertEqual(receipts[0]['receipt_id'],receipts[1]['receipt_id'])
        self.assertEqual(receipts[0]['transition_event_uuid'],receipts[1]['transition_event_uuid'])
        before=self._execution_snapshot(task['id'],run['id'])
        counts=self._transition_counts(run['id'])
        for _ in range(20):
            receipt=settlements.submit_intent(intent,domain=self.domain)
            self.assertEqual(receipts[0]['receipt_id'],receipt['receipt_id'])
        self.assertEqual(1,counts['receipts'])
        self.assertEqual(1,counts['transitions'])
        self.assertEqual(counts,self._transition_counts(run['id']))
        self.assertEqual(before,self._execution_snapshot(task['id'],run['id']))

    def test_commit_before_ack_pure_readback_without_current_execution_or_lease(self):
        task,run,origin=self._claim()
        intent=self._intent(origin)
        first=settlements.submit_intent(intent,domain=self.domain)
        with patch('core.bulk_operations.execution.fact_update',side_effect=AssertionError('readback emitted')), \
             patch('core.operations.run_log.append',side_effect=AssertionError('readback logged')):
            second=settlements.submit_intent(intent,domain=self.domain)
            third=settlements.read_receipt(intent,domain=self.domain)
        self.assertEqual(first['receipt_id'],second['receipt_id'])
        self.assertEqual(first['transition_event_uuid'],third['transition_event_uuid'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f"SELECT count(*) n FROM {common._table('operation_events')} WHERE run_id=%s AND event_type='run.success'",(run['id'],))
            self.assertEqual(1,cur.fetchone()['n'])

    def test_same_execution_terminal_defer_conflict_and_multiple_defer_generations(self):
        task,run,origin=self._claim()
        first_intent=self._intent(origin,kind='defer',reason='temporary',delay_seconds=0,stage='queued')
        first=settlements.submit_intent(first_intent,domain=self.domain)
        with self.assertRaises(OperationSettlementConflict):
            settlements.submit_intent(self._intent(origin),domain=self.domain)
        _,_,next_origin=self._claim(task)
        next_intent=self._intent(next_origin,kind='defer',reason='again',delay_seconds=0,stage='queued')
        second=settlements.submit_intent(next_intent,domain=self.domain)
        self.assertNotEqual(first['receipt_id'],second['receipt_id'])
        self.assertEqual(first['receipt_id'],settlements.read_receipt(first_intent,domain=self.domain)['receipt_id'])
