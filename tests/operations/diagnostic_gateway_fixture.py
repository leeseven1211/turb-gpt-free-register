"""诊断网关测试共用的离线保护、上下文与原始观察。"""
from unittest.mock import patch

import pytest

from core.operations import task_gateway as gateway
from core.storage import postgres


@pytest.fixture(autouse=True)
def offline_storage_guard():
    with patch.object(postgres, "connect", side_effect=AssertionError("纯测试不得连接数据库")), \
         patch.object(postgres, "database_url", side_effect=AssertionError("纯测试不得读取数据库配置")):
        yield


def observation():
    return {
        "actions": [{"operation": "mfa_activate", "submission": "not_submitted"}],
        "primary": {
            "kind": "error",
            "reason_code": "twofa_prior_activation_unconfirmed",
            "evidence": {"refs": [{"kind": "event", "event_id": "14"}]},
        },
    }


def context():
    return gateway.OperationHandlerContext({"id": 7, "task_id": 8}, execution_id="fixture-execution")
