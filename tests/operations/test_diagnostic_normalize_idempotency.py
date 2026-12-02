"""规范结果重新进入同一存储边界时，不重复追加同一条旧原因。"""
from core.operations.diagnostics import normalize_diagnostic


def test_canonical_result_revalidation_keeps_identical_secondary_cause_once():
    context = {"task_type": "twofa_setup", "task_id": 1, "run_id": 2, "run_uuid": "run-2",
               "execution_id": "execution-2", "status": "failed"}
    legacy = {"error_code": "account_action_request_unknown",
              "result_summary": {"cause_code": "account_action_request_unknown"}}
    first = normalize_diagnostic(context=context, observation={"primary": {"reason_code": "internal.storage"}},
                                 evidence=[], legacy=legacy)
    again = normalize_diagnostic(context=context, observation=first, evidence=[], legacy=legacy)
    assert first == again
    assert len(first["issues"]) == 1
