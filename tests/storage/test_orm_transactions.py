"""ORM 借用单一 PostgreSQL 会话的真实事务契约。"""

from psycopg import errors

from tests.storage_support import orm_transaction_probes as probes
from tests.support_pg import PostgresTestCase
from tests.storage_support import orm_transactions_row_facts1
from tests.storage_support import orm_transactions_database_facts1


class ORMTransactionTests(PostgresTestCase):
    def setUp(self):
        orm_transactions_row_facts1.setUp_init_1()

    def test_same_physical_session_dict_factory_and_external_transaction(self):
        observed_1, observed_2, observed_3, observed_4 = (
            orm_transactions_database_facts1.same_physical_session_dict_factory_and_external_transaction_facts_1()
        )
        self.assertEqual(observed_1, observed_2)
        self.assertEqual(7, observed_3)
        self.assertEqual({"value": 7}, observed_4)

    def test_external_rollback_and_savepoint_remain_owned_by_caller(self):
        observed_1 = orm_transactions_database_facts1.external_rollback_and_savepoint_remain_owned_by_caller_facts_2()
        self.assertEqual(0, observed_1)

    def test_driver_exception_class_and_outer_transaction_survive(self):
        with probes.transaction_probe() as probe:
            with self.assertRaises(errors.DivisionByZero):
                probe.divide_by_zero()
            self.assertEqual(3, probe.value_after_error())

    def test_deadline_cursor_is_not_unwrapped_and_next_borrow_is_clean(self):
        with self.assertRaises(errors.QueryCanceled):
            probes.sleep_past_deadline()
        observed_1 = (
            orm_transactions_database_facts1.deadline_cursor_is_not_unwrapped_and_next_borrow_is_clean_facts_3()
        )
        self.assertEqual("0", observed_1)

    def test_deadline_is_reapplied_to_every_statement(self):
        with self.assertRaises(TimeoutError):
            probes.query_after_deadline()

    def test_readonly_and_transaction_lock_share_the_callers_scope(self):
        self.assertEqual(1, probes.read_only_value())
        with probes.advisory_lock_owner():
            with self.assertRaises(errors.LockNotAvailable):
                probes.contend_advisory_lock()
        observed_1 = orm_transactions_database_facts1.readonly_and_transaction_lock_share_the_callers_scope_facts_4()
        self.assertTrue(observed_1)

    def test_autocommit_connection_is_rejected_before_any_orm_query(self):
        with self.assertRaisesRegex(ValueError, "autocommit"):
            probes.query_with_autocommit()

    def test_commit_is_rejected_and_scope_close_keeps_uncommitted_writes(self):
        with probes.transaction_probe(commit_fixture=True) as probe:
            with probe.borrowed_commit_scope():
                with self.assertRaisesRegex(RuntimeError, "禁止提交"):
                    probe.reject_commit()
            self.assertEqual(1, probe.commit_fixture_count())
