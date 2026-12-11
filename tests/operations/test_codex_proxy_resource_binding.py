"""Codex 对已领取子租约的清理归属和持久资源关联。"""
from __future__ import annotations
import logging
import pytest
from core.codex import operation_service as oauth
from core.operations.settlement_contracts import OperationSettlementPending
from tests.operations.support_proxy_resource_binding import (
    BindingContext,
    expected_descriptor,
    only_obligation,
    pool_route,
    resource_recorder,
    offline_only,  # noqa: F401，pytest 自动夹具保护该模块的外部访问边界。
)


def prepare_codex_producer(monkeypatch, context, route):
    monkeypatch.setattr(oauth.operation_task_store, "get_run", lambda run_id: context.run)
    monkeypatch.setattr(oauth.operation_task_store, "is_run_cancel_requested", lambda *args: False)
    monkeypatch.setattr(oauth.operation_task_store, "append_runtime_event", lambda *args, **kwargs: {})
    monkeypatch.setattr(oauth.operation_task_store, "record_remote_intent", lambda *args, **kwargs: {})
    monkeypatch.setattr(oauth, "_deployment_unavailable", lambda snapshot: None)
    monkeypatch.setattr(oauth, "_feature_ready", lambda snapshot: (True, ""))
    monkeypatch.setattr(oauth.db, "get_account", lambda key: {"id": key, "email": context.run["email_snapshot"]})
    monkeypatch.setattr("core.codex.workspace_target.get_account_memberships", lambda _ids: {})
    monkeypatch.setattr("core.codex.workspace_target.accounts.get_account_chatgpt_session", lambda _id: None)
    monkeypatch.setattr(oauth.db, "update_account_codex_operation_state", lambda *args, **kwargs: True)
    monkeypatch.setattr(oauth.task_run_log, "TaskRunLogHandler", lambda *args, **kwargs: logging.NullHandler())
    monkeypatch.setattr(oauth.task_run_log, "set_current_stage", lambda *args, **kwargs: None)
    monkeypatch.setattr("core.operations.concurrency.set_execution_state", lambda *args, **kwargs: None)
    monkeypatch.setattr("core.proxy.account_routes.acquire_account_proxy", lambda **kwargs: route)
    monkeypatch.setattr(oauth._RouteCleanup, "release", lambda self, **kwargs: True)

    def stop_at_oauth(*args, **kwargs):
        context.events.append("oauth-dispatched")
        raise OperationSettlementPending("synthetic stop after producer boundary")

    monkeypatch.setattr("core.codex.oauth.run_codex_oauth", stop_at_oauth)


@pytest.mark.parametrize(("driver", "actor_scope"), [
    ("protocol", "owner_process"),
    ("protocol_v2", "owner_process"),
    ("protocol_current", "owner_process"),
    ("protocol_direct", "owner_process"),
    ("roxy", "external"),
    ("protocol_future", "external"),
])
def test_codex_producer_captures_actor_scope_before_oauth_dispatch(monkeypatch, driver, actor_scope):
    context = BindingContext(driver=driver)
    route = pool_route()
    resources = resource_recorder(monkeypatch, context, store=oauth.operation_task_store)
    prepare_codex_producer(monkeypatch, context, route)

    with pytest.raises(OperationSettlementPending, match="synthetic stop"):
        oauth._execute_claimed_run_with_context(43, context._execution, context)

    assert context.events == ["cleanup-owned", "resource-registered", "oauth-dispatched"]
    assert resources[0]["detail"]["proxy_pool_child"] == expected_descriptor(actor_scope=actor_scope)
    assert only_obligation(context)["payload"]["proxy_pool_child"] == expected_descriptor(
        actor_scope=actor_scope,
    )
    assert only_obligation(context)["payload"]["external_id"] == resources[0]["external_id"]


def test_codex_missing_child_attribute_is_rejected_after_cleanup_ownership(monkeypatch):
    context = BindingContext()
    route = pool_route()
    delattr(route.lease, "lease_id")
    resources = resource_recorder(monkeypatch, context, store=oauth.operation_task_store)
    prepare_codex_producer(monkeypatch, context, route)

    with pytest.raises(OperationSettlementPending, match="proxy_pool_child_descriptor_invalid"):
        oauth._execute_claimed_run_with_context(43, context._execution, context)

    assert context.events == ["cleanup-owned"]
    assert context.cleanups[0][0].route is route
    assert resources == []
    assert context.terminal_results == []
