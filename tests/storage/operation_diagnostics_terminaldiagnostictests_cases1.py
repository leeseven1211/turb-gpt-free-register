from tests.storage_support import diagnostic_source_facts as sources

"""TerminalDiagnosticTests 的分组测试；原测试类保留收集身份和生命周期。"""

from tests.storage_support import operation_diagnostics_database_facts1
from tests.storage_support import operation_diagnostics_transaction_facts1


class TerminalDiagnosticTestsCases1:
    def test_finish_persists_diagnostic_with_actual_basis_and_replay_keeps_first_revision(self):
        baseline = self.finish(self.claim())
        self.assertIsNone(baseline["diagnostic"])
        self.assertEqual(baseline["diagnostic_revision"], 0)
        run_id = self.claim()
        self.assertIsNone(self.store.get_run(run_id)["diagnostic"])
        finished = self.finish(run_id, diagnostic=self.observation(run_id))
        stored = self.store.get_run(run_id)
        self.assertEqual(finished["diagnostic"], stored["diagnostic"])
        self.assertEqual(stored["diagnostic"]["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual(stored["diagnostic"]["actions"][0]["submission"], "not_submitted")
        self.assertEqual(stored["diagnostic"]["scope"]["run_id"], str(run_id))
        self.assertEqual(stored["diagnostic"]["scope"]["run_uuid"], stored["run_uuid"])
        self.assertEqual(stored["diagnostic"]["basis"]["execution_id"], f"execution-{run_id}")
        self.assertEqual(stored["diagnostic"]["basis"]["terminal_status"], stored["status"])
        self.assertEqual(stored["diagnostic"]["basis"]["completed_at"], stored["completed_at"])
        self.assertRegex(stored["diagnostic"]["basis"]["source_token"], r"^[0-9a-f]{32}$")
        self.assertEqual(stored["diagnostic_revision"], 1)
        self.assertIsNotNone(stored["diagnostic_updated_at"])
        for key in ("status", "error_code", "error_message"):
            self.assertEqual(stored[key], baseline[key])
        self.assertEqual(stored["result_summary"]["cause_code"], baseline["result_summary"]["cause_code"])
        replay = self.finish(run_id, diagnostic={"primary": {"reason_code": "internal.storage"}})
        self.assertEqual(replay["diagnostic_revision"], 1)
        self.assertEqual(replay["diagnostic_updated_at"], stored["diagnostic_updated_at"])
        self.assertEqual(replay["diagnostic"], stored["diagnostic"])

    def test_fence_and_outer_transaction_rollback_leave_no_diagnostic(self):
        run_id = self.claim()
        observation = self.observation(run_id)
        with self.assertRaises(PermissionError):
            self.store.finish_run(run_id, status="failed", execution_id="another-owner", diagnostic=observation)
        with self.assertRaisesRegex(RuntimeError, "测试回滚"):
            with (
                operation_diagnostics_transaction_facts1.fence_and_outer_transaction_rollback_leave_no_diagnostic_facts_2(
                    observation, run_id
                ) as revision
            ):
                self.assertEqual(revision, 1)
                raise RuntimeError("测试回滚")
        stored = self.store.get_run(run_id)
        self.assertEqual(stored["status"], "running")
        self.assertIsNone(stored["diagnostic"])
        self.assertEqual(stored["diagnostic_revision"], 0)

    def test_event_token_uses_only_owned_event_and_changes_when_message_changes(self):
        run_id = self.claim()
        event = self.store.append_runtime_event(
            run_id,
            stage="twofa",
            message="步骤失败",
            state="failed",
            detail={"reason_code": "internal.storage", "execution_id": f"execution-{run_id}"},
        )
        observation = {
            "primary": {
                "reason_code": "internal.storage",
                "evidence": {
                    "source": "structured",
                    "refs": [{"kind": "event", "event_id": str(event["id"]), "event_uuid": event["event_uuid"]}],
                },
            }
        }
        stored = self.finish(run_id, diagnostic=observation)["diagnostic"]
        (token,) = stored["basis"]["evidence_tokens"]
        self.assertRegex(token, rf"^{event['id']}:[0-9a-f]{{32}}$")
        primary_ref = stored["primary"]["evidence"]["refs"][0]
        self.assertEqual(primary_ref["event_uuid"], event["event_uuid"])
        observed_1, observed_2 = (
            operation_diagnostics_database_facts1.event_token_uses_only_owned_event_and_changes_when_message_changes_facts_4(
                event
            )
        )
        self.assertEqual(token, observed_1)
        self.assertNotEqual(token, observed_2)
        for wrong_uuid in (False, True):
            other = self.claim()
            ref = {
                "kind": "event",
                "event_id": str(event["id"]),
                "event_uuid": event["event_uuid"],
                "run_id": str(other),
            }
            if wrong_uuid:
                another_event = self.store.append_runtime_event(
                    other, stage="twofa", state="failed", message="别的事件", detail={"reason_code": "internal.storage"}
                )
                ref["event_id"] = str(another_event["id"])
            bad = self.finish(
                other,
                diagnostic={
                    "primary": {
                        "reason_code": "internal.storage",
                        "evidence": {"source": "structured", "refs": [ref]},
                    }
                },
            )["diagnostic"]
            self.assertNotEqual(bad["primary"]["reason_code"], "internal.storage")
            self.assertEqual(bad["basis"]["evidence_tokens"], [])

    def test_source_token_observes_legacy_source_before_projection_and_ignores_unrelated_summary(self):
        from core import account_task_store

        task_id = account_task_store.create_task(
            task_type="deactivation_mail", account_id=None, email="source@example.test", trigger="manual"
        )
        account_task_store.finish_task(task_id, status="failed", message="错误", result_summary={"cause_code": "first"})
        initial, same, changed, after_error = sources.legacy_source_token_progress(task_id)
        self.assertEqual(same, initial)
        self.assertNotEqual(changed, initial)
        self.assertNotEqual(after_error, changed)

    def test_native_basis_matches_joined_reader_across_timezones(self):
        run_id = self.claim()
        stored = self.finish(run_id, diagnostic=self.observation(run_id))
        for values in sources.native_joined_tokens(run_id):
            self.assertEqual(values["native"], stored["diagnostic"]["basis"]["source_token"])
            self.assertEqual(values["native"], values["joined"])

    def test_bad_secondary_event_does_not_discard_independent_run_result(self):
        run_id = self.claim()
        observation = self.observation(run_id)
        observation["primary"]["evidence"]["refs"].append(
            {
                "kind": "event",
                "event_id": "9223372036854775807",
                "run_id": str(run_id),
            }
        )
        diagnostic = self.finish(run_id, diagnostic=observation)["diagnostic"]
        self.assertEqual(diagnostic["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual([ref["kind"] for ref in diagnostic["primary"]["evidence"]["refs"]], ["run_result"])
        self.assertEqual(diagnostic["basis"]["evidence_tokens"], [])
