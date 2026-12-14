"""Real PostgreSQL coverage for the Codex lookup's account email expression index."""

from __future__ import annotations


import psycopg

from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import storage_lock_probes as probes
from tests.storage_support import record_fixtures
from tests.storage_support import codex_account_email_index_scenario
from tests.storage_support import codex_account_email_index_row_facts1
from tests.storage_support import codex_account_email_index_database_facts1
from tests.storage_support import codex_account_email_index_transaction_facts1


INDEX_NAME = "idx_registered_accounts_normalized_email"
EXPRESSION = "LOWER(BTRIM(COALESCE(email, '')))"


from tests.storage_support.storage_query_capture import executed_sql


def account_analyzes(statements):
    return [
        statement
        for statement in statements
        if statement.lstrip().upper().startswith("ANALYZE ") and '"registered_accounts"' in statement
    ]


class AccountEmailIndexAssertions:
    def index_facts(self):
        return codex_account_email_index_scenario.index_facts_database_1(self.schema)

    def assert_expected_index(self):
        facts = self.index_facts()
        self.assertIsNotNone(facts, "account normalized-email index was not created")
        self.assertEqual(facts["relkind"], "i")
        self.assertEqual(facts["table_name"], "registered_accounts")
        self.assertEqual(facts["amname"], "btree")
        self.assertFalse(facts["indisunique"], "normalization must not introduce uniqueness")
        self.assertTrue(facts["indisvalid"])
        self.assertTrue(facts["indisready"])
        self.assertEqual(facts["indnkeyatts"], 1)
        self.assertEqual(facts["indnatts"], 1)
        self.assertEqual(facts["indkey"], "0")
        self.assertEqual(facts["indoption"], "0")
        self.assertEqual(facts["expression"], "lower(btrim(COALESCE(email, ''::text)))")
        self.assertIsNone(facts["predicate"])
        return facts

    def drop_test_index(self):
        # This name belongs only to the temporary schema created by PostgresTestCase.
        self.assertTrue(self.schema.startswith("test_"))
        codex_account_email_index_database_facts1.drop_test_index_facts_1()

    def expression_stats(self):
        return codex_account_email_index_scenario.expression_stats_database_1(self.schema)


class NewAccountEmailIndexTests(AccountEmailIndexAssertions, PostgresTestCase):
    def test_new_schema_creates_nonunique_expression_index_and_analyzes_once(self):
        # Missing expression DDL or its initial ANALYZE must fail this test.
        observed_1 = codex_account_email_index_scenario.new_schema_creates_nonunique_expression_index_and_analyzes_once_database_1()
        self.assertIsNone(observed_1)
        rs.reset_ready()
        with executed_sql() as statements:
            codex_account_email_index_row_facts1.new_schema_creates_nonunique_expression_index_and_analyzes_once_init_1()
        self.assert_expected_index()
        # 初始化另为邮箱库存建立 lower(email) 索引并收集其统计。
        codex_index = next(index for index, sql in enumerate(statements) if f'CREATE INDEX "{INDEX_NAME}"' in sql)
        inventory_index = next(
            index for index, sql in enumerate(statements) if 'CREATE INDEX "idx_registered_accounts_email_lower"' in sql
        )
        self.assertLess(codex_index, inventory_index)
        self.assertEqual(len(account_analyzes(statements[codex_index:inventory_index])), 1)
        self.assertEqual(len(account_analyzes(statements[inventory_index:])), 1)


