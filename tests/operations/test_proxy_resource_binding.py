"""原始代理子租约的冻结、账户资源登记和清理回执。"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
from types import SimpleNamespace
import pytest
from core.accounts import operation_results
from core.operations.settlement_contracts import OperationSettlementPending
from tests.operations.support_proxy_resource_binding import (
    BindingContext,
    capture,
    expected_descriptor,
    only_obligation,
    pool_route,
    resource_recorder,
    offline_only,  # noqa: F401，pytest 自动夹具保护该模块的外部访问边界。
)


def test_capture_freezes_original_pool_child_identity_without_private_routing_data():
    route = pool_route()
    context = BindingContext()

    descriptor = capture(route, context)
    route.lease.lease_id = "replacement-child"
    route.lease.metadata["pool_resource_id"] = "replacement-pool-resource"
    route.lease.metadata["pool_anchor_id"] = "replacement-anchor"
    route.lease.acquired_at = datetime(2026, 11, 18, 9, 0, 0)
    context.run["run_uuid"] = "replacement-run"

    assert descriptor == expected_descriptor()
    assert "resource_uuid" not in descriptor
    assert "private-password" not in repr(descriptor)
    assert "192.0.2.1" not in repr(descriptor)
    assert "postgresql://" not in repr(descriptor)


@pytest.mark.parametrize("actor_scope", ["owner_process", "external"])
def test_capture_preserves_explicit_actor_scope(actor_scope):
    assert capture(pool_route(), BindingContext(), actor_scope=actor_scope) == expected_descriptor(
        actor_scope=actor_scope,
    )


@pytest.mark.parametrize("missing", [
    "lease_id", "pool_resource_id", "pool_anchor_id", "acquired_at", "expires_at",
])
def test_incomplete_marked_pool_child_cannot_silently_become_generic_cleanup(missing):
    route = pool_route()
    if missing in route.lease.metadata:
        route.lease.metadata.pop(missing)
    else:
        setattr(route.lease, missing, None)

    with pytest.raises(OperationSettlementPending):
        capture(route, BindingContext())


@pytest.mark.parametrize("lease", [
    None,
    SimpleNamespace(lease_id="legacy-persistent", metadata={"persistent_lease": True}),
])
def test_non_pool_route_does_not_create_a_proxy_child_binding(lease):
    route = SimpleNamespace(lease=lease, provider="synthetic")
    assert capture(route, BindingContext()) is None


@pytest.mark.parametrize("missing", ["domain", "ticket"])
def test_legacy_context_without_captured_authority_is_not_given_a_guessed_binding(missing):
    context = BindingContext()
    if missing == "domain":
        context.settlement_domain = None
        context._execution.settlement_domain = None
    else:
        context._execution.settlement_ticket = None

    assert capture(pool_route(), context) is None


@pytest.mark.parametrize("actor_scope", ["owner_process", "external"])
def test_account_producer_persists_the_same_snapshot_in_resource_and_obligation(
    monkeypatch, actor_scope,
):
    context = BindingContext()
    route = pool_route()
    resources = resource_recorder(monkeypatch, context)

    operation_results.own_account_route(
        context, route, purpose="plan-check", actor_scope=actor_scope,
    )
    route.lease.metadata["pool_anchor_id"] = "replacement-anchor"
    obligation = only_obligation(context)

    assert context.events == ["cleanup-owned", "resource-registered"]
    assert resources[0]["detail"]["proxy_pool_child"] == expected_descriptor(
        actor_scope=actor_scope,
    )
    assert obligation["payload"]["proxy_pool_child"] == resources[0]["detail"]["proxy_pool_child"]
    assert obligation["payload"]["resource_id"] == 901
    assert obligation["payload"]["resource_uuid"] == "original-operation-resource"


def test_account_producer_defaults_to_external_actor_scope(monkeypatch):
    context = BindingContext()
    resources = resource_recorder(monkeypatch, context)

    operation_results.own_account_route(context, pool_route(), purpose="plan-check")

    assert resources[0]["detail"]["proxy_pool_child"] == expected_descriptor()
    assert only_obligation(context)["payload"]["proxy_pool_child"] == expected_descriptor()


def test_account_capture_failure_retains_cleanup_ownership_without_registering_resource(monkeypatch):
    context = BindingContext()
    route = pool_route()
    route.lease.expires_at = None
    resources = resource_recorder(monkeypatch, context)

    with pytest.raises(OperationSettlementPending):
        operation_results.own_account_route(context, route, purpose="plan-check")

    assert context.events == ["cleanup-owned"]
    assert context.cleanups[0][0].route is route
    assert resources == []
    assert context.terminal_results == []
    assert context._settlement_obligations == {}


def test_provider_read_failure_retains_owned_route_for_cleanup(monkeypatch):
    class BrokenRoute:
        lease = None

        @property
        def provider(self):
            raise ValueError("读取供应商失败")

    context = BindingContext()
    route = BrokenRoute()
    resources = resource_recorder(monkeypatch, context)
    with pytest.raises(OperationSettlementPending):
        operation_results.own_account_route(context, route, purpose="test", actor_scope="owner_process")
    assert context.cleanups[0][0].route is route
    assert resources == []


def test_account_missing_child_attribute_is_rejected_after_cleanup_ownership(monkeypatch):
    context = BindingContext()
    route = pool_route()
    delattr(route.lease, "lease_id")
    resources = resource_recorder(monkeypatch, context)

    with pytest.raises(OperationSettlementPending):
        operation_results.own_account_route(context, route, purpose="plan-check")

    assert context.events == ["cleanup-owned"]
    assert context.cleanups[0][0].route is route
    assert resources == []


def test_account_non_pool_registration_keeps_existing_generic_obligation(monkeypatch):
    context = BindingContext()
    route = SimpleNamespace(lease=None, provider="request", release=lambda **kwargs: None)
    resources = resource_recorder(monkeypatch, context)

    operation_results.own_account_route(context, route, purpose="plan-check")

    assert "proxy_pool_child" not in resources[0]["detail"]
    assert "proxy_pool_child" not in only_obligation(context)["payload"]


def test_account_live_release_keeps_the_original_durable_binding(monkeypatch):
    context = BindingContext()
    resources = resource_recorder(monkeypatch, context)
    released = []
    monkeypatch.setattr(
        operation_results.operation_task_store,
        "release_resource",
        lambda resource_id, **kwargs: released.append((resource_id, deepcopy(kwargs))) or True,
    )
    cleanup = operation_results.own_account_route(context, pool_route(), purpose="plan-check")
    monkeypatch.setattr(cleanup, "_read_original", lambda **kwargs: {
        "lease_id": "original-child", "state": "released",
    })

    assert cleanup.release(reason="plan-check-completed") is True
    assert released == [(901, {"state": "released"})]
    assert resources[0]["detail"]["proxy_pool_child"] == expected_descriptor()
    assert only_obligation(context)["payload"]["proxy_pool_child"] == expected_descriptor()
