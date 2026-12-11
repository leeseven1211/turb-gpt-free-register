"""离线代理资源快照、清理归属和禁止外部 I/O 的夹具。"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
import importlib
from types import SimpleNamespace
import threading
import pytest
from core.accounts import operation_results
from core.operations import task_gateway
from core.operations.settlement_contracts import SettlementDomain


DOMAIN = SettlementDomain(
    "postgresql://synthetic/never-connect",
    "original_operations",
    "original_records",
    "original-domain",
)


class BindingContext:
    """Keep gateway obligation sealing real while replacing external storage."""

    add_settlement_obligation = task_gateway.OperationHandlerContext.add_settlement_obligation

    def __init__(self, *, driver="protocol"):
        self.task_id = 42
        self.run_id = 43
        self.execution_id = "original-execution"
        self.run = {
            "id": 43,
            "task_id": 42,
            "run_uuid": "original-run-uuid",
            "account_id": 41,
            "email_snapshot": "synthetic@example.test",
            "resource_family": "openai_interactive",
            "data": {"config_snapshot": {"oauth_driver": driver}},
        }
        self.settlement_domain = DOMAIN
        self._execution = SimpleNamespace(
            execution_id=self.execution_id,
            permit_id="original-permit",
            claimed_run=self.run,
            settlement_domain=DOMAIN,
            settlement_ticket={
                "version": 1,
                "domain_id": DOMAIN.domain_id,
                "ticket_id": "original-ticket",
                "permit_id": "original-permit",
                "task_id": self.task_id,
                "run_id": self.run_id,
                "run_uuid": "original-run-uuid",
                "execution_id": self.execution_id,
            },
        )
        self._transition_lock = threading.RLock()
        self._settlement_intent = None
        self._settlement_obligations = {}
        self.cleanups = []
        self.events = []
        self.terminal_results = []

    def register_cleanup(self, cleanup, *, key, blocking=True):
        self.events.append("cleanup-owned")
        self.cleanups.append((cleanup, key, blocking))
        return cleanup

    def acquire_lease(self, **kwargs):
        return SimpleNamespace(token="synthetic-account-lease", lost=False)

    def finish(self, **kwargs):
        self.terminal_results.append(deepcopy(kwargs))
        return kwargs


def pool_route():
    lease = SimpleNamespace(
        lease_id="original-child",
        provider="synthetic-provider",
        acquired_at=datetime(2026, 11, 18, 8, 30, 0),
        expires_at=datetime(2026, 11, 18, 8, 35, 0),
        state="pool_leased",
        metadata={
            "persistent_lease": True,
            "pool_resource_id": "original-pool-resource",
            "pool_anchor_id": "original-anchor",
            "allow_reuse": False,
            "operation_task_id": 42,
            "operation_run_id": 43,
            "account_id": 41,
        },
    )
    return SimpleNamespace(
        lease=lease,
        provider="synthetic-provider",
        mode="pool",
        region="ZZ",
        proxy_url="http://private-user:private-password@192.0.2.1:80",
        public_dict=lambda: {"network_route": "proxy"},
        release=lambda **kwargs: None,
    )


def expected_descriptor(*, actor_scope="external"):
    return {
        "version": 1,
        "domain_id": "original-domain",
        "task_id": 42,
        "run_id": 43,
        "run_uuid": "original-run-uuid",
        "execution_id": "original-execution",
        "provider": "synthetic-provider",
        "lease_id": "original-child",
        "pool_resource_id": "original-pool-resource",
        "pool_anchor_id": "original-anchor",
        "acquired_at": "2026-11-18T08:30:00",
        "expires_at": "2026-11-18T08:35:00",
        "actor_scope": actor_scope,
    }


def capture(route, context, **kwargs):
    try:
        module = importlib.import_module("core.operations.proxy_resources")
    except ModuleNotFoundError as exc:
        pytest.fail(f"exact proxy child capture is not implemented: {exc}")
    helper = getattr(module, "capture_proxy_pool_child", None)
    assert callable(helper), "exact proxy child capture is not implemented"
    return helper(route, context, **kwargs)


@pytest.fixture(autouse=True)
def offline_only(monkeypatch):
    from core.storage import postgres

    def forbidden(*args, **kwargs):
        raise AssertionError("offline proxy binding test attempted external I/O")

    monkeypatch.setattr(postgres, "connect", forbidden)
    monkeypatch.setattr(postgres, "connect_dedicated", forbidden)
    monkeypatch.setattr("requests.sessions.Session.request", forbidden)


def resource_recorder(monkeypatch, context, *, store=None):
    resources = []
    target = store or operation_results.operation_task_store

    def register(run_id, **kwargs):
        context.events.append("resource-registered")
        row = {
            "id": 901,
            "resource_uuid": "original-operation-resource",
            "run_id": run_id,
            **deepcopy(kwargs),
        }
        resources.append(row)
        return deepcopy(row)

    monkeypatch.setattr(target, "register_resource", register)
    return resources


def only_obligation(context):
    values = list(context._settlement_obligations.values())
    assert len(values) == 1
    assert values[0]["action_kind"] == "resource_release"
    assert values[0]["blocks_permit"] is True
    return values[0]
