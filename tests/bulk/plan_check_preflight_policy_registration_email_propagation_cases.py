"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.storage.operations import bulk_common as common
from tests.storage_support import plan_check_preflight_policy_scenario
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class PlanCheckPreflightPolicyTestsPart3:
    def test_registration_email_propagation_stays_inside_each_5000_target_chunk(self):
        lifecycle.initialize_account_records()
        ids = plan_check_preflight_policy_scenario.registration_email_propagation_stays_inside_each_5000_target_chunk_database_2()
        # SQL BTRIM does not strip tabs: this job is fetched only through the
        # first account ID. Python normalization then occupies account 2 in
        # that same callback page, but must not leak into ordinal 5001.
        self.job(account_id=ids[0], email="\tshared@example.test\t")
        generic = self.selection(ids)
        chunk_sizes = []
        self.freeze_generic(generic, chunk_sizes=chunk_sizes)
        self.assertEqual([5000, 1], chunk_sizes)
        selected = self.selection(ids)
        self.freeze(selected)
        for selection in (generic, selected):
            parent, targets = self.rows(selection)
            self.assertEqual({"ready": 4999, "waiting_account": 2, "not_executable": 0}, parent["preflight_summary"])
            self.assertEqual(5001, parent["total_count"])
            self.assertEqual(ids, [target["target_id"] for target in targets])
            self.assertEqual(list(range(1, 5002)), [target["ordinal"] for target in targets])
            for index, target in enumerate(targets):
                check = target["match_evidence"]["preflight"]
                expected = ("waiting_account", "registration_in_progress", None) if index < 2 else ("ready", None, None)
                self.assertEqual(expected, (check["status"], check["reason_code"], check["blocker_run_id"]),
                                 f"ordinal={target['ordinal']}")
        self.assert_complete_facts_equal(generic, selected)

    def test_non_ascii_kelvin_fallback_matches_generic_complete_facts(self):
        from core.storage.operations import plan_preflight

        kelvin = self.account("kelvin", email="\u212aelvin@example.test")
        ready = self.account("kelvin-ready")
        busy = self.account("kelvin-run")
        no_token = self.account("kelvin-no-token", access_token="")
        blocker = self.active_run(busy)
        self.job(email="kelvin@example.test")
        ids = [kelvin, ready, busy, no_token]
        generic = self.selection(ids)
        self.freeze_generic(generic)
        generic_targets = self.rows(generic)[1]
        last_generic_id = max(target["id"] for target in generic_targets)
        selected = self.selection(ids)
        before_parent, before_targets = self.rows(selected)
        self.assertEqual([], before_targets)
        original_freeze = plan_preflight.freeze

        def observe_unsupported_attempt(cur, **kwargs):
            result = original_freeze(cur, **kwargs)
            self.assertIsNone(result)
            cur.execute(f"SELECT * FROM {common.table('operation_selections')} WHERE id=%s", (selected["id"],))
            self.assertEqual(before_parent, dict(cur.fetchone()))
            cur.execute(f"SELECT * FROM {common.table('operation_selection_targets')} WHERE selection_id=%s", (selected["id"],))
            self.assertEqual([], cur.fetchall())
            cur.execute(f"SELECT last_value FROM {common.table('operation_selection_targets_id_seq')}")
            self.assertEqual(last_generic_id, cur.fetchone()["last_value"])
            return result

        with patch.object(plan_preflight, "freeze", side_effect=observe_unsupported_attempt) as attempted, \
                patch.object(plan_preflight, "fallback_receipts", wraps=plan_preflight.fallback_receipts) as fallback:
            self.freeze(selected)
        attempted.assert_called_once()
        fallback.assert_called_once()
        target_ids = sorted(target["id"] for target in self.rows(selected)[1])
        self.assertEqual(list(range(last_generic_id + 1, last_generic_id + 5)), target_ids)
        expected = [("waiting_account", "registration_in_progress", None), ("ready", None, None),
                    ("waiting_account", "account_busy", blocker), ("not_executable", "access_token_missing", None)]
        for selection in (generic, selected):
            parent, targets = self.rows(selection)
            self.assertEqual({"ready": 1, "waiting_account": 2, "not_executable": 1}, parent["preflight_summary"])
            self.assertEqual(4, parent["total_count"])
            self.assertEqual(ids, [target["target_id"] for target in targets])
            for target, wanted in zip(targets, expected, strict=True):
                check = target["match_evidence"]["preflight"]
                self.assertEqual(wanted, (check["status"], check["reason_code"], check["blocker_run_id"]))
        self.assert_complete_facts_equal(generic, selected)

    def test_nested_null_and_non_mapping_config_match_generic_eligibility(self):
        # preflight_many selects config_snapshot when the key is present;
        # null/non-mapping nested values become {}, whose refresh default is true.
        cases = [
            ({"auto_refresh_at_enabled": True, "config_snapshot": {"auto_refresh_at_enabled": False}}, "not_executable"),
            ({"auto_refresh_at_enabled": False, "config_snapshot": {"auto_refresh_at_enabled": True}}, "ready"),
            ({"auto_refresh_at_enabled": False, "config_snapshot": None}, "ready"),
            ({"auto_refresh_at_enabled": False, "config_snapshot": []}, "ready"),
            ({"auto_refresh_at_enabled": False, "config_snapshot": ["invalid"]}, "ready"),
            ({"auto_refresh_at_enabled": False, "config_snapshot": "invalid"}, "ready"),
            ({"auto_refresh_at_enabled": False, "config_snapshot": False}, "ready"),
            ({"auto_refresh_at_enabled": False, "config_snapshot": 7}, "ready"),
        ]
        accounts = [self.account("nested-ascii", access_token=""),
                    self.account("nested-unicode", email="\u212aelvin-nested@example.test", access_token="")]
        for account_id in accounts:
            for snapshot, expected in cases:
                with self.subTest(account_id=account_id, snapshot=snapshot):
                    generic = self.selection([account_id], snapshot=snapshot)
                    self.freeze_generic(generic)
                    selected = self.selection([account_id], snapshot=snapshot)
                    self.freeze(selected)
                    for selection in (generic, selected):
                        parent, targets = self.rows(selection)
                        self.assertEqual(snapshot, parent["config_snapshot"])
                        self.assertEqual({"ready": int(expected == "ready"), "waiting_account": 0,
                                          "not_executable": int(expected == "not_executable")}, parent["preflight_summary"])
                        check = targets[0]["match_evidence"]["preflight"]
                        self.assertEqual((expected, "access_token_missing" if expected == "not_executable" else None, None),
                                         (check["status"], check["reason_code"], check["blocker_run_id"]))
                    self.assert_complete_facts_equal(generic, selected)
