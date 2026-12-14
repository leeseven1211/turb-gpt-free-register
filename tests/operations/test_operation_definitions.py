"""任务声明与实际额度、业务步骤及历史诊断归属的回归。"""
from unittest.mock import patch

import pytest

from core.operations import concurrency
from core.operations.diagnostics.adapters.registry import DIAGNOSTIC_ADAPTERS
from core.operations.stages import flow_for


@pytest.mark.parametrize(("task_type", "admission", "domain", "steps"), [
    ("sub2api_manual_upload", "sub2api_sync", "codex", ("preflight", "sub2api_sync", "result")),
    ("sentinel_maintenance_check", "maintenance_check", "registration", ("preflight", "sentinel_check", "result")),
])
def test_declared_owners_keep_existing_admission_and_display(task_type, admission, domain, steps):
    from contracts.operation_definitions import OPERATION_TYPES

    operation = OPERATION_TYPES[task_type]
    assert operation.admission_class == concurrency.resolve_admission_class(task_type).key == admission
    assert operation.diagnostic_domain == DIAGNOSTIC_ADAPTERS[task_type].keywords["domain"] == domain
    assert operation.step_template == task_type
    assert tuple(step["id"] for step in flow_for(operation.step_template)) == steps


@pytest.mark.parametrize(("task_type", "expected", "incorrect"), [
    ("c2a_session_reimport", "c2a_sync", "sub2api_sync"),
    ("team_member_leave", "account_setup_retry", "maintenance_check"),
    ("team_member_remove", "account_setup_retry", "maintenance_check"),
])
def test_first_dynamic_admission_alias_rejects_another_valid_class(task_type, expected, incorrect):
    with patch.dict(concurrency._ALIASES, clear=True):
        with pytest.raises(concurrency.ConcurrencyPolicyError) as caught:
            concurrency.resolve_admission_class(task_type)
        assert caught.value.code == "concurrency_policy_missing"

        with pytest.raises(concurrency.ConcurrencyPolicyError) as caught:
            concurrency.register_admission_alias(task_type, incorrect)
        assert caught.value.code == "concurrency_policy_invalid"
        assert task_type not in concurrency._ALIASES

        concurrency.register_admission_alias(task_type, expected)
        assert concurrency.resolve_admission_class(task_type).key == expected


def test_retired_tasks_have_no_operation_or_diagnostic_entry():
    from contracts.operation_definitions import OPERATION_TYPES
    from core.operations.stages import TASK_TEMPLATES

    retired = {"extract_link", "account_inspection", "account_inspection_batch", "account_inspection_item"}
    assert retired.isdisjoint(OPERATION_TYPES)
    assert retired.isdisjoint(DIAGNOSTIC_ADAPTERS)
    assert retired.isdisjoint(TASK_TEMPLATES)
