"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import uuid
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support import bulk_record_facts
from tests.storage_support import plan_check_preflight_policy_scenario
from tests.storage_support import plan_check_preflight_policy_facts as facts


class PlanCheckPreflightPolicyTestsPart2:
    def test_registration_state_type_and_normalized_email_ownership(self):
        ids, expected = [], []
        active_states = ("pending", "queued", "running", "stopping", "cancelling", "settling", "waiting", "debug_paused")
        for number, status in enumerate(active_states):
            account_id = self.account(f"job-{status}")
            # Alternate account ownership and normalized email-only ownership.
            self.job(account_id=account_id if number % 2 == 0 else None,
                     email="unrelated@example.test" if number % 2 == 0 else f" POLICY-JOB-{status.upper()}@EXAMPLE.TEST ",
                     status=status, job_type="registration" if number % 2 == 0 else "registration_resume")
            ids.append(account_id)
            expected.append(("waiting_account", "registration_in_progress", None))
        for label, status, job_type, disposition in (
            ("empty-type", "pending", "", "waiting_account"),
            ("null-type", "pending", None, "waiting_account"),
            ("terminal", "success", "registration", "ready"),
            ("unrelated-type", "running", "plan_check", "ready"),
        ):
            account_id = self.account(label)
            self.job(account_id=account_id, status=status, job_type=job_type)
            ids.append(account_id)
            expected.append((disposition, "registration_in_progress" if disposition == "waiting_account" else None, None))
        normalized = self.account("unicode-email", email="\u2003 POLICY-NORMALIZED@EXAMPLE.TEST\u00a0")
        self.job(email="policy-normalized@example.test", status="running")
        ids.append(normalized)
        expected.append(("waiting_account", "registration_in_progress", None))
        selected = self.selection(ids)
        self.freeze(selected)
        for target, wanted in zip(self.rows(selected)[1], expected, strict=True):
            receipt = target["match_evidence"]["preflight"]
            self.assertEqual(wanted, (receipt["status"], receipt["reason_code"], receipt["blocker_run_id"]))

    def test_deactivation_uses_all_original_fields_and_python_whitespace_rules(self):
        ids = [self.account(f"state-{key}", **{key: "\u2003\tDeAcTiVaTeD\u00a0\n"})
               for key in ("account_status", "codex_status", "codex_credential_state")]
        ids.append(self.account("whitespace-email", email="\u2003\t\n\u00a0"))
        # The derived boolean alone is not the domain predicate.
        projected_only = self.account("projection-only")
        plan_check_preflight_policy_scenario.deactivation_uses_all_original_fields_and_python_whitespace_rules_database_4(projected_only)
        ids.append(projected_only)
        selected = self.selection(ids)
        self.freeze(selected)
        checks = [row["match_evidence"]["preflight"] for row in self.rows(selected)[1]]
        self.assertEqual(["account_deactivated"] * 3 + ["account_email_missing", None],
                         [check["reason_code"] for check in checks])
        self.assertEqual(["not_executable"] * 4 + ["ready"], [check["status"] for check in checks])

    def test_saved_auto_refresh_false_and_default_true_do_not_read_live_config(self):
        account_id = self.account("saved-no-token", access_token="")
        with patch("core.bulk_operations.catalog.capture_settings", side_effect=AssertionError("live config read")):
            for snapshot, expected in (({"auto_refresh_at_enabled": False}, "not_executable"), ({}, "ready")):
                with self.subTest(snapshot=snapshot):
                    selected = self.selection([account_id], snapshot=snapshot)
                    self.freeze(selected)
                    parent, targets = self.rows(selected)
                    self.assertEqual(snapshot, parent["config_snapshot"])
                    self.assertEqual(expected, targets[0]["match_evidence"]["preflight"]["status"])

    def test_insert_or_selection_update_failure_rolls_back_all_freeze_facts(self):
        import psycopg

        ids = [self.account("rollback-one"), self.account("rollback-two")]
        for phase, table_name, event in (
            ("insert", "operation_selection_targets", "BEFORE INSERT"),
            ("summary", "operation_selections", "BEFORE UPDATE"),
        ):
            with self.subTest(phase=phase):
                selected = self.selection(ids)
                before = self.rows(selected)
                account_before = [bulk_record_facts.snapshot_account( account_id) for account_id in ids]
                with common.connect() as conn, conn.cursor() as cur:
                    cur.execute(f"""CREATE OR REPLACE FUNCTION {common.table('policy_freeze_reject')}()
                        RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
                        RAISE EXCEPTION 'synthetic freeze failure' USING ERRCODE='23514'; END $$""")
                    cur.execute(f"""CREATE TRIGGER policy_freeze_reject {event}
                        ON {common.table(table_name)} FOR EACH ROW
                        EXECUTE FUNCTION {common.table('policy_freeze_reject')}()""")
                try:
                    with self.assertRaises(psycopg.errors.CheckViolation):
                        self.freeze(selected)
                    self.assertEqual(before, self.rows(selected))
                    self.assertEqual(account_before, [bulk_record_facts.snapshot_account( account_id) for account_id in ids])
                finally:
                    with common.connect() as conn, conn.cursor() as cur:
                        cur.execute(f"DROP TRIGGER policy_freeze_reject ON {common.table(table_name)}")
                self.assertEqual("ready", self.freeze(selected)["state"])

    def test_stale_fence_cannot_freeze_and_successful_replay_preserves_evidence(self):
        selected = self.selection([self.account("fenced")])
        first = bulk.claim_work("selection", "policy-worker-one")[0]
        plan_check_preflight_policy_scenario.stale_fence_cannot_freeze_and_successful_replay_preserves_evidence_database_3(selected)
        second = bulk.claim_work("selection", "policy-worker-two")[0]
        before = self.rows(selected)
        with self.assertRaises(common.BulkError) as caught:
            self.freeze(selected, owner_id="policy-worker-one", fence=first["fence"])
        self.assertEqual("lease_lost", caught.exception.code)
        self.assertEqual(before, self.rows(selected))
        self.freeze(selected, owner_id="policy-worker-two", fence=second["fence"])
        frozen = self.rows(selected)
        self.freeze(selected)
        self.assertEqual(frozen, self.rows(selected))

    def test_frozen_policy_evidence_and_parent_foreign_key_remain_protected(self):
        import psycopg

        selected = self.selection([self.account("immutable")])
        self.freeze(selected)
        before = self.rows(selected)
        for mutation in ("baseline='{}'::jsonb", "match_evidence='{}'::jsonb", "target_id=999999"):
            with self.subTest(mutation=mutation):
                with self.assertRaises(psycopg.errors.CheckViolation):
                    with common.connect() as conn, conn.cursor() as cur:
                        cur.execute(f"UPDATE {common.table('operation_selection_targets')} SET {mutation} WHERE selection_id=%s",
                                    (selected["id"],))
                self.assertEqual(before, self.rows(selected))
        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            with common.connect() as conn, conn.cursor() as cur:
                cur.execute(f"DELETE FROM {common.table('operation_selections')} WHERE id=%s", (selected["id"],))
        self.assertEqual(before, self.rows(selected))

    def test_empty_query_is_ready_with_zero_summary_and_query_limit_keeps_order(self):
        ids = [self.account(f"query-{number}") for number in range(3)]
        for predicate, limit, expected in (("FALSE", 2, []), ("TRUE", 2, ids[::-1][:2])):
            with self.subTest(predicate=predicate):
                selected = bulk.create_selection(
                    request_key=uuid.uuid4().hex, source={"kind": "query", "query": {"limit": limit}},
                    operation_key="plan_check", config_revision="saved-policy-v1",
                    config_snapshot={"auto_refresh_at_enabled": False},
                )
                frozen = self.freeze(selected, where_sql=predicate)
                parent, targets = self.rows(selected)
                self.assertEqual("ready", frozen["state"])
                self.assertEqual(len(expected), frozen["target_count"])
                self.assertEqual({"ready": len(expected), "waiting_account": 0, "not_executable": 0}, frozen["preflight_summary"])
                self.assertEqual(expected, [target["target_id"] for target in targets])
                self.assertEqual(list(range(1, len(expected) + 1)), [target["ordinal"] for target in targets])
                self.assertEqual(parent["selected_at"], parent["preflight_at"])

    def test_over_capacity_rolls_back_targets_and_selection(self):
        # Missing IDs are valid frozen identities. No 100001 real accounts or
        # business operations are needed to exercise the write/rollback limit.
        selected = self.selection(list(range(1000000, 1100001)))
        before = self.rows(selected)
        with self.assertRaises(common.BulkError) as caught:
            self.freeze(selected)
        self.assertEqual("selection_capacity_exceeded", caught.exception.code)
        self.assertEqual(before, self.rows(selected))

    def test_eligibility_and_baseline_share_the_insert_statement_snapshot(self):
        account_id = self.account("statement-snapshot")
        selected = self.selection([account_id])
        # The INSERT trigger deliberately changes the source row after the
        # statement starts. A subsequent generic callback read would see it;
        # the opt-in policy receipt and baseline must use the earlier snapshot.
        # This is an in-transaction observation test, not concurrent-load proof.
        with facts.scope_1():
            facts.eligibility_and_baseline_share_the_insert_statement_snapshot_facts_4()
            facts.eligibility_and_baseline_share_the_insert_statement_snapshot_facts_5()
        try:
            self.freeze(selected)
            target = self.rows(selected)[1][0]
            self.assertEqual("ready", target["match_evidence"]["preflight"]["status"])
            self.assertTrue(target["baseline"]["has_access_token"])
            self.assertEqual("", bulk_record_facts.snapshot_account( account_id)["access_token"])
        finally:
            with common.connect() as conn, conn.cursor() as cur:
                cur.execute(f"DROP TRIGGER policy_source_change ON {common.table('operation_selection_targets')}")

    def test_current_and_historical_batch_sources_keep_scope_and_consumed_evidence(self):
        import psycopg

        ids = [self.account(f"source-{number}") for number in range(3)]
        original = self.selection(ids)
        self.freeze(original)
        with patch("core.bulk_operations.catalog.capture_settings", return_value={
            "config_revision": "saved-policy-v1", "effective_settings": {"auto_refresh_at_enabled": False},
        }):
            batch = bulk.create_batch(
                request_key=uuid.uuid4().hex, selection_id=original["id"], selection_revision=1,
                operation_key="plan_check", parameters={}, config_revision="saved-policy-v1", start_paused=True,
            )
        original_rows = self.rows(original)
        self.assertEqual("consumed", original_rows[0]["status"])
        middle_target = original_rows[1][1]["id"]
        retry = bulk.create_round(
            batch["id"], request_key=uuid.uuid4().hex, source={"view": "current"},
            selection={"kind": "targets", "target_ids": [middle_target]},
        )
        bulk.freeze_round(retry["id"])
        bulk_record_facts.update_account( ids[1], {"access_token": ""})
        for view, expected in (("current", ids), ("round", [ids[1]])):
            with self.subTest(view=view):
                source = {"kind": "batch_targets", "batch_id": batch["id"], "view": view,
                          "selection": {"kind": "all"}}
                if view == "round":
                    source["round_id"] = retry["id"]
                copied = bulk.create_selection(
                    request_key=uuid.uuid4().hex, source=source, operation_key="plan_check",
                    config_revision="saved-policy-v1", config_snapshot={"auto_refresh_at_enabled": False},
                )
                self.freeze(copied)
                parent, targets = self.rows(copied)
                self.assertIsNotNone(parent["basis_summary_revision"])
                self.assertEqual(expected, [target["target_id"] for target in targets])
                self.assertEqual(list(range(1, len(expected) + 1)), [target["ordinal"] for target in targets])
                for target in targets:
                    check = target["match_evidence"]["preflight"]
                    self.assertEqual(target["id"], check["target_id"])
                    self.assertEqual("not_executable" if target["target_id"] == ids[1] else "ready", check["status"])
        protected = self.rows(original)
        self.freeze(original)
        self.assertEqual(protected, self.rows(original))
        with self.assertRaises(psycopg.errors.CheckViolation):
            with common.connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {common.table('operation_selection_targets')} SET match_evidence='{{}}'::jsonb WHERE id=%s",
                            (middle_target,))
        self.assertEqual(protected, self.rows(original))
