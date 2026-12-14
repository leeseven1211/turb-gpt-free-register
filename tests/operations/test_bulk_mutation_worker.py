from __future__ import annotations
from core.storage.operations.bulk_work import BulkChunk

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import pytest

from core.operations import bulk_mutation_worker as worker, task_gateway
from core.operations.bulk_mutations import BulkItemResult
from core.operations.runtime import OperationCancelled
from core.storage.operations import bulk_mutations as commands, store as operation
from tests.operations.support_bulk_mutation_worker import BulkMutationWorkerFixture
from tests.operations.bulk_mutation_worker_receipt_cases import BulkMutationReceiptCases
from tests.storage_support import operations_bulk_counters as fixture


@pytest.fixture(autouse=True)
def _restore_registries():
    from core.operations import concurrency
    names = ('_DISPATCH_HANDLERS', '_DISPATCH_CAPACITY_HANDLERS', '_OPERATION_HANDLERS',
        '_OPERATION_ACTIONS', '_OPERATION_ACTION_SOURCES', '_OPERATION_HANDLER_ALLOWLISTS')
    snapshots = {name:dict(getattr(task_gateway, name)) for name in names}
    old_handlers = dict(worker._HANDLERS)
    old_registered = worker._RUNTIME_REGISTERED
    old_aliases = dict(concurrency._ALIASES)
    yield
    worker._HANDLERS.clear()
    worker._HANDLERS.update(old_handlers)
    worker._RUNTIME_REGISTERED = old_registered
    concurrency._ALIASES.clear()
    concurrency._ALIASES.update(old_aliases)
    for name, values in snapshots.items():
        getattr(task_gateway, name).clear()
        getattr(task_gateway, name).update(values)


def test_unknown_operation_is_rejected_before_persistence():
    with pytest.raises(ValueError, match="bulk_handler_not_registered"):
        worker.submit_bulk_mutation("unregistered-test", [1], {},
            idempotency_key="unknown", trigger="manual")


def test_parameters_require_allowlist_and_reject_sensitive_fields():
    worker.register_bulk_mutation_handler("test_allowlist", lambda chunk, parameters, *, conn: [],
        parameter_allowlist=("note", "session"))
    for parameters in ({"other": 1}, {"session": "secret"}, {"note": object()}):
        with pytest.raises((ValueError, TypeError)):
            worker.submit_bulk_mutation("test_allowlist", [1], parameters,
                idempotency_key="invalid", trigger="manual")


def test_invalid_chunk_size_and_foreign_run_are_rejected_before_claim():
    for size in (0, 501, True):
        with pytest.raises(ValueError, match="invalid_bulk_chunk_size"):
            worker.register_bulk_mutation_handler("chunk_validation", lambda chunk, parameters, *, conn: [], chunk_size=size)
    with patch.object(task_gateway, '_operation') as storage, patch.object(task_gateway, '_execute_operation_handler') as execute:
        storage.return_value.get_run.return_value = {'id':4,'task_type':'codex_retry',
            'source_system':'native_operations','data':{'command_id':1}}
        assert worker.run_bulk_mutation(4)['status'] == 'not_bulk_mutation'
        execute.assert_not_called()


@pytest.mark.parametrize('secret', [
    'Bearer synthetic-bearer-secret',
    'sk-syntheticsecret000000000000000',
    '-----BEGIN PRIVATE KEY-----\nsynthetic-private-value\n-----END PRIVATE KEY-----',
])
def test_receipt_redacts_all_credential_patterns(secret):
    receipt = worker._receipt_value({'reason':secret,'values':[secret]})
    assert secret not in receipt['reason']
    assert secret not in receipt['values'][0]
    assert 'synthetic-private-value' not in receipt['reason']


