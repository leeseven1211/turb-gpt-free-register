"""批量回执、幂等和提交后通知的行为回归。"""
from unittest.mock import patch
from core.operations import bulk_mutation_worker as worker
from core.operations.bulk_mutations import BulkItemResult
from core.storage.operations import bulk_mutations as commands
from tests.storage_support import operations_bulk_counters as fixture


class BulkMutationReceiptCases:
    def test_deterministic_handler_errors_are_stable_failed_receipts(self):
        handlers = [
            lambda chunk, parameters, *, conn: [{'key':1,'status':'invalid-status'}],
            lambda chunk, parameters, *, conn: [BulkItemResult(1,'updated',data=object())],
            lambda chunk, parameters, *, conn: (_ for _ in ()).throw(TypeError('synthetic contract error')),
        ]
        for index, handler in enumerate(handlers):
            self._register(handler=handler)
            submitted = self._submit([1], key=f'contract-error-{index}')
            context = self._claim(submitted)
            result = worker._handle_claimed_bulk_mutation(context)
            self.assertEqual('failed', result.status)
            receipt = commands.get_command_result(submitted['command_id'])
            self.assertEqual('bulk_handler_error', receipt['items'][0]['reason_code'])
            self.assertEqual('bulk_handler_error', receipt['chunks'][0]['reason_code'])
            self.assertEqual('failed', receipt['chunks'][0]['status'])
            self._register()
            repeated = worker._handle_claimed_bulk_mutation(context)
            self.assertEqual('failed', repeated.status)
            self.assertEqual({}, self._counters())


    def test_committed_mixed_item_results_do_not_imply_whole_chunk_rollback(self):
        self._register(handler=lambda chunk, parameters, *, conn: [
            BulkItemResult(1,'updated'),BulkItemResult(2,'failed','target_locked')])
        submitted = self._submit([1,2])
        worker._handle_claimed_bulk_mutation(self._claim(submitted))
        chunk = commands.get_command_result(submitted['command_id'])['chunks'][0]
        self.assertEqual('updated', chunk['status'])
        self.assertNotIn('reason_code', chunk)


    def test_idempotency_is_operation_scoped_and_ignores_order_duplicates_and_chunk_size(self):
        increment = self._register(parameter_allowlist=('note',))
        first = self._submit([2,1,1], parameters={'note':'a'})
        worker.register_bulk_mutation_handler('test_increment', increment,
            parameter_allowlist=('note',), chunk_size=1)
        same = self._submit([1,2], parameters={'note':'a'})
        self.assertEqual(first['command_id'], same['command_id'])
        self._register('different_operation')
        other = self._submit([1,2], operation_name='different_operation')
        self.assertNotEqual(first['command_id'], other['command_id'])


    def test_chunk_transaction_reads_only_sql_target_slice(self):
        self._register()
        submitted = self._submit(list(range(1001)))
        context = self._claim(submitted)
        with fixture.capture_chunk_targets() as seen:
            worker._handle_claimed_bulk_mutation(context)
        self.assertEqual([500,500,1], [len(row['chunk']) for row in seen])
        self.assertTrue(all('input_targets' not in row and 'targets' not in row for row in seen))


    def test_commit_failure_leaves_no_receipt_and_can_retry(self):
        from psycopg import OperationalError
        increment = self._register()
        armed = False
        def increment_before_commit(chunk, parameters, *, conn):
            nonlocal armed
            values = increment(chunk, parameters, conn=conn)
            armed = True
            return values
        self._register(handler=increment_before_commit)
        submitted = self._submit([1])
        context = self._claim(submitted)
        def consume_armed():
            nonlocal armed
            result, armed = armed, False
            return result
        with fixture.fail_armed_commit(consume_armed):
            result = worker._handle_claimed_bulk_mutation(context)
        self.assertEqual('deferred', result['status'])
        self.assertEqual({}, self._counters())
        self.assertEqual([], commands.get_command_result(submitted['command_id'])['items'])


    def test_note_business_text_is_preserved_and_receipt_diagnostics_are_redacted(self):
        note = '用户记录 https://user:password@example.test 和 eyJabcdefghijklm.abcdefghijklmn.abcdefghijklmn'
        observed = []
        def handler(chunk, parameters, *, conn):
            observed.append(parameters['note'])
            return [BulkItemResult(1,'failed','explicit_failure',reason=note,
                data={'note':note,'access_token':'should-not-persist'})]
        self._register(handler=handler,parameter_allowlist=('note',))
        submitted = self._submit([1], parameters={'note':note})
        worker._handle_claimed_bulk_mutation(self._claim(submitted))
        self.assertEqual([note], observed)
        self.assertEqual(note,commands.get_command(submitted['command_id'])['parameters']['note'])
        receipt = commands.get_command_result(submitted['command_id'])['items'][0]
        self.assertNotIn('user:password',receipt['reason'])
        self.assertNotIn('eyJabcdefghijklm',receipt['reason'])
        self.assertNotIn('access_token',receipt['data'])


    def test_stale_execution_fence_cannot_mutate_or_store_receipt(self):
        self._register()
        submitted = self._submit([1])
        context = self._claim(submitted)
        fixture.supersede_execution(context.run_id)
        with self.assertRaises(PermissionError):
            worker._handle_claimed_bulk_mutation(context)
        self.assertEqual({}, self._counters())
        self.assertEqual([], commands.get_command_result(submitted["command_id"])["items"])


    def test_submission_rollback_leaves_neither_command_nor_task(self):
        self._register()
        actual_attach = commands.attach_task
        def reject(*args, **kwargs):
            actual_attach(*args, **kwargs)
            raise RuntimeError('abort queue transaction')
        with patch.object(commands, 'attach_task', reject):
            with self.assertRaisesRegex(RuntimeError, 'abort queue transaction'):
                self._submit([1])
        self.assertEqual((0, 0), fixture.mutation_persistence_counts())


    def test_after_commit_observes_committed_data_and_reentry_reissues_idempotent_notification(self):
        increment = self._register()
        observed = []
        def after_commit(chunk, parameters, items):
            observed.append((self._counters(), len(items)))
        worker.register_bulk_mutation_handler('test_increment', increment, after_commit=after_commit)
        submitted = self._submit([1, 2])
        context = self._claim(submitted)
        worker._handle_claimed_bulk_mutation(context)
        worker._handle_claimed_bulk_mutation(context)
        self.assertEqual([({1:1,2:1},2),({1:1,2:1},2)], observed)
