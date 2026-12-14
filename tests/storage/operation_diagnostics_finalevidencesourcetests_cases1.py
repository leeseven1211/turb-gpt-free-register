"""FinalEvidenceSourceTests 的分组测试；原测试类保留收集身份和生命周期。"""


class FinalEvidenceSourceTestsCases1:
    def test_only_events_retained_by_normalization_support_failure_event_sources(self):
        from unittest.mock import Mock
        from tests.storage_support.storage_sql_observations import prepare_diagnostic

        run = {
            "id": 15,
            "task_id": 13,
            "run_uuid": "run-15",
            "execution_id": "exec-15",
            "source_system": "native_operations",
            "status": "failed",
            "completed_at": None,
        }
        event_ref = {"kind": "event", "event_id": "17", "event_uuid": "event-17", "run_id": "15"}
        result_ref = {"kind": "run_result", "run_id": "15", "execution_id": "exec-15"}
        token = "17:" + "a" * 32

        for state, primary_source, secondary_source in (
            ("success", "failure_event", "legacy_event"),
            ("success", "legacy_event", "failure_event"),
            ("failed", "failure_event", "legacy_event"),
        ):
            with self.subTest(state=state, primary_source=primary_source):
                cursor = Mock()
                cursor.fetchone.return_value = {
                    "token": "b" * 32,
                    "task_type": "twofa_setup",
                    "attempt_id": None,
                    "summary": {},
                    "error_message": None,
                }
                cursor.fetchall.return_value = [
                    {
                        "id": 17,
                        "task_id": 13,
                        "run_id": 15,
                        "event_uuid": "event-17",
                        "stage": "network",
                        "event_type": f"stage.{state}",
                        "error_code": None,
                        "message": "已记录步骤结果",
                        "detail": {"execution_id": "exec-15"},
                        "token": token,
                    }
                ]
                observation = {
                    "primary": {
                        "reason_code": "internal.storage",
                        "evidence": {"source": primary_source, "refs": [event_ref, result_ref]},
                    },
                    "issues": [
                        {
                            "reason_code": "twofa_prior_activation_unconfirmed",
                            "evidence": {"source": secondary_source, "refs": [event_ref, result_ref]},
                        }
                    ],
                }
                diagnostic = prepare_diagnostic(cursor, run=run, observation=observation, legacy={})
                for issue, code, source in (
                    (diagnostic["primary"], "internal.storage", primary_source),
                    (diagnostic["issues"][0], "twofa_prior_activation_unconfirmed", secondary_source),
                ):
                    self.assertEqual(issue["reason_code"], code)
                    refs = [ref["kind"] for ref in issue["evidence"]["refs"]]
                    self.assertEqual(refs, ["run_result"] if state == "success" else ["event", "run_result"])
                    self.assertEqual(issue["evidence"]["source"], "structured" if state == "success" else source)
                self.assertEqual(diagnostic["origin"], "structured")
                self.assertEqual(diagnostic["basis"]["evidence_tokens"], [] if state == "success" else [token])
