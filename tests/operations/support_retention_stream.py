"""流式归档回归的隔离装配、建数入口和公共断言。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from core import account_task_store
from core.operations import retention
from core.storage.operations import history, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_stream_seed as stream_seed
from tests.storage_support import operations_stream_mutations as fixture


class RetentionStreamFixture(PostgresTestCase):
    def setUp(self):
        import os
        self.enterContext(patch.dict(os.environ, {'OPERATION_TASK_DB_SCHEMA': self.schema}))
        self.assertEqual(self.schema, history.common._schema_name())
        schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        schema_patch.start()
        self.addCleanup(schema_patch.stop)
        ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        ready_patch.start()
        self.addCleanup(ready_patch.stop)
        account_task_store.init()
        store.init()


    def _seed_task(self):
        return stream_seed.seed_terminal_history()


    def _retained_rows(self):
        return stream_seed.retained_task_event_counts()


    def _seed_run(self, task_id, number=1):
        return stream_seed.seed_history_run(task_id, number)


    def _seed_diagnostic_history(self):
        return stream_seed.seed_diagnostic_history()


    def _record_primary_events(self, run_id, event_ids):
        return stream_seed.record_primary_events(run_id, event_ids)


    def _seed_tasks(self, count):
        return stream_seed.seed_terminal_tasks(count)


    def _seed_batch(self):
        return stream_seed.seed_empty_terminal_batch()


    def _assert_new_batch_reference_preserved(self, reference):
        batch_id = self._seed_batch()
        task_id = self._seed_tasks(1)[0]
        run_id = self._seed_run(task_id)
        fixture.mark_history_task_running(task_id)
        write_file = retention.archive_snapshot_stream

        def attach(*args, **kwargs):
            receipt = write_file(*args, **kwargs)
            fixture.attach_batch_reference(reference, batch_id, task_id, run_id)
            return receipt

        with TemporaryDirectory() as directory, patch.object(retention, "_ARCHIVE_ROOT", Path(directory)), \
                patch.object(retention, "archive_snapshot_stream", side_effect=attach):
            result = retention._cleanup_batch(7, lambda: None)
            self.assertTrue(result.get("retry"))
            self.assertEqual([], list(Path(directory).iterdir()))
        self.assertEqual(1, fixture.remaining_batch_count())
