"""注册兼容投影使用映射实体，并保留持久队列的脏标记和重试。"""
from core.storage.operations import projection, store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support.orm_rows import mapped_operations
from tests.storage_support import orm_registration_projection as support


class RegistrationProjectionOrmTests(OperationStoreFixture):
    def test_projection_and_dirty_queue_writes_are_mapped(self):
        account_id, job_id = self._seed_pending_registration()
        with mapped_operations() as observed:
            projection.sync_registration_job(job_id)
            task = store.list_tasks(page_size=10)['items'][0]
            batch_id = support.create_batch_for_task(task['id'])
            projection.enqueue_batch_projection(batch_id)
            claimed = projection.claim_projection(worker_id='synthetic')
            projection.enqueue_batch_projection(batch_id)
            updated = support.complete(batch_id, claimed['id'])
        self.assertEqual(updated['status'], 'queued')
        self.assertIn('operation_batches', observed['write'])
        self.assertIn('operation_projection_queue', observed['write'])
        self.assertIn('operation_runs', observed['select'])
        self.assertEqual(store.get_task(task['id'])['account_id'], account_id)
