"""单项账号操作重跑只迁移新 Run 的刷新选择器。"""
from unittest.mock import patch

import pytest

from core.accounts.operation_coordinator import RUNTIME_SOURCE_SYSTEM
from core.operations import action_compatibility


@pytest.mark.parametrize("driver", ["protocol_v2", "protocol_v3", "rust", "browser_roxy"])
def test_runtime_retry_migrates_only_new_run_snapshot(driver):
    snapshot = {
        "at_refresh_driver": driver, "protocol_version": "v2",
        "auth_profile_mode": "account_stable", "refresh_at_country": "GB",
        "refresh_at_proxy_mode": "same_as_registration", "twofa_driver": "protocol",
    }
    task = {"id": 7, "last_run_id": 17, "account_id": 3, "source_system": RUNTIME_SOURCE_SYSTEM,
            "status": "failed", "task_type": "password_setup",
            "data": {"steps": ["password"], "config_snapshot": snapshot}}
    with (
        patch("core.bulk_operations.execution.retry_managed", return_value=None),
        patch.object(action_compatibility.task_gateway, "operation_is_deactivated", return_value=False),
        patch.object(action_compatibility.db, "get_account", return_value={"id": 3}),
        patch.object(action_compatibility.db, "account_is_deactivated", return_value=False),
        patch("core.runtime.capabilities.account_setup_unavailable", return_value=None),
        patch.object(action_compatibility.operation_task_store, "retry_runtime_task", return_value={"id": 18}) as retry,
        patch.object(action_compatibility.task_gateway, "notify_dispatch"),
    ):
        result = action_compatibility.retry_runtime_task(task)
    assert result["accepted"]
    data = retry.call_args.kwargs["data"]
    migrated = data["config_snapshot"]
    assert migrated["at_refresh_driver"] == ("protocol" if driver.startswith("protocol_") else driver)
    assert "protocol_version" not in migrated
    assert snapshot["protocol_version"] == "v2"
    for key in ("auth_profile_mode", "refresh_at_country", "refresh_at_proxy_mode", "twofa_driver"):
        assert migrated[key] == snapshot[key]
    if driver.startswith("protocol_"):
        assert data["refresh_protocol_migration"]["source_run_id"] == 17