class BulkMutationWorkerTests(BulkMutationReceiptCases, BulkMutationWorkerFixture):


    def test_complete_targets_and_receipts_survive_above_five_thousand(self):
        self._register()
        submitted = self._submit(list(range(5001)))
        command = commands.get_command(submitted["command_id"])
        self.assertEqual(list(range(5001)), command["targets"])
        run = operation.get_run(submitted["run_id"])
        self.assertEqual({"command_id", "operation", "bulk_mutation"}, set(run["data"]))
        result = worker._handle_claimed_bulk_mutation(self._claim(submitted))
        self.assertEqual(5001, result.summary["updated_count"])
        persisted = commands.get_command_result(submitted["command_id"])
        self.assertEqual(5001, len(persisted["items"]))
        self.assertEqual(list(range(5001)), [item["key"] for item in persisted["items"]])
        self.assertEqual({1}, set(self._counters().values()))
        events = operation.list_task_events(submitted["task_id"], run_id=submitted["run_id"], limit=100)
        self.assertTrue(events["items"])
        self.assertTrue(all("items" not in event["detail"] for event in events["items"]))

    def test_crash_after_business_write_rolls_back_chunk_and_reentry_does_not_increment_twice(self):
        increment = self._register()
        submitted = self._submit([1, 2])
        context = self._claim(submitted)

        def crash(chunk, parameters, *, conn: BulkChunk):
            increment(chunk, parameters, conn=conn)
            raise KeyboardInterrupt("simulated crash before receipt")

        worker.register_bulk_mutation_handler("test_increment", crash)
        with self.assertRaises(KeyboardInterrupt):
            worker._handle_claimed_bulk_mutation(context)
        self.assertEqual({}, self._counters())
        self.assertEqual([], commands.get_command_result(submitted["command_id"])["items"])
        self._register()
        first = worker._handle_claimed_bulk_mutation(context)
        second = worker._handle_claimed_bulk_mutation(context)
        self.assertEqual(2, first.summary["updated_count"])
        self.assertEqual(2, second.summary["updated_count"])
        self.assertEqual({1: 1, 2: 1}, self._counters())

    def test_committed_chunk_receipt_survives_new_run_after_interruption(self):
        increment = self._register()
        submitted = self._submit(list(range(501)))
        context = self._claim(submitted)

        def crash_second(chunk, parameters, *, conn: BulkChunk):
            if chunk[0] == 500:
                raise KeyboardInterrupt("worker restart")
            return increment(chunk, parameters, conn=conn)

        worker.register_bulk_mutation_handler("test_increment", crash_second)
        with self.assertRaises(KeyboardInterrupt):
            worker._handle_claimed_bulk_mutation(context)
        operation.finish_run(context.run_id, status="interrupted", execution_id=context.execution_id)
        retry = operation.retry_runtime_task(submitted["task_id"])
        self._register()
        next_context = self._claim({**submitted, "run_id": retry["id"]}, execution="replacement-worker")
        result = worker._handle_claimed_bulk_mutation(next_context)
        self.assertEqual(501, result.summary["updated_count"])
        self.assertEqual(501, len(commands.get_command_result(submitted["command_id"])["items"]))
        self.assertEqual({1}, set(self._counters().values()))

    def test_same_key_different_payload_conflicts_and_concurrent_same_key_creates_once(self):
        self._register(parameter_allowlist=("note",))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self._submit([1, 2], parameters={"note": "a"}), range(2)))
        self.assertEqual(results[0]["command_id"], results[1]["command_id"])
        self.assertEqual(results[0]["run_id"], results[1]["run_id"])
        with self.assertRaisesRegex(ValueError, "idempotency_key_conflict"):
            self._submit([1, 3], parameters={"note": "a"})
        with self.assertRaisesRegex(ValueError, "idempotency_key_conflict"):
            self._submit([1, 2], parameters={"note": "b"})
        self.assertEqual((1, 1), fixture.mutation_persistence_counts())

    def test_cancel_between_chunks_preserves_committed_chunk_and_stops_remaining(self):
        self._register()
        submitted = self._submit(list(range(501)))
        context = self._claim(submitted)
        original_report = context.report

        def report(**event):
            stored = original_report(**event)
            if event.get("event_type") == "bulk.chunk.completed":
                operation.request_run_cancel(context.run_id, reason="test cancellation")
            return stored

        with patch.object(context, "report", report):
            with self.assertRaises(OperationCancelled):
                worker._handle_claimed_bulk_mutation(context)
        self.assertEqual(500, len(self._counters()))
        self.assertEqual(500, len(commands.get_command_result(submitted["command_id"])["items"]))

    def test_missing_result_is_failed_and_failure_reason_is_durable(self):
        self._register(handler=lambda chunk, parameters, *, conn: [
            BulkItemResult(key=1, status="failed", reason_code="target_locked")])
        submitted = self._submit([1, 2])
        result = worker._handle_claimed_bulk_mutation(self._claim(submitted))
        self.assertEqual(2, result.summary["failed_count"])
        persisted = commands.get_command_result(submitted["command_id"])
        self.assertEqual(["target_locked", "bulk_result_missing"],
            [item["reason_code"] for item in persisted["items"]])

    def test_failed_chunk_rolls_back_mutation_and_records_stable_reason(self):
        increment = self._register()
        def fail(chunk, parameters, *, conn: BulkChunk):
            increment(chunk, parameters, conn=conn)
            raise worker.BulkChunkFailed()
        self._register(handler=fail)
        submitted = self._submit([1])
        result = worker._handle_claimed_bulk_mutation(self._claim(submitted))
        self.assertEqual("failed", result.status)
        self.assertEqual({}, self._counters())
        self.assertEqual("bulk_chunk_failed",
            commands.get_command_result(submitted["command_id"])["items"][0]["reason_code"])
        self.assertEqual("failed", commands.get_command_result(submitted["command_id"])["chunks"][0]["status"])

    def test_database_failure_does_not_become_a_permanent_failed_receipt(self):
        from psycopg import OperationalError
        increment = self._register()
        def fail(chunk, parameters, *, conn: BulkChunk):
            increment(chunk, parameters, conn=conn)
            raise OperationalError("synthetic connection failure")
        self._register(handler=fail)
        submitted = self._submit([1])
        context = self._claim(submitted)
        result = worker._handle_claimed_bulk_mutation(context)
        self.assertEqual('deferred', result['status'])
        self.assertEqual({}, self._counters())
        self.assertEqual([], commands.get_command_result(submitted["command_id"])["items"])
        self._register()
        fixture.make_run_immediately_retryable(context.run_id)
        recovered = worker._handle_claimed_bulk_mutation(self._claim(submitted, execution='replacement'))
        self.assertEqual(1, recovered.summary['updated_count'])
        self.assertEqual({1:1}, self._counters())
