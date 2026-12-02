"""批量摘要的省略统计及受控明细导航。"""
import pytest

from core.operations.diagnostics import DiagnosticValidationError, validate_observation


def test_truncated_aggregate_accepts_structured_detail_location():
    observation = {"aggregate": {"counts": {"failed": 23, "partial": 2}, "omitted_group_count": 2,
                                "omitted_failed_count": 3,
                                "detail_ref": {"kind": "bulk_items", "command_id": "4",
                                               "run_id": "2", "task_id": "1"}}}
    assert validate_observation(observation) == observation


@pytest.mark.parametrize("ref", [
    {"kind": "bulk_items", "run_id": "2", "task_id": "1"},
    {"kind": "child_runs", "run_id": "2", "task_id": "1", "team_id": "3"},
    {"kind": "task_results", "run_id": "2", "task_id": "1", "command_id": "5"},
    {"kind": "child_runs", "run_id": "0", "task_id": "1"},
    {"kind": "child_runs", "run_id": "2", "task_id": "1", "endpoint": "example.test"},
])
def test_detail_location_rejects_incomplete_or_foreign_keys(ref):
    with pytest.raises(DiagnosticValidationError):
        validate_observation({"aggregate": {"detail_ref": ref}})