class LegacyAccountEmailIndexTests(AccountEmailIndexAssertions, PostgresTestCase):
    def setUp(self):
        self.drop_test_index()
        rs.reset_ready()
        codex_account_email_index_row_facts1.setUp_init_2()
        # Reproduce an existing table from before this index, preserving all data/schema.
        self.drop_test_index()
        codex_account_email_index_scenario.setUp_database_5()
        self.addCleanup(self.drop_test_index)
        self.addCleanup(rs.reset_ready)

    def test_legacy_rows_are_preserved_and_expression_statistics_are_created(self):
        ids = [
            record_fixtures.create_account({"email": email})
            for email in (
                " Alice@example.test ",
                "alice@example.test",
                "ALICE@EXAMPLE.TEST",
                "",
                "   ",
                "bob@example.test",
            )
        ]
        rs.reset_ready()
        with executed_sql() as statements:
            codex_account_email_index_row_facts1.legacy_rows_are_preserved_and_expression_statistics_are_created_init_3()
        self.assert_expected_index()
        self.assertEqual(len(account_analyzes(statements)), 1)
        stats = self.expression_stats()
        self.assertEqual(len(stats), 1, "ANALYZE must populate expression-index statistics")
        self.assertEqual(stats[0]["null_frac"], 0)
        observed_1, observed_2 = (
            codex_account_email_index_database_facts1.legacy_rows_are_preserved_and_expression_statistics_are_created_facts_2()
        )
        self.assertEqual(observed_1, ids)
        self.assertEqual(
            observed_2,
            [
                {"normalized": "", "count": 2},
                {"normalized": "alice@example.test", "count": 3},
                {"normalized": "bob@example.test", "count": 1},
            ],
        )

    def test_reinitialization_keeps_oid_and_does_not_reanalyze(self):
        record_fixtures.create_account({"email": "one@example.test"})
        rs.reset_ready()
        codex_account_email_index_row_facts1.reinitialization_keeps_oid_and_does_not_reanalyze_init_4()
        before = self.assert_expected_index()
        before_stats = self.expression_stats()
        self.assertEqual(len(before_stats), 1)
        with executed_sql() as statements:
            for _ in range(3):
                rs.reset_ready()
                codex_account_email_index_row_facts1.reinitialization_keeps_oid_and_does_not_reanalyze_init_5()
        self.assertEqual(self.assert_expected_index()["oid"], before["oid"])
        self.assertEqual(self.expression_stats(), before_stats)
        self.assertEqual(account_analyzes(statements), [])
        self.assertFalse(
            any(
                statement.lstrip().upper().startswith(("CREATE INDEX", "DROP INDEX")) and INDEX_NAME in statement
                for statement in statements
            )
        )

    def test_correct_precreated_index_is_reused_without_analyze(self):
        record_fixtures.create_account({"email": "precreated@example.test"})
        codex_account_email_index_database_facts1.correct_precreated_index_is_reused_without_analyze_facts_3()
        before = self.assert_expected_index()
        rs.reset_ready()
        with executed_sql() as statements:
            codex_account_email_index_row_facts1.correct_precreated_index_is_reused_without_analyze_init_6()
        self.assertEqual(self.assert_expected_index()["oid"], before["oid"])
        self.assertEqual(account_analyzes(statements), [])
        self.assertEqual(len(self.expression_stats()), 1)

    def test_normalized_duplicates_and_nullable_legacy_emails_remain_insertable(self):
        # The raw-email unique index remains; normalized uniqueness must not be added.
        codex_account_email_index_transaction_facts1.normalized_duplicates_and_nullable_legacy_emails_remain_insertable_facts_1()
        rs.reset_ready()
        codex_account_email_index_row_facts1.normalized_duplicates_and_nullable_legacy_emails_remain_insertable_init_7()
        self.assert_expected_index()
        values = [" Alice@example.test ", "alice@example.test", "ALICE@EXAMPLE.TEST", "", "   ", None, None]
        observed_1 = codex_account_email_index_database_facts1.normalized_duplicates_and_nullable_legacy_emails_remain_insertable_facts_4(
            values
        )
        self.assertEqual(observed_1, [{"normalized": "", "count": 4}, {"normalized": "alice@example.test", "count": 3}])

    def test_same_named_wrong_index_is_rejected_without_replacement(self):
        # IF NOT EXISTS alone silently accepts each incompatible lookup index.
        definitions = probes.wrong_email_index_cases()
        for definition in definitions:
            with self.subTest(definition=definition):
                self.drop_test_index()
                probes.create_wrong_email_index(definition)
                before = self.index_facts()
                rs.reset_ready()
                with executed_sql() as statements:
                    with self.assertRaisesRegex(RuntimeError, INDEX_NAME):
                        codex_account_email_index_row_facts1.same_named_wrong_index_is_rejected_without_replacement_init_8()
                after = self.index_facts()
                self.assertEqual(after["oid"], before["oid"])
                self.assertEqual(after["definition"], before["definition"])
                self.assertEqual(account_analyzes(statements), [])

    def test_same_named_unique_index_is_rejected_without_replacement(self):
        codex_account_email_index_database_facts1.same_named_unique_index_is_rejected_without_replacement_facts_6()
        before = self.index_facts()
        self.assertTrue(before["indisunique"])
        rs.reset_ready()
        with self.assertRaisesRegex(RuntimeError, INDEX_NAME):
            codex_account_email_index_row_facts1.same_named_unique_index_is_rejected_without_replacement_init_9()
        after = self.index_facts()
        self.assertEqual(after["oid"], before["oid"])
        self.assertTrue(after["indisunique"])

    def test_same_named_invalid_nonunique_index_is_rejected_without_replacement(self):
        account_id = record_fixtures.create_account({"email": "blocked-build@example.test"})
        # Concurrent build registers its index, then waits for this pre-existing writer.
        # Cancel the build through a local timeout, producing a real invalid index
        # without changing pg_index or requiring superuser permissions.
        with probes.cancelled_email_index_writer(account_id):
            with self.assertRaises(psycopg.errors.QueryCanceled):
                probes.build_blocked_email_index()
        before = self.index_facts()
        self.assertIsNotNone(before, "concurrent cancellation must leave a catalog index")
        self.assertFalse(before["indisunique"])
        self.assertFalse(before["indisvalid"])
        rs.reset_ready()
        with self.assertRaisesRegex(RuntimeError, INDEX_NAME):
            codex_account_email_index_row_facts1.same_named_invalid_nonunique_index_is_rejected_without_replacement_init_10()
        after = self.index_facts()
        self.assertEqual(after["oid"], before["oid"])
        self.assertFalse(after["indisvalid"])
