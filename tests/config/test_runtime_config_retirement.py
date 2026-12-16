"""运行配置退役的真实隔离 PostgreSQL 原子性与并发回归。"""
from tests.storage_support import runtime_config_retirement as facts
from tests.support_pg import PostgresTestCase


class RuntimeConfigRetirementTests(PostgresTestCase):
    def trial(self, **options):
        fixture = facts.Trial(**options)
        self.addCleanup(fixture.close)
        return fixture

    def test_retirement_preserves_old_cipher_and_records_encrypted_marker_once(self):
        fixture = self.trial()
        self.assertTrue(fixture.facade_same_function())
        result = fixture.ensure_no_initialization()
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"], {"changed": True, "retired_keys": sorted(facts.OLD_VALUES),
                                          "previous_revision": 1, "revision": 2})
        state = fixture.state()
        self.assertEqual(state["current_keys"], ["OTHER"])
        self.assertEqual(state["retirement_keys"], sorted(facts.OLD_VALUES))
        self.assertEqual(state["revision"], 2)
        self.assertTrue(state["active"])
        for key in ("history_old_cipher_preserved", "retirement_markers_valid", "retirement_marker_ciphertext",
                    "unrelated_unchanged", "original_history_unchanged"):
            self.assertTrue(state[key], key)
        before = state["raw_state_sha256"]
        repeated = fixture.retire(expected_revision=2, expected_values={})
        self.assertEqual(repeated["result"], {"changed": False, "retired_keys": [],
                                             "previous_revision": 2, "revision": 2})
        self.assertEqual(fixture.state()["raw_state_sha256"], before)

    def test_missing_retired_keys_is_idempotent_without_version_or_history_changes(self):
        fixture = self.trial(old_values={})
        result = fixture.retire(expected_values={})
        self.assertTrue(result["ok"])
        self.assertFalse(result["result"]["changed"])
        self.assertEqual(result["result"]["revision"], 1)
        self.assertTrue(fixture.state()["all_rows_unchanged"])

    def test_revision_or_exact_values_conflict_keeps_all_tables_unchanged(self):
        fixture = self.trial()
        cases = [({"expected_revision": 0}, "revision_conflict"),
                 ({"expected_values": {}}, "values_conflict"),
                 ({"expected_values": {**facts.OLD_VALUES, "OPENAI_PROTOCOL_VERSION": "v2"}}, "values_conflict")]
        for options, code in cases:
            with self.subTest(code=code):
                result = fixture.retire(**options)
                self.assertFalse(result["ok"])
                self.assertEqual(result["error_code"], code)
                self.assertTrue(fixture.state()["all_rows_unchanged"])

    def test_invalid_scope_and_revision_are_rejected_without_writes(self):
        fixture = self.trial()
        cases = [{"expected_revision": True}, {"expected_revision": -1},
                 {"expected_values": {"OTHER": "synthetic-unrelated-value"}},
                 {"expected_values": {"OPENAI_PROTOCOL_VERSION": False}}]
        for options in cases:
            with self.subTest(options=options):
                result = fixture.retire(**options)
                self.assertFalse(result["ok"])
                self.assertEqual(result["error_code"], "invalid_retirement_expectation")
                self.assertTrue(fixture.state()["all_rows_unchanged"])

    def test_wrong_key_does_not_delete_or_add_mixed_encryption(self):
        fixture = self.trial()
        result = fixture.wrong_key()
        self.assertFalse(result["ok"])
        self.assertEqual(result["error_code"], "decryption_failed")
        self.assertTrue(fixture.state()["all_rows_unchanged"])

    def test_failure_after_real_delete_rolls_back_history_values_and_meta(self):
        fixture = self.trial()
        result = fixture.failure_after_delete()
        self.assertFalse(result["ok"])
        self.assertEqual(result["error_code"], "synthetic_delete_failure")
        self.assertTrue(fixture.state()["all_rows_unchanged"])

    def test_unrelated_corrupt_cipher_is_neither_decrypted_nor_modified(self):
        fixture = self.trial()
        fixture.corrupt_unrelated()
        result = fixture.retire()
        self.assertTrue(result["ok"])
        state = fixture.state()
        self.assertTrue(state["unrelated_unchanged"])
        self.assertTrue(state["history_old_cipher_preserved"])
        self.assertTrue(state["retirement_markers_valid"])

    def test_normal_writer_commits_before_waiting_retirement_and_forces_cas_conflict(self):
        fixture = self.trial()
        outcome = fixture.contended_writer()
        self.assertTrue(outcome["waiter_observed"])
        self.assertTrue(outcome["second_blocked"])
        self.assertEqual(outcome["retirement"], {"ok": False, "error_code": "revision_conflict"})
        self.assertEqual(outcome["revision"], 2)
        self.assertEqual(outcome["retirement_history_count"], 0)
