"""映射队列领取保留过期恢复、尝试次数和外层事务行锁。"""

from core.storage.operations import projection, store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import orm_registration_projection as setup
from tests.storage_support import projection_queue_orm_verification as support
from tests.storage_support.orm_rows import mapped_operations


class ProjectionQueueClaimOrmTests(OperationStoreFixture):
    def queued_batch(self):
        _, job_id = self._seed_pending_registration()
        projection.sync_registration_job(job_id)
        task = store.list_tasks(page_size=10)['items'][0]
        batch_id = setup.create_batch_for_task(task['id'])
        projection.enqueue_batch_projection(batch_id)
        return batch_id

    def test_expired_running_lease_is_reclaimed_through_mapped_update(self):
        self.queued_batch()
        previous = projection.claim_projection(worker_id='expired-owner')
        support.expire_running_queue(previous['id'])

        with mapped_operations() as observed:
            claimed = projection.claim_projection(worker_id='replacement-owner')

        self.assertEqual((previous['id'], 'running', 2, 'replacement-owner'),
                         (claimed['id'], claimed['status'], claimed['attempts'], claimed['worker_id']))
        self.assertIsNone(claimed['last_error'])
        self.assertIn('operation_projection_queue', observed['write'])
        self.assertIn('operation_projection_queue', observed['select'])

    def test_second_transaction_skips_queue_lock_after_orm_session_exits(self):
        batch_id = self.queued_batch()
        claimed, skipped = support.claim_while_first_transaction_holds_queue()

        self.assertEqual(batch_id, claimed['batch_id'])
        self.assertEqual('first-owner', claimed['worker_id'])
        self.assertIsNone(skipped)
