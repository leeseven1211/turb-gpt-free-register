"""领域先解析策略，再按内核绑定读取当前的兼容执行入口。"""
from unittest.mock import patch, sentinel

import pytest

from contracts.kernel_catalog import operation_binding
from core.kernels import registry


@pytest.mark.parametrize("driver,entrypoint", [
    ("roxy", "roxy_cli"),
    ("protocol_oss_2", "protocol_cli"),
])
def test_registration_resolves_selected_kernel_before_loading_runner(driver, entrypoint):
    from core.registration.registry import resolve_registration_runner

    with patch.object(registry, "resolve_operation_runner", return_value=sentinel.runner) as resolve:
        runner, cli_entrypoint = resolve_registration_runner(driver)
    assert runner is sentinel.runner
    assert cli_entrypoint == entrypoint
    resolve.assert_called_once_with(operation_binding("registration", driver))


@pytest.mark.parametrize("driver", ["protocol", "browser_roxy", "rust"])
def test_refresh_uses_resolved_canonical_driver_without_reinterpreting_configuration(driver):
    from core.accounts.liveness import service

    assert hasattr(service, "_refresh_execution_runner"), "缺少已解析刷新身份的执行入口"
    with patch.object(registry, "resolve_operation_runner", return_value=sentinel.runner) as resolve:
        assert service._refresh_execution_runner(driver) is sentinel.runner
    resolve.assert_called_once_with(operation_binding("refresh_at", driver))


@pytest.mark.parametrize("driver", ["legacy", "v1", "protocol_v2", "protocol_v3"])
def test_execution_binding_rejects_retired_driver_selectors(driver):
    from core.accounts.liveness import service

    with patch.object(registry, "resolve_operation_runner") as resolve:
        with pytest.raises((KeyError, ValueError)):
            service._refresh_execution_runner(driver)
    resolve.assert_not_called()
