"""正常受管终态锁往返收敛，锁后回执和租约继续使用新快照。"""
from core.operations.settlement_contracts import seal_intent, thaw
from tests.operations import test_managed_terminal_write as terminal_fixture
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import settlement_managed_lock as storage


class ManagedTerminalLockTests(RecoveryPostgresFixture):
    prepare = terminal_fixture.ManagedTerminalWriteTests.prepare

    def test_normal_context_matches_original_and_reduces_select_round_trips(self):
        (_, intent), = self.prepare()
        origin = thaw(intent.origin)
        with storage.measured() as old_count:
            original = storage.acquire(origin, intent, self.domain, old=True)
        with storage.measured() as new_count:
            candidate = storage.acquire(origin, intent, self.domain)
        self.assertEqual(original, candidate)
        self.assertEqual(4, storage.query_count(new_count))
        self.assertGreaterEqual(storage.query_count(old_count) - storage.query_count(new_count), 4)
        locked = next(query for query in new_count['queries'] if 'terminal_located_run AS MATERIALIZED' in query)
        self.assertEqual(4, locked.count('FOR UPDATE OF'))
        self.assertEqual(5, locked.count('MATERIALIZED'))

    def test_fallback_rolls_back_all_partial_business_locks(self):
        (_, intent), = self.prepare()
        self.assertIsNone(storage.fallback_releases_locks(thaw(intent.origin), intent, self.domain))

    def test_non_read_committed_and_special_intents_keep_original_path(self):
        (_, intent), = self.prepare()
        origin = thaw(intent.origin)
        self.assertIsNone(storage.acquire(origin, intent, self.domain, repeatable=True))
        for patch in ({'status': 'failed'}, {'status': 'success', 'diagnostic': {}},
                      {'status': 'success', 'force_terminate': True}):
            with self.subTest(payload=patch):
                altered = seal_intent(kind='terminal', origin=origin, payload=patch)
                self.assertIsNone(storage.acquire(origin, altered, self.domain))

    def test_lease_added_during_target_wait_is_read_after_lock(self):
        (_, intent), = self.prepare()
        origin = thaw(intent.origin)
        result = storage.change_while_waiting(origin, intent, self.domain, change='lease')
        self.assertEqual(2, result['run']['_lease_count'])

    def test_run_identity_changed_during_wait_cannot_reuse_wrong_task_lock(self):
        (_, first), (_, second) = self.prepare(2)
        origin = thaw(first.origin)
        self.assertIsNone(storage.change_while_waiting(origin, first, self.domain,
            change='task', task_id=second.origin['task_id']))
