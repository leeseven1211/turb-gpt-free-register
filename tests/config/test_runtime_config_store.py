# -*- coding: utf-8 -*-
import os
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage import runtime_config as store
from tests.support_pg import PostgresTestCase, drop_schema, temporary_schema_name
from tests.storage_support import runtime_config_facts as config_facts
from tests.storage_support import runtime_config_transactions as config_transactions


class RuntimeConfigStoreTests(PostgresTestCase):
    def setUp(self):
        self.key = Fernet.generate_key().decode("ascii")
        self.environment = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": self.key})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_missing_tables_are_read_only_and_inactive(self):
        schema = temporary_schema_name("config_empty")
        with patch.dict(os.environ, {"TURB_DB_SCHEMA": schema}):
            self.assertEqual((None, 0), store.read_snapshot())
            self.assertIsNone(store.read_values())
            self.assertFalse(store.is_active())
            self.assertEqual(0, store.current_revision())
        self.assertIsNone(config_facts.schema_presence(schema))

    def test_activation_preserves_raw_strings_and_encrypts_current_and_historical_values(self):
        values = {"API_KEY": "first-private-value", "EMPTY": "", "MULTILINE": "中文\n第二行\n", "LIST": " a, b "}
        self.assertEqual(sorted(values), store.write_values(values, activate=True, source="migration"))
        self.assertTrue(store.is_active())
        self.assertEqual(values, store.read_values())
        self.assertEqual(1, store.current_revision())
        store.write_values({"API_KEY": "second-private-value"})
        raw_current, raw_history = config_facts.encrypted_rows()
        self.assertNotIn("first-private-value", raw_current + raw_history)
        self.assertNotIn("second-private-value", raw_current + raw_history)
        self.assertNotIn("第二行", raw_current + raw_history)
        self.assertEqual("second-private-value", store.read_values()["API_KEY"])
        old, new = config_facts.api_key_revision_two()
        cipher = Fernet(self.key.encode())
        self.assertEqual(b"first-private-value", cipher.decrypt(old.encode()))
        self.assertEqual(b"second-private-value", cipher.decrypt(new.encode()))

    def test_unactivated_values_stay_inactive_until_explicit_activation(self):
        self.assertEqual(["A"], store.write_values({"A": "value"}))
        with patch.object(store, "_cipher", side_effect=AssertionError("未激活不应解密")):
            self.assertEqual((None, 1), store.read_snapshot())
        self.assertIsNone(store.read_values())
        self.assertFalse(store.is_active())
        self.assertEqual([], store.write_values({}, activate=True))
        self.assertEqual({"A": "value"}, store.read_values())
        self.assertEqual(2, store.current_revision())

    def test_snapshot_pairs_selected_values_and_revision_across_concurrent_commits(self):
        store.write_values({"A": "version-1", "OTHER": "unrequested"}, activate=True)
        values, revision = config_facts.snapshot_with_commit_after_reads()
        self.assertEqual({"A": f"version-{revision}"}, values)
        self.assertGreater(store.current_revision(), revision)

    def test_policy_reports_revision_of_returned_limits_when_another_writer_commits(self):
        store.write_values({"GLOBAL_TASK_WORKERS": "7", "CONCURRENCY_POLICY_REVISION": "1"}, activate=True)
        values, revision, migration_required = config_facts.policy_with_commit_after_snapshot()
        self.assertEqual((7, 1, False), (values["GLOBAL_TASK_WORKERS"], revision, migration_required))
        self.assertEqual(2, store.current_revision())

    def test_selected_keys_preserve_values_and_ignore_missing_or_duplicate_keys(self):
        values = {"GLOBAL_TASK_WORKERS": "100", "REGISTRATION_PROTO2_WORKERS": "10", "OTHER": "中文\n配置"}
        store.write_values(values, activate=True)
        self.assertEqual(
            {"GLOBAL_TASK_WORKERS": "100", "REGISTRATION_PROTO2_WORKERS": "10"},
            store.read_values(keys=("REGISTRATION_PROTO2_WORKERS", "GLOBAL_TASK_WORKERS", "GLOBAL_TASK_WORKERS", "MISSING")),
        )
        self.assertEqual({}, store.read_values(keys=("MISSING",)))
        self.assertEqual(values, store.read_values())

    def test_selected_keys_do_not_read_or_decrypt_unrelated_corrupt_values(self):
        store.write_values({"GLOBAL_TASK_WORKERS": "100", "OTHER": "无关配置"}, activate=True)
        config_facts.corrupt_other_value()
        self.assertEqual({"GLOBAL_TASK_WORKERS": "100"}, store.read_values(keys=("GLOBAL_TASK_WORKERS",)))
        for keys in (None, ("OTHER",)):
            with self.subTest(keys=keys), self.assertRaises(store.RuntimeConfigStoreError) as raised:
                store.read_values(keys=keys)
            self.assertEqual("decryption_failed", raised.exception.code)

    def test_empty_key_selection_checks_activation_without_requiring_cipher(self):
        self.assertIsNone(store.read_values(keys=()))
        store.write_values({"A": "value"})
        with patch.object(store, "_cipher", side_effect=AssertionError("空键集合不应读取密钥")):
            self.assertIsNone(store.read_values(keys=()))
        store.write_values({}, activate=True)
        with patch.object(store, "_cipher", side_effect=AssertionError("空键集合不应读取密钥")):
            self.assertEqual(({}, 2), store.read_snapshot(keys=()))
            self.assertEqual({}, store.read_values(keys=()))

    def test_same_values_do_not_add_revision_or_history(self):
        store.write_values({"A": "one"}, activate=True)
        revision = store.current_revision()
        self.assertEqual([], store.write_values({"A": "one"}, activate=True))
        self.assertEqual(revision, store.current_revision())
        self.assertEqual(1, config_facts.history_count())

    def test_large_save_uses_collection_writes_for_values_and_history(self):
        store.write_values({}, activate=True)
        updates = {f"BULK_{index}": f"值-{index}" for index in range(501)}
        changed, writes = config_facts.write_large_with_count(updates)
        self.assertEqual(sorted(updates), changed)
        self.assertEqual(2, writes, "整份保存的 SQL 数量不应随配置键数量增长")
        self.assertEqual(updates, store.read_values())
        self.assertEqual(2, store.current_revision())

    def test_collection_write_failure_rolls_back_values_history_and_revision(self):
        store.write_values({"A": "original"}, activate=True)
        with self.assertRaisesRegex(RuntimeError, "集合写入故障"):
            config_facts.fail_collection_write()
        self.assertEqual({"A": "original"}, store.read_values())
        self.assertEqual(1, store.current_revision())
        self.assertEqual(1, config_facts.history_count())

    def test_missing_wrong_and_invalid_keys_fail_without_falling_back(self):
        store.write_values({"SECRET": "private-value"}, activate=True)
        for key, code in (("", "encryption_key_missing"), ("not-fernet", "encryption_key_invalid"), (Fernet.generate_key().decode(), "decryption_failed")):
            with self.subTest(code=code), patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": key}):
                self.assertTrue(store.is_active())
                self.assertEqual(1, store.current_revision())
                with self.assertRaises(store.RuntimeConfigStoreError) as raised:
                    store.read_values()
                self.assertEqual(code, raised.exception.code)
                self.assertNotIn("private-value", str(raised.exception))
                if key:
                    self.assertNotIn(key, str(raised.exception))
                with self.assertRaises(store.RuntimeConfigStoreError):
                    store.write_values({"OTHER": "new"})

    def test_activation_requires_key_even_for_empty_configuration(self):
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": ""}):
            with self.assertRaises(store.RuntimeConfigStoreError) as raised:
                store.write_values({}, activate=True)
        self.assertEqual("encryption_key_missing", raised.exception.code)
        self.assertFalse(store.is_active())

    def test_transaction_reads_uncommitted_candidate_and_rolls_back_all_changes(self):
        store.write_values({"A": "original"}, activate=True)
        before = store.current_revision()
        with self.assertRaisesRegex(ValueError, "候选配置校验失败"):
            with config_transactions.transaction() as conn:
                conn.write_values({"A": "candidate", "B": "new"})
                self.assertEqual({"A": "candidate", "B": "new"}, store.read_values())
                self.assertEqual({"A": "candidate"}, store.read_values(keys=("A",)))
                self.assertEqual({"B": "new"}, conn.read_values(keys=("B",)))
                with conn.nested() as nested:
                    self.assertIs(conn, nested)
                    self.assertEqual(before + 1, store.current_revision())
                raise ValueError("候选配置校验失败")
        self.assertEqual({"A": "original"}, store.read_values())
        self.assertEqual(before, store.current_revision())
        self.assertEqual(1, config_facts.history_count())

    def test_concurrent_partial_writes_keep_every_key_and_monotonic_revision(self):
        store.write_values({}, activate=True)
        with ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(lambda index: store.write_values({f"KEY_{index}": f"value-{index}"}), range(10)))
        self.assertEqual(10, sum(len(result) for result in results))
        self.assertEqual({f"KEY_{index}": f"value-{index}" for index in range(10)}, store.read_values())
        self.assertEqual(11, store.current_revision())

    def test_explicit_connection_does_not_commit_before_its_owner(self):
        store.write_values({"A": "original"}, activate=True)
        with self.assertRaisesRegex(ValueError, "撤销外部事务"):
            with config_transactions.external_transaction() as conn:
                conn.ensure_tables()
                conn.write_values({"A": "candidate"})
                self.assertEqual({"A": "candidate"}, conn.read_values())
                self.assertTrue(conn.is_active())
                self.assertEqual(2, conn.current_revision())
                raise ValueError("撤销外部事务")
        self.assertEqual({"A": "original"}, store.read_values())
        self.assertEqual(1, store.current_revision())

    def test_autocommit_connection_rejects_writes_before_any_ddl_and_allows_reads(self):
        empty_schema = temporary_schema_name("config_autocommit")
        self.addCleanup(drop_schema, empty_schema)
        with config_transactions.external_transaction(autocommit=True) as conn:
            with patch.dict(os.environ, {"TURB_DB_SCHEMA": empty_schema}):
                self.assertIsNone(conn.read_values())
                with self.assertRaises(store.RuntimeConfigStoreError) as raised:
                    conn.write_values({"A": "candidate"}, activate=True)
                self.assertEqual("transaction_required", raised.exception.code)
                with self.assertRaises(store.RuntimeConfigStoreError) as raised:
                    conn.ensure_tables()
                self.assertEqual("transaction_required", raised.exception.code)
            self.assertIsNone(conn.schema_presence(empty_schema))

        store.write_values({"A": "original"}, activate=True)
        with config_transactions.external_transaction(autocommit=True) as conn:
            self.assertEqual({"A": "original"}, conn.read_values())
            self.assertTrue(conn.is_active())
            self.assertEqual(1, conn.current_revision())
            with self.assertRaises(store.RuntimeConfigStoreError):
                conn.write_values({"A": "candidate", "B": "partial"})
        self.assertEqual({"A": "original"}, store.read_values())
        self.assertEqual(1, store.current_revision())

    def test_database_failure_is_reported_without_connection_details(self):
        with config_facts.unavailable_connection():
            with self.assertRaises(store.RuntimeConfigStoreError) as raised:
                store.read_values()
        self.assertEqual("database_unavailable", raised.exception.code)
        self.assertNotIn("private-connection-value", str(raised.exception))

    def test_invalid_input_is_rejected_before_partial_write(self):
        store.write_values({"A": "original"}, activate=True)
        with self.assertRaises(store.RuntimeConfigStoreError):
            store.write_values({"A": "candidate", "B": None})
        self.assertEqual({"A": "original"}, store.read_values())
