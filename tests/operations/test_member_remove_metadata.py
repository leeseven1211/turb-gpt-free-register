"""母号移出成员的独立错误原因、阶段和历史汇总回归。"""
from copy import deepcopy

import pytest

from core.operations.diagnostics.adapters.aggregates import historical_observation
from core.operations.diagnostics.adapters.registry import DIAGNOSTIC_ADAPTERS
from core.operations.diagnostics.catalog import get_reason
from core.operations.error_labels import short_error_label
from core.operations.errors import classify_task_error
from core.operations.stages import flow_for


@pytest.mark.parametrize(("suffix", "label", "category"), [
    ("manager", "请先更换母号", "account_state"),
    ("permission_denied", "无移出权限", "authentication"),
    ("last_owner", "最后一位Owner", "account_state"),
    ("target_changed", "移出目标已变化", "workflow"),
    ("member_missing", "成员记录不存在", "account_state"),
    ("ineligible", "移出条件不符", "workflow"),
    ("members_incomplete", "成员名单不完整", "workflow"),
    ("unconfirmed", "移出结果待核验", "workflow"),
    ("receipt_missing", "移出回执缺失", "diagnostics"),
    ("rejected", "成员移出被拒", "remote_service"),
    ("rate_limited", "成员移出限流", "remote_service"),
    ("manager_changed", "移出期间母号变化", "workflow"),
    ("manager_unavailable", "管理母号不可用", "resource"),
    ("newer_evidence", "已有更新成员证据", "workflow"),
    ("invitation_active", "未决邀请仍占用", "workflow"),
    ("join_pending", "仍有待处理加入", "workflow"),
    ("in_progress", "成员移出进行中", "workflow"),
])
def test_remove_reason_keeps_independent_label_category_and_business_stage(suffix, label, category):
    code = "team_member_remove_" + suffix
    result = classify_task_error("", task_type="team_member_remove", stage="member_remove", error_code=code)
    assert result["code"] == code
    assert result["display_code"] == "TEAM-MEMBER-REMOVE-" + suffix.upper().replace("_", "-")
    assert result["stage"] == "member_remove"
    assert short_error_label(result) == label
    assert get_reason(code).category == category


def test_remove_uses_manager_authentication_flow_and_registered_diagnostic_domain():
    assert [step["id"] for step in flow_for("team_member_remove")] == [
        "manager_verify", "state_check", "member_remove", "persist", "result",
    ]
    assert DIAGNOSTIC_ADAPTERS["team_member_remove"].keywords["domain"] == "aggregates"


def test_historical_remove_summary_preserves_partial_items_without_treating_them_as_failures():
    summary = {"unique_count": 3, "success_count": 1, "partial_count": 1, "failed_count": 1,
               "reason_groups": [{"reason_code": "team_member_remove_permission_denied", "count": 1}]}
    before = deepcopy(summary)
    observation = historical_observation({"task_type": "team_member_remove", "result_summary": summary}, [])
    assert observation["aggregate"]["counts"] == {"succeeded": 1, "partial": 1, "failed": 1, "total": 3}
    assert observation["aggregate"]["reason_groups"][0]["reason_code"] == "team_member_remove_permission_denied"
    assert summary == before
    assert historical_observation({"task_type": "team_member_remove", "result_summary": {
        **summary, "partial_count": 2,
    }}, []) is None
