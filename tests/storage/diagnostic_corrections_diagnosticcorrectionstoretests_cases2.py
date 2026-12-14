"""DiagnosticCorrectionStoreTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations
from tests.storage_support import diagnostic_source_facts as sources
from copy import deepcopy
from core.storage.operations import store
from tests.storage_support import diagnostic_corrections_scenario
from tests.storage_support import diagnostic_corrections_database_facts1
from tests.storage_support import diagnostic_corrections_transaction_facts1
from tests.storage_support import diagnostic_corrections_diagnosticcorrectionstoretests_cases2_transaction_facts1


class DiagnosticCorrectionStoreTestsCases2:
    def test_pending_preview_bulk_correction_and_bulk_undo_keep_original_facts(self):
        from core.operations import diagnostic_maintenance as maintenance

        run_id = self.seed()
        before = store.get_run(run_id)
        original_events = diagnostic_corrections_transaction_facts1.pending_preview_bulk_correction_and_bulk_undo_keep_original_facts_facts_6(
            run_id
        )
        preview = maintenance.preview_diagnostics([str(run_id)], batch_key="pending-batch")
        self.assertEqual(preview["classifications"], {"certain": 1})
        self.assertEqual(self.execute_manifest(preview["manifest"], "pending-batch").summary["updated_count"], 1)
        after = store.get_run(run_id)
        self.assertEqual(after["diagnostic"]["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual(maintenance.preview_diagnostics([str(run_id)])["manifest"]["entries"], [])
        audit_id = diagnostic_corrections_database_facts1.pending_preview_bulk_correction_and_bulk_undo_keep_original_facts_facts_5(
            run_id
        )
        undo = maintenance.preview_undo([audit_id], batch_key="pending-undo")
        self.assertEqual(undo["eligible_count"], 1)
        self.assertEqual(self.execute_manifest(undo["manifest"], "pending-undo").summary["updated_count"], 1)
        restored = store.get_run(run_id)
        self.assertIsNone(restored["diagnostic"])
        self.assertEqual(restored["diagnostic_revision"], 2)
        observed_1 = diagnostic_corrections_scenario.pending_preview_bulk_correction_and_bulk_undo_keep_original_facts_database_18(
            original_events, run_id
        )
        self.assertEqual(original_events, observed_1)
        for field in before:
            if field not in {"diagnostic", "diagnostic_revision", "diagnostic_updated_at"}:
                self.assertEqual(before[field], restored[field], field)

    def test_retraction_class_and_new_failure_event_prevent_stale_manifest_apply(self):
        from core.operations import diagnostic_maintenance as maintenance

        run_id = self.seed()
        run = store.get_run(run_id)
        diagnostic_corrections_database_facts1.retraction_class_and_new_failure_event_prevent_stale_manifest_apply_facts_6(
            run, run_id
        )
        preview = maintenance.preview_diagnostics([str(run_id)], batch_key="retract-batch")
        self.assertEqual(preview["classifications"], {"retract_location": 1})
        diagnostic = preview["manifest"]["entries"][0]["proposal"]["after_diagnostic"]
        self.assertIsNone(diagnostic["primary"]["location"])
        self.assertEqual(diagnostic["primary"]["resolution"], "missing")
        diagnostic_corrections_scenario.retraction_class_and_new_failure_event_prevent_stale_manifest_apply_database_10(
            run, run_id
        )
        result = self.execute_manifest(preview["manifest"], "retract-batch")
        self.assertEqual(result.summary["skipped_count"], 1)
        self.assertIsNone(store.get_run(run_id)["diagnostic"])

    def test_rule_source_projection_ignores_unrelated_fields_and_has_no_empty_shape_change(self):
        cases = [
            ({}, {}),
            ({"irrelevant": "fixture", "token": "fixture"}, {}),
            (
                {"step_results": {"twofa": {"secret": "fixture", "mutation_submitted": False}}},
                {"step_results": {"twofa": {"mutation_submitted": False}}},
            ),
        ]
        actual_values = sources.historical_source_values([value for value, _expected in cases])
        for (value, expected), actual in zip(cases, actual_values, strict=True):
            with self.subTest(value=value):
                self.assertEqual(actual, expected)

    def test_undo_restores_exact_existing_diagnostic_and_outer_rollback_is_atomic(self):
        run_id = self.seed(diagnostic={"primary": {"reason_code": "task_failure_diagnostics_missing"}})
        original = deepcopy(store.get_run(run_id)["diagnostic"])
        applied = self.apply(self.proposal(run_id), "correction-existing")
        changed = deepcopy(store.get_run(run_id))
        with self.assertRaisesRegex(RuntimeError, "回滚撤销"):
            diagnostic_corrections_diagnosticcorrectionstoretests_cases2_transaction_facts1.undo_restores_exact_existing_diagnostic_and_outer_rollback_is_atomic_facts_1(
                applied, run_id
            )
        self.assertEqual(store.get_run(run_id), changed)
        undone = diagnostic_corrections_transaction_facts1.undo_restores_exact_existing_diagnostic_and_outer_rollback_is_atomic_facts_7(
            applied, run_id
        )
        self.assertEqual(undone["revision"], 3)
        self.assertEqual(store.get_run(run_id)["diagnostic"], original)
