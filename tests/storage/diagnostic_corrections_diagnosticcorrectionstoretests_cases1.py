"""DiagnosticCorrectionStoreTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations
from copy import deepcopy
from core.storage.operations import store
from tests.storage_support import diagnostic_corrections_scenario
from tests.storage_support import diagnostic_corrections_database_facts1
from tests.storage_support import diagnostic_corrections_transaction_facts1


class DiagnosticCorrectionStoreTestsCases1:
    def test_rule_input_change_conflicts_without_changing_applied_snapshot_on_read(self):
        for field, value in (
            ("mutation_submitted", True),
            ("message", "本次提交结果未确认"),
            ("remote_receipt_state", "confirmed"),
        ):
            with self.subTest(field=field):
                run_id = self.seed()
                proposal = self.proposal(run_id)
                diagnostic_corrections_database_facts1.rule_input_change_conflicts_without_changing_applied_snapshot_on_read_facts_1(
                    field, run_id, value
                )
                self.assertEqual(self.apply(proposal, f"changed-{field}")["status"], "skipped_conflict")
        run_id = self.seed()
        self.assertEqual(self.apply(self.proposal(run_id), "applied")["status"], "applied")
        run = store.get_run(run_id)
        self.assertEqual(store.get_task(run["task_id"])["diagnostic_state"], "ready")
        diagnostic_corrections_scenario.rule_input_change_conflicts_without_changing_applied_snapshot_on_read_database_6(
            run_id
        )
        current = store.get_task(run["task_id"])
        self.assertEqual(current["diagnostic_state"], "ready")
        for field in ("diagnostic", "diagnostic_revision"):
            self.assertEqual(current[field], run[field], field)
        persisted = store.get_run(run_id)
        for field in ("diagnostic", "diagnostic_revision", "diagnostic_updated_at"):
            self.assertEqual(persisted[field], run[field], field)

    def test_undo_adds_revision_and_preserves_every_original_business_field(self):
        run_id = self.seed()
        before = deepcopy(store.get_run(run_id))
        applied = self.apply(self.proposal(run_id), "correct")
        undone = diagnostic_corrections_transaction_facts1.undo_adds_revision_and_preserves_every_original_business_field_facts_3(
            applied, run_id
        )
        self.assertEqual((undone["status"], undone["revision"]), ("applied", 2))
        restored = store.get_run(run_id)
        self.assertIsNone(restored["diagnostic"])
        for field in before:
            if field not in {"diagnostic", "diagnostic_revision", "diagnostic_updated_at"}:
                self.assertEqual(before[field], restored[field], field)
        audits, replay = (
            diagnostic_corrections_scenario.undo_adds_revision_and_preserves_every_original_business_field_database_10(
                applied, run_id
            )
        )
        self.assertEqual(replay["status"], "replayed")
        self.assertEqual([(row["from_revision"], row["to_revision"]) for row in audits], [(0, 1), (1, 2)])
        self.assertEqual(str(audits[-1]["rule_context"]["target_audit_id"]), str(applied["audit_id"]))

    def test_undo_skips_after_later_revision_without_rewriting_events(self):
        run_id = self.seed(diagnostic={"primary": {"reason_code": "task_failure_diagnostics_missing"}})
        applied = self.apply(self.proposal(run_id), "first")
        replacement = (
            diagnostic_corrections_transaction_facts1.undo_skips_after_later_revision_without_rewriting_events_facts_4(
                run_id
            )
        )
        self.apply(replacement, "later")
        before = store.get_run(run_id)
        result, events, observed_1 = (
            diagnostic_corrections_scenario.undo_skips_after_later_revision_without_rewriting_events_database_8(
                applied, run_id
            )
        )
        self.assertEqual(events, observed_1)
        self.assertEqual(result["status"], "skipped_conflict")
        self.assertEqual(before, store.get_run(run_id))

    def test_undo_skips_original_snapshot_after_source_or_scope_changes(self):
        for changed in ("source", "scope"):
            with self.subTest(changed=changed):
                run_id = self.seed(diagnostic={"primary": {"reason_code": "task_failure_diagnostics_missing"}})
                applied = self.apply(self.proposal(run_id), f"correct-before-{changed}")
                observed_1, observed_2, observed_3, observed_4 = (
                    diagnostic_corrections_database_facts1.undo_skips_original_snapshot_after_source_or_scope_changes_facts_2(
                        applied, changed, run_id
                    )
                )
                self.assertEqual(observed_1, "skipped_conflict")
                self.assertEqual(observed_2, observed_3)
                self.assertEqual(observed_4, 1)

    def test_undo_skips_original_snapshot_when_its_evidence_changes(self):
        for timing in ("before_preview", "after_preview"):
            with self.subTest(timing=timing):
                run_id = self.seed()
                observed_1, observed_2, observed_3, observed_4, observed_5, observed_6 = (
                    diagnostic_corrections_database_facts1.undo_skips_original_snapshot_when_its_evidence_changes_facts_3(
                        run_id, timing
                    )
                )
                self.assertEqual(observed_1, 1)
                self.assertEqual(observed_2, "skipped_conflict")
                self.assertEqual(observed_3, observed_4)
                self.assertEqual(observed_5, 2)
                self.assertEqual(observed_6, 2)

    def test_preview_preserves_ready_independent_reason_instead_of_pending_correction(self):
        from core.operations import diagnostic_maintenance as maintenance

        for diagnostic in (
            {"primary": {"reason_code": "internal.storage"}},
            {
                "primary": {"reason_code": "task_failure_diagnostics_missing"},
                "actions": [
                    {
                        "operation": "mfa_activate",
                        "submission": "submitted",
                        "response": "received",
                        "business_result": "confirmed_success",
                        "local_result": "saved",
                    }
                ],
            },
        ):
            with self.subTest(diagnostic=diagnostic):
                run_id = self.seed(diagnostic=diagnostic)
                before = deepcopy(store.get_run(run_id))
                preview = maintenance.preview_diagnostics([str(run_id)])
                self.assertEqual(preview["coverage"]["ready"], 1)
                self.assertEqual(preview["manifest"]["entries"], [])
                self.assertEqual(store.get_run(run_id), before)

    def test_nested_pending_scope_and_relation_changes_conflict_before_apply(self):
        from tests.storage.test_diagnostic_corrections import MESSAGE
        from core.operations.diagnostics.correction_rules import propose_historical_correction

        for changes in ({"scope": {"execution_id": "another-execution"}}, {"relation": "historical"}):
            with self.subTest(changes=changes):
                run_id = self.seed()
                record = {
                    "mutation_submitted": False,
                    "message": MESSAGE,
                    "scope": {"execution_id": f"execution-{run_id}"},
                }
                summary = {"step_results": {"twofa": record}}
                diagnostic_corrections_transaction_facts1.nested_pending_scope_and_relation_changes_conflict_before_apply_facts_5(
                    run_id, summary
                )
                proposal = self.proposal(run_id)
                record.update(changes)
                current = diagnostic_corrections_database_facts1.nested_pending_scope_and_relation_changes_conflict_before_apply_facts_4(
                    run_id, summary
                )
                self.assertIsNone(propose_historical_correction(current, []))
                self.assertEqual(self.apply(proposal, f"nested-conflict-{run_id}")["status"], "skipped_conflict")
                self.assertIsNone(store.get_run(run_id)["diagnostic"])
