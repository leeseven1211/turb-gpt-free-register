"""类型登记与历史适配边界；实际生产入口另以集成矩阵核验。"""
from copy import deepcopy
from unittest.mock import patch

import pytest

from core.operations.diagnostics.catalog import DIAGNOSTIC_ADAPTERS
from core.operations.diagnostics.normalize import normalize_diagnostic
from core.operations.stages import TASK_TEMPLATES


def test_every_template_has_an_explicit_historical_adapter():
    assert set(DIAGNOSTIC_ADAPTERS) == set(TASK_TEMPLATES)


def test_historical_dispatch_filters_foreign_execution_before_domain_adapter():
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"id": 31, "task_id": 17, "task_type": "plan_check", "status": "failed", "execution_id": "current"}
    evidence = [
        {"id": 1, "run_id": 31, "task_id": 17, "detail": {"execution_id": "current"}},
        {"id": 2, "run_id": 32, "task_id": 17},
        {"id": 3, "run_id": 31, "task_id": 18},
        {"id": 4, "run_id": 31, "task_id": 17, "detail": {"execution_id": "old"}},
        {"id": 5, "task_id": 17},
    ]
    before = deepcopy((run, evidence))
    with patch("core.operations.diagnostics.adapters.accounts_health.historical_observation", return_value={"primary": None}) as adapter:
        assert adapt_historical_diagnostic(run, evidence) == {"primary": None, "origin": "legacy_adapter"}
    assert adapter.call_args.args == (run, evidence[:1])
    assert (run, evidence) == before


@pytest.mark.parametrize("task_type", sorted(TASK_TEMPLATES))
def test_empty_failed_history_does_not_invent_a_failure_position(task_type):
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"id": 31, "run_id": 31, "task_id": 17, "task_type": task_type,
           "status": "failed", "result_summary": {}, "progress_stage": "network"}
    observation = adapt_historical_diagnostic(run, ())
    diagnostic = normalize_diagnostic(context=run, observation=observation, evidence=(), legacy=run)
    assert diagnostic["primary"]["resolution"] == "missing"
    assert diagnostic["primary"]["location"] is None
    assert not diagnostic["actions"]


def test_unknown_type_keeps_raw_code_for_the_normalizer():
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"id": 31, "run_id": 31, "task_id": 17, "task_type": "future_task",
           "status": "failed", "error_code": "future_specific_code"}
    assert adapt_historical_diagnostic(run, ()) is None
    diagnostic = normalize_diagnostic(context=run, observation=None, evidence=(), legacy=run)
    assert diagnostic["primary"]["reason_code"] == "future_specific_code"
    assert diagnostic["primary"]["resolution"] == "missing"


@pytest.mark.parametrize("submitted", [False, True])
def test_login_required_reset_type_keeps_actual_reset_mutation_in_history(submitted):
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"id": 31, "run_id": 31, "task_id": 17, "task_type": "password_reset_required", "status": "failed",
           "result_summary": {"stage": "password_reset", "error_code": "password_reset_request_unknown",
                              "mutation_submitted": submitted, "remote_receipt_state": "unknown"}}
    observation = adapt_historical_diagnostic(run)
    for _ in range(2):
        observation = normalize_diagnostic(context=run, observation=observation, evidence=[], legacy=run)
        assert [item["operation"] for item in observation["actions"]] == ["password_reset"]
        assert observation["actions"][0]["submission"] == ("submitted" if submitted else "not_submitted")
        assert observation["primary"]["reason_code"] == "password_reset_request_unknown"


@pytest.mark.parametrize("field,foreign", [
    ("task_id", 18), ("run_id", 32), ("attempt_id", 9),
    ("execution_id", "foreign"), ("run_uuid", "foreign-run"),
])
@pytest.mark.parametrize("layer", ["row", "detail", "scope"])
def test_historical_dispatch_rejects_every_conflicting_identity_layer(field, foreign, layer):
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"run_id": 31, "task_id": 17, "attempt_id": 8, "execution_id": "current",
           "run_uuid": "current-run", "task_type": "plan_check", "status": "failed"}
    event = {"id": 4, "run_id": 31, "task_id": 17, "detail": {"scope": {}}}
    target = event if layer == "row" else event["detail"] if layer == "detail" else event["detail"]["scope"]
    target[field] = foreign
    with patch("core.operations.diagnostics.adapters.accounts_health.historical_observation",
               return_value=None) as adapter:
        adapt_historical_diagnostic(run, [event])
    assert adapter.call_args.args[1] == []


def test_historical_dispatch_keeps_compatible_or_missing_optional_identity_without_filling_it():
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"run_id": 31, "task_id": 17, "attempt_id": 8, "execution_id": "current",
           "task_type": "plan_check", "status": "failed"}
    events = [{"id": 4, "run_id": 31, "detail": {"scope": {"attempt_id": "8"}}},
              {"id": 5, "run_id": 31, "detail": {}}]
    original = deepcopy(events)
    with patch("core.operations.diagnostics.adapters.accounts_health.historical_observation",
               return_value=None) as adapter:
        adapt_historical_diagnostic(run, events)
    assert adapter.call_args.args[1] == original
    assert events == original


def test_historical_dispatch_rejects_conflicting_declarations_when_run_identity_is_missing():
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"run_id": 31, "task_id": 17, "task_type": "plan_check", "status": "failed"}
    event = {"id": 4, "run_id": 31, "execution_id": "first",
             "detail": {"scope": {"execution_id": "second"}}}
    with patch("core.operations.diagnostics.adapters.accounts_health.historical_observation",
               return_value=None) as adapter:
        adapt_historical_diagnostic(run, [event])
    assert adapter.call_args.args[1] == []


@pytest.mark.parametrize("scope", [{"run_id": 32}, {"execution_id": "foreign"}, {"attempt_id": 9}])
def test_foreign_nested_scope_never_becomes_a_plan_failure_after_historical_dispatch(scope):
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"run_id": 31, "task_id": 17, "attempt_id": 8, "execution_id": "current",
           "task_type": "plan_check", "status": "failed", "result_summary": {}}
    event = {"id": 4, "run_id": 31, "task_id": 17, "attempt_id": 8, "execution_id": "current",
             "event_type": "promotion.query.recorded",
             "stage": "plan_check", "detail": {"scope": scope, "country": "PL", "ok": False,
                 "status": "failed", "http_status": 403, "error_code": "plan_http_forbidden"}}
    observation = adapt_historical_diagnostic(run, [event])
    diagnostic = normalize_diagnostic(context=run, observation=observation, evidence=[event], legacy=run)
    assert diagnostic["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert diagnostic["primary"]["location"] is None
    assert diagnostic["actions"] == []
