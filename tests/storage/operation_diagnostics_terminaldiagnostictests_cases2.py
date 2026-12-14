"""TerminalDiagnosticTests 的分组测试；原测试类保留收集身份和生命周期。"""

from tests.storage_support import operation_diagnostics_database_facts1


class TerminalDiagnosticTestsCases2:
    def test_legacy_error_info_execution_is_verified_and_changes_basis(self):
        run_id = self.claim()
        execution = f"execution-{run_id}"

        def finish_with(summary):
            return self.store.finish_run(
                run_id, status="failed", execution_id=execution, result_summary=summary, diagnostic={}
            )["diagnostic"]

        stored = finish_with({"error_info": {"cause_code": "internal.storage", "execution_id": "another-execution"}})
        self.assertEqual(stored["primary"]["reason_code"], "task_failure_diagnostics_missing")
        observed_1 = (
            operation_diagnostics_database_facts1.legacy_error_info_execution_is_verified_and_changes_basis_facts_5(
                run_id
            )
        )
        self.assertNotEqual(observed_1, stored["basis"]["source_token"])

    def test_summary_and_nested_error_info_keep_each_adapted_code(self):
        for nested in (False, True):
            for key in ("cause_code", "error_code", "cause_display_code", "code", "display_code"):
                with self.subTest(nested=nested, key=key):
                    run_id = self.claim()
                    summary = {key: "SYS-DB-001"}
                    if nested:
                        summary = {"error_info": {**summary, "execution_id": f"execution-{run_id}"}}
                    row = self.store.finish_run(
                        run_id,
                        status="failed",
                        execution_id=f"execution-{run_id}",
                        result_summary=summary,
                        diagnostic={},
                    )
                    self.assertEqual(row["diagnostic"]["primary"]["reason_code"], "internal.storage")

    def test_event_locators_cannot_hide_in_other_reference_kinds(self):
        for kind, existing in (("request", False), ("run_result", True)):
            with self.subTest(kind=kind, existing=existing):
                run_id = self.claim()
                event_id = "9223372036854775807"
                if existing:
                    event = self.store.append_runtime_event(run_id, stage="twofa", state="failed", message="本次失败")
                    event_id = str(event["id"])
                ref = {"kind": kind, "event_id": event_id, "event_uuid": "wrong-uuid", "run_id": str(run_id)}
                observation = {
                    "primary": {
                        "reason_code": "internal.storage",
                        "evidence": {"source": "failure_event", "refs": [ref]},
                    }
                }
                diagnostic = self.finish(run_id, diagnostic=observation)["diagnostic"]
                self.assertNotEqual(diagnostic["primary"]["reason_code"], "internal.storage")
                self.assertEqual(diagnostic["basis"]["evidence_tokens"], [])

    def test_event_source_requires_actual_event_and_preserves_independent_result(self):
        run_id = self.claim()
        observation = self.observation(run_id)
        observation["primary"]["evidence"].update(
            source="failure_event",
            refs=[{"kind": "run_result", "run_id": str(run_id)}],
        )
        diagnostic = self.finish(run_id, diagnostic=observation)["diagnostic"]
        self.assertEqual(diagnostic["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertNotEqual(diagnostic["primary"]["evidence"]["source"], "failure_event")

    def test_persisted_failure_source_follows_final_refs_after_success_event(self):
        run_id = self.claim()
        event = self.store.append_runtime_event(run_id, stage="network", state="success", message="网络阶段通过")
        observation = self.observation(run_id)
        evidence = observation["primary"]["evidence"]
        evidence["source"] = "legacy_event"
        evidence["refs"].append({"kind": "event", "event_id": str(event["id"]), "event_uuid": event["event_uuid"]})
        self.finish(run_id, diagnostic=observation)
        stored = self.store.get_run(run_id)["diagnostic"]
        self.assertEqual(stored["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual(stored["primary"]["evidence"]["source"], "structured")
        self.assertEqual([ref["kind"] for ref in stored["primary"]["evidence"]["refs"]], ["run_result"])
        self.assertEqual(stored["basis"]["evidence_tokens"], [])
