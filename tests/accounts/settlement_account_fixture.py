"""Offline regressions for account results crossing the settlement boundary."""
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core import operation_task_store
from core.operations import task_gateway


Pending = task_gateway.OperationSettlementPending


@pytest.fixture(autouse=True)
def offline_only(monkeypatch):
    from tests.storage_support import account_offline_hooks

    def forbidden(*args, **kwargs):
        raise AssertionError("offline adapter test attempted database access")

    monkeypatch.setattr(account_offline_hooks.postgres_target(), "connect", forbidden)
    monkeypatch.setattr(account_offline_hooks.postgres_target(), "connect_dedicated", forbidden)
    monkeypatch.setattr(operation_task_store, "register_resource", lambda *args, **kwargs: {
        "id": 901, "resource_uuid": "fixture-resource",
    })
    monkeypatch.setattr(operation_task_store, "release_resource", lambda *args, **kwargs: True)


def context(*, data=None):
    ctx = SimpleNamespace(
        account_id=41, task_id=42, run_id=43, email="settlement@example.test",
        task_type="account_setup_retry", source_system="webui_runtime",
        run={"data": dict(data or {}), "trigger": "manual", "log_file": ""},
        config_snapshot={}, execution_fence={"run_id": 43},
        finished=False, last_result=None, report=Mock(), release_lease=Mock(),
        checkpoint=Mock(), is_cancel_requested=Mock(return_value=False),
        lease=Mock(return_value=nullcontext()),
        remote_request_started=Mock(), remote_request_receipt=Mock(),
        add_settlement_obligation=Mock(), register_cleanup=Mock(),
    )
    ctx.finish = Mock(side_effect=Pending("terminal ACK unavailable"))
    return ctx
