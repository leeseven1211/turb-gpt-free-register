"""批次性能迁移保留旧数据、唯一性、独立 schema 边界和事务回滚。"""
from psycopg.errors import LockNotAvailable

from tests.storage_support import batch_schema_upgrade as facts
from tests.storage_support.operation_schema_domains import separated_domains
from tests.support_pg import PostgresTestCase


_QUEUE = {"operation_projection_queue_batch_id_key": "batch_id"}
_LEGACY = {"uq_operation_projection_queue_batch": "batch_id"}


class BatchSchemaUpgradeTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(separated_domains())

    def assert_current(self, indexes):
        versions, queue, objects = facts.task_state()
        self.assertEqual(versions, [4, 5, 6, 7, 8])
        self.assertEqual(queue, indexes)
        self.assertEqual(objects, {"requests": True, "attempt": "attempt_id", "item_run": "run_id"})

    def assert_current_mail(self):
        versions, indexes = facts.mail_state()
        self.assertEqual(versions, list(range(1, 14)))
        self.assertEqual(indexes, {
            "registration_jobs": ("batch_id", "lower(email)"),
            "registration_batch_email_claims": ("batch_id", "lower(email)"),
        })

    def test_fresh_and_repeated_upgrade_use_separate_domains(self):
        self.assert_current(_QUEUE)
        self.assert_current_mail()
        facts.migrate_v8()
        facts.migrate_v13()
        self.assert_current(_QUEUE)
        self.assert_current_mail()

    def test_v7_removes_only_duplicate_and_preserves_queue(self):
        facts.prepare_v7()
        facts.migrate_v8()
        self.assert_current(_QUEUE)
        self.assertEqual(facts.queue_result(), [{"attempts": 41, "dirty": True, "source_version": 99}])

    def test_standalone_legacy_key_is_retained(self):
        facts.prepare_v7("standalone")
        facts.migrate_v8()
        self.assert_current(_LEGACY)
        self.assertEqual(len(facts.queue_result()), 1)

    def test_missing_key_is_installed(self):
        facts.prepare_v7("absent")
        facts.migrate_v8()
        self.assert_current(_LEGACY)
        self.assertEqual(len(facts.queue_result()), 1)

    def test_foreign_key_backed_by_old_index_is_preserved(self):
        facts.prepare_v7("foreign_key")
        facts.migrate_v8()
        self.assert_current(_QUEUE | _LEGACY)

    def test_same_name_with_different_key_is_never_removed(self):
        facts.prepare_v7("different")
        facts.migrate_v8()
        self.assert_current(_QUEUE | {"uq_operation_projection_queue_batch": "id"})

    def test_failed_queue_lock_rolls_back_and_retry_succeeds(self):
        facts.prepare_v7()
        with facts.queue_reader(), self.assertRaises(LockNotAvailable):
            facts.migrate_v8()
        versions, indexes, objects = facts.task_state()
        self.assertEqual(versions, [4, 5, 6, 7])
        self.assertEqual(indexes, _QUEUE | _LEGACY)
        self.assertEqual(objects, {"requests": False, "attempt": None, "item_run": None})
        facts.migrate_v8()
        self.assert_current(_QUEUE)

    def test_bad_task_index_rolls_back_v8(self):
        facts.prepare_v7("bad_attempt")
        with self.assertRaisesRegex(RuntimeError, "idx_operation_tasks_attempt_id"):
            facts.migrate_v8()
        versions, _, objects = facts.task_state()
        self.assertEqual(versions, [4, 5, 6, 7])
        self.assertEqual(objects, {"requests": False, "attempt": "account_id", "item_run": None})

    def test_v12_rejects_wrong_expression_then_upgrades_without_rebuilding(self):
        facts.prepare_v12(broken=True)
        try:
            with self.assertRaisesRegex(RuntimeError, "idx_registration_jobs_batch_email_lower"):
                facts.migrate_v13()
            self.assertEqual(facts.mail_state(), (
                list(range(1, 13)), {"registration_jobs": ("batch_id", "email")},
            ))
        finally:
            facts.prepare_v12()
        facts.migrate_v13()
        self.assert_current_mail()

    def test_index_lookup_preserves_cardinality_and_uses_new_paths(self):
        plans = facts.lookup_plans()
        self.assertEqual(len(plans), 4)
        for name, plan in plans.items():
            with self.subTest(index=name):
                self.assertEqual(plan["rows"], (1, 1))
                self.assertTrue(plan["used"], plan)
