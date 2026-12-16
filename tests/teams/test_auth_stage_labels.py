"""Team 只读认证子阶段的中文展示回归。"""

import pytest

from core.operations.presentation import diagnostic_failure


@pytest.mark.parametrize(("stage", "label"), [
    ("cookie_session", "恢复登录会话"),
    ("token_probe", "核验凭据工作区权限"),
    ("cookie_token_probe", "核验会话工作区权限"),
    ("login_token_probe", "核验登录工作区权限"),
])
def test_team_auth_failure_projects_chinese_label_without_renaming_stage(stage, label):
    record = {"diagnostic_state": "ready", "diagnostic": {"primary": {
        "category": "transport", "reason_code": "team_auth_transport_timeout",
        "location": {"step_id": stage, "stage": stage, "operation": "team_auth"},
    }}}

    failure = diagnostic_failure(record)

    assert failure["label"] == label
    assert failure["stage"] == failure["step_id"] == stage
    assert failure["error_info"]["stage"] == stage
