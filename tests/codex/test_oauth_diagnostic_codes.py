"""新 OAuth 观察与受信历史原因的持久化边界。"""
import pytest

from core.operations.diagnostics import normalize_diagnostic
from core.operations.diagnostics.adapters import codex


@pytest.mark.parametrize("known", [None, "password_entry_navigation_failed"])
def test_historical_oauth_preserves_unknown_saved_code_alongside_known_cause(known):
    record = {"id": 83, "task_id": 82, "task_type": "codex_retry", "status": "failed",
              "result_summary": {"cause_code": "vendor_new_failure", "error_code": known}}
    observation = codex.historical_observation(record, ())
    diagnostic = normalize_diagnostic(context={**record, "run_id": 83}, observation=observation,
                                      evidence=(), legacy=record)
    problems = [diagnostic["primary"], *diagnostic["issues"]]
    assert any(item["reason_code"] == "vendor_new_failure" and item["resolution"] == "missing"
               for item in problems)
    if known:
        assert any(item["reason_code"] == known for item in problems)


def test_live_exception_redacts_unregistered_codes_without_losing_known_cause():
    observer = codex.OAuthObservation()
    error = RuntimeError("private-exception-message")
    error.code = "private-exception-code"
    error.diagnostic_code = "password_entry_navigation_failed"
    observer.failure(error)
    observation = observer.finish({}, status="failed")
    assert "private-exception" not in str(observation)
    assert observation["primary"]["reason_code"] == "password_entry_navigation_failed"
    assert [item["reason_code"] for item in observation["issues"]] == ["task_failure_diagnostics_missing"]


def test_live_gap_preserves_registered_missing_reason_and_alias():
    for driver_code in ("protocol_failure_evidence_missing", "SYS-DIAG-001"):
        observer = codex.OAuthObservation()
        observation = observer.finish({"cause_code": driver_code}, status="failed")
        wanted = "task_failure_diagnostics_missing" if driver_code == "SYS-DIAG-001" else driver_code
        assert any(item["reason_code"] == wanted for item in [observation["primary"], *observation["issues"]])
