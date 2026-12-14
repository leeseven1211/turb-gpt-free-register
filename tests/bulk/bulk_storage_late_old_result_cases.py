"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import uuid
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common, store
from tests.storage_support import bulk_storage_scenario
from tests.storage_support import bulk_storage_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import bulk_storage_late_old_result_cases_scenario
from tests.storage_support import bulk_storage_late_old_result_cases_scenario_more
from tests.storage_support import bulk_storage_probes as probes


class BulkStorageTestsPart4:
    def test_late_old_result_does_not_overwrite_current_round_or_metrics(self):
        from core.bulk_operations.adapters import submit_chunk

        batch = self.batch(1)
        bulk.process_batch(batch["id"], submit_chunk)
        old = bulk.list_targets(batch["id"])["items"][0]
        summary = {
            "ok": True,
            "country_total_count": 1,
            "country_success_count": 1,
            "plan_check_countries": ["JP"],
            "current_plan_type": "free",
            "plus_promo_kind": "none",
        }
        bulk_storage_late_old_result_cases_scenario_more.late_old_result_does_not_overwrite_current_round_or_metrics_database_1(old, summary)
        bulk.project_pending()
        self.assertEqual(1, bulk.get_batch(batch["id"])["metrics"]["account.confirmed_no_offer"])
        new = bulk.create_round(
            batch["id"],
            request_key="explicit-requery",
            source={"view": "current"},
            selection={"kind": "targets", "target_ids": [old["id"]]},
        )
        bulk.freeze_round(new["id"])
        self.assertEqual(0, bulk.get_batch(batch["id"])["metrics"]["account.confirmed_no_offer"])
        bulk_storage_late_old_result_cases_scenario.late_old_result_does_not_overwrite_current_round_or_metrics_database_12(old)
        bulk.project_pending()
        detail = bulk.get_batch(batch["id"])
        self.assertEqual(1, detail["counts"]["pending_submit"])
        self.assertEqual(0, detail["metrics"]["account.confirmed_no_offer"])
        self.assertEqual(1, bulk.get_round(batch["id"], batch["round_id"])["counts"]["failed"])
        with facts.scope_1():
            observed_17 = facts.late_old_result_does_not_overwrite_current_round_or_metrics_facts_17()
            self.assertEqual(1, observed_17["total"])

    def test_control_lease_fences_old_worker_and_claim_checks_cancel(self):
        from core.bulk_operations.adapters import submit_chunk

        batch = self.batch(1)
        bulk.process_batch(batch["id"], submit_chunk)
        owned = bulk.list_targets(batch["id"])["items"][0]
        command = bulk.request_control(
            batch["id"], request_key="leased-cancel", action="cancel_not_started", expected_control_revision=1
        )
        one = bulk.claim_work("control", "old-worker")[0]
        bulk_storage_scenario.control_lease_fences_old_worker_and_claim_checks_cancel_database_7(command)
        two = bulk.claim_work("control", "new-worker")[0]
        with self.assertRaises(common.BulkError) as stale:
            bulk.settle_control(command["id"], owner_id="old-worker", fence=one["fence"])
        self.assertEqual("lease_lost", stale.exception.code)
        with self.assertRaises(common.BulkError) as cancelled:
            store.claim_run(owned["run_id"], execution_id="test-no-network", worker_pid=0)
        self.assertEqual("bulk_claim_cancelled", cancelled.exception.code)
        bulk.settle_control(command["id"], owner_id="new-worker", fence=two["fence"])
        bulk.project_pending()
        self.assertEqual(1, bulk.get_batch(batch["id"])["counts"]["cancelled"])

    def test_empty_and_failed_retry_preparation_leave_no_permanent_active_batch(self):
        batch = self.batch(1)
        command = bulk.request_control(
            batch["id"], request_key="end-before-empty", action="cancel_not_started", expected_control_revision=1
        )
        bulk.settle_control(command["id"])
        retry = bulk.create_round(
            batch["id"],
            request_key="empty-failures",
            source={"view": "current"},
            selection={"kind": "result_filter", "states": ["failed"]},
        )
        frozen = bulk.freeze_round(retry["id"])
        self.assertEqual(0, frozen["target_count"])
        self.assertEqual("ended", bulk.get_batch(batch["id"])["state"])
        failed = bulk.create_round(
            batch["id"], request_key="bad-preparation", source={"view": "current"}, selection={"kind": "all"}
        )
        self.assertTrue(bulk.fail_round(failed["id"], error_code="target_outside_batch"))
        self.assertEqual("failed", bulk.get_round(batch["id"], failed["id"])["state"])
        self.assertEqual("ended", bulk.get_batch(batch["id"])["state"])

    def test_expand_fairness_rotates_even_when_earlier_batch_has_no_room(self):
        first = self.batch(1)
        second = self.batch(1)
        self.assertEqual(first["id"], bulk.list_active_batches(limit=1)[0]["batch_id"])
        bulk.process_batch(first["id"], self.submitter)
        self.assertEqual(second["id"], bulk.list_active_batches(limit=1)[0]["batch_id"])

    def test_get_does_not_initialize_or_migrate_schema(self):
        batch = self.batch(1)
        lifecycle.reset_bulk_readiness()
        with patch("core.storage.operations.bulk_schema.init", side_effect=AssertionError("GET不能迁移")):
            self.assertEqual(batch["id"], bulk.get_batch(batch["id"])["id"])
            self.assertEqual(1, len(bulk.list_targets(batch["id"])["items"]))
            self.assertEqual(1, len(bulk.list_rounds(batch["id"])["items"]))
            self.assertEqual(batch["selection_id"], bulk.get_selection(batch["selection_id"])["id"])

    def test_frozen_members_reject_identity_mutation_and_relationship_mixup(self):
        import psycopg

        first = self.batch(1)
        second = self.batch(1)
        one = bulk.list_targets(first["id"])["items"][0]
        two = bulk.list_targets(second["id"])["items"][0]
        with self.assertRaises(psycopg.errors.CheckViolation):
            bulk_storage_late_old_result_cases_scenario_more.frozen_members_reject_identity_mutation_and_relationship_mixup_database_3(one)
        bulk.materialize_targets(first["id"])
        with self.assertRaises(psycopg.errors.CheckViolation):
            bulk_storage_late_old_result_cases_scenario_more.frozen_members_reject_identity_mutation_and_relationship_mixup_database_4(first, two)

    def test_statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members(self):
        import psycopg

        selected = self.selection(self.accounts(2))
        targets = bulk.get_selection(selected["id"])["targets"]
        with facts.scope_1():
            facts.statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_19()
            facts.statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_20()
            facts.statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_21()
        for _ in range(2):
            lifecycle.reset_bulk_readiness()
            lifecycle.initialize_bulk_store()
        with facts.scope_1():
            observed_23 = facts.statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_23()
            trigger = observed_23
        self.assertEqual(16, trigger["tgtype"])
        self.assertEqual("bulk_old_targets", trigger["tgoldtable"])
        self.assertEqual("bulk_new_targets", trigger["tgnewtable"])
        with self.assertRaises(psycopg.errors.CheckViolation):
            bulk_storage_late_old_result_cases_scenario_more.statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_database_5(selected)
        self.assertEqual([target["baseline"] for target in targets],
                         [target["baseline"] for target in bulk.get_selection(selected["id"])["targets"]])
        with self.assertRaises(psycopg.errors.CheckViolation):
            bulk_storage_late_old_result_cases_scenario_more.statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_database_6(targets)
        bulk_storage_scenario.statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_database_13(selected)

    def test_handoff_partial_does_not_close_before_dependency_registration(self):
        batch = self.batch(1)
        bulk.process_batch(batch["id"], self.submitter)
        row = bulk.list_targets(batch["id"])["items"][0]
        with probes.partial_handoff(row) as chain_state:
            self.assertNotEqual("closed", chain_state)

    def test_new_retry_uses_root_task_when_last_owned_run_is_a_child(self):
        batch = self.batch(1)
        bulk.process_batch(batch["id"], self.submitter)
        parent = bulk.list_targets(batch["id"])["items"][0]
        unique = uuid.uuid4().hex
        child_task = bulk_storage_scenario.new_retry_uses_root_task_when_last_owned_run_is_a_child_database_5(batch, parent, unique)
        bulk.project_pending()
        retry = bulk.create_round(
            batch["id"],
            request_key="root-not-child",
            source={"view": "current"},
            selection={"kind": "targets", "target_ids": [parent["id"]]},
        )
        bulk.freeze_round(retry["id"])
        bulk.materialize_targets(batch["id"])
        targets = bulk.prepare_targets(batch["id"])
        self.assertEqual(parent["task_id"], targets[0]["source_task_id"])
        self.assertNotEqual(child_task, targets[0]["source_task_id"])
