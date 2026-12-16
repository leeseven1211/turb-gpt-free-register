"""旧任务的认证配置只读兼容，重跑不覆盖已冻结选择。"""
from unittest.mock import patch

import pytest

from core.accounts.liveness import service
from core.operations import task_center_retry


@pytest.mark.parametrize("driver", ["protocol_v2", "protocol_v3"])
@pytest.mark.parametrize("snapshot,live,stable", [
    (None, "account_stable", True),
    (None, "current", False),
    ({}, "account_stable", False),
    ({"auth_profile_mode": "current"}, "account_stable", False),
    ({"auth_profile_mode": "account_stable"}, "current", True),
])
def test_frozen_mode_does_not_follow_runtime_changes(driver, snapshot, live, stable):
    before = None if snapshot is None else dict(snapshot)
    with (
        patch("config.account.ACCOUNT_AUTH_PROFILE_MODE", live),
        patch("core.storage.accounts.auth.ensure_account_protocol_identity") as lookup,
    ):
        selected = service._resolve_protocol_identity(7, driver, snapshot)
    if stable:
        lookup.assert_called_once_with(7)
        assert selected is lookup.return_value
    else:
        lookup.assert_not_called()
        assert selected is None
    assert snapshot == before


@pytest.mark.parametrize("invalid", [None, "", " ", False, 0, [], {}, "private-example"])
def test_invalid_explicit_mode_fails_without_disclosing_value(invalid, caplog):
    with (
        patch("core.storage.accounts.auth.ensure_account_protocol_identity") as lookup,
        pytest.raises(ValueError, match="^认证画像模式无效$"),
    ):
        service._resolve_protocol_identity(7, "protocol_v3", {"auth_profile_mode": invalid})
    lookup.assert_not_called()
    assert "private-example" not in caplog.text


def test_plan_retry_wave_keeps_each_profiles_frozen_mode():
    shared = {"plan_current": {"auth_profile_mode": "account_stable", "auto_refresh_at_enabled": True}}
    for frozen, expected in [
        ({"auth_profile_mode": "current"}, "current"),
        ({"auth_profile_mode": "account_stable"}, "account_stable"),
        ({}, "current"),
    ]:
        original = dict(frozen)
        task = {"runs": [{"data": {"config_snapshot": frozen}}]}
        updates, failure = task_center_retry._prepare(task, "plan", {}, {}, shared)
        assert failure is None
        assert updates["config_snapshot"]["auth_profile_mode"] == expected
        assert updates["config_snapshot"]["auto_refresh_at_enabled"] is True
        assert frozen == original
    assert shared["plan_current"]["auth_profile_mode"] == "account_stable"
