"""批量 Worker 测试的注册、提交和隔离初始化。"""
from contextlib import ExitStack
from unittest.mock import patch
from core.operations import bulk_mutation_worker as worker, task_gateway
from core.operations.bulk_mutations import BulkItemResult
from core.storage.operations import bulk_mutations as commands, store as operation
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_bulk_counters as fixture


class BulkMutationWorkerFixture(PostgresTestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        from core import account_task_store
        self.stack.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.stack.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        operation.reset_ready()
        operation.init()
        commands.init()
        fixture.initialize_counters()

    def _register(self, name="test_increment", *, handler=None, parameter_allowlist=()):
        def increment(chunk, parameters, *, conn):
            from tests.storage_support.operations_bulk_counters import increment as increment_counter
            increment_counter(conn, chunk)
            return [BulkItemResult(key=key, status="updated") for key in chunk]
        worker.register_bulk_mutation_handler(name, handler or increment,
            parameter_allowlist=parameter_allowlist)
        return increment


    def _submit(self, targets, *, key="request", operation_name="test_increment", parameters=None):
        return worker.submit_bulk_mutation(operation_name, targets, parameters or {},
            idempotency_key=key, trigger="manual")


    def _claim(self, submitted, *, execution="test-worker"):
        run = operation.claim_run(submitted["run_id"], execution_id=execution, worker_pid=123)
        self.assertIsNotNone(run)
        return task_gateway.OperationHandlerContext(run, execution_id=execution)


    def _counters(self):
        return fixture.counter_snapshot()
