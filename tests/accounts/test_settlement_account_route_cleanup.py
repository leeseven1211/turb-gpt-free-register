"""Offline regressions for account results crossing the settlement boundary."""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core import operation_task_store
from core.accounts import operation_results
from core.accounts.email_change import followup
from core.accounts.email_change import service as email_change
from core.accounts.plans import service as plans
from core.operations import task_gateway
from tests.accounts.settlement_account_fixture import context, offline_only as offline_only


def test_email_reauth_closes_both_original_and_replacement_protocol_sessions():
    from tests.accounts.test_email_change_reporting import EmailChangeReportingTests

    original = SimpleNamespace(session=SimpleNamespace(close=Mock()))
    replacement = SimpleNamespace(session=SimpleNamespace(close=Mock()))
    with EmailChangeReportingTests().scenario() as scenario:
        scenario.session_factory.return_value = original
        scenario.begin.return_value = email_change.BeginChangeResult(replacement, "fixture-at", 123.0, True)
        result = email_change._handle_email_change(scenario.context)
    assert result.status == "success"
    assert original.session.close.call_count == 1
    assert replacement.session.close.call_count == 1


def test_actor_cleanup_uses_captured_database_domain_after_environment_changes(monkeypatch):
    from core.operations.settlement_contracts import SettlementDomain
    from core.storage import postgres

    original = SettlementDomain("postgresql://synthetic/original", "original_operations", "original_records", "fixture")
    observed = []
    cleanup = email_change._EmailChangeCleanup()
    cleanup.domain = original
    cleanup.route = SimpleNamespace(release=lambda **kwargs: observed.append(
        (postgres.database_url(), postgres.schema_name()),
    ))
    monkeypatch.setenv("DATABASE_URL", "postgresql://synthetic/later")
    monkeypatch.setenv("TURB_DB_SCHEMA", "later_records")
    assert cleanup.release() is True
    assert observed == [("postgresql://synthetic/original", "original_records")]


def test_exact_route_cleanup_does_not_accept_swallowed_persistent_release_failure():
    from core.proxy.provider import ProxyLease
    from datetime import datetime

    lease = ProxyLease("original-proxy-lease", "synthetic", "", "synthetic:1", datetime.now(),
                       metadata={"persistent_lease": True})
    calls = []
    route = SimpleNamespace(
        lease=lease, provider="synthetic",
        release=lambda **kw: calls.append("provider-returned"),
    )
    helper = getattr(operation_results, "AccountRouteCleanup", None)
    assert helper is not None, "native account routes need an owned exact cleanup handle"
    cleanup = helper(route, run_id=43)
    class Cursor:
        def __init__(self):
            self.reads = iter([
                {"lease_id": "original-proxy-lease", "state": "leased"},
                {"lease_id": "original-proxy-lease", "state": "released"},
            ])
            self.rowcount = 1
            self.sql = []
        def execute(self, sql, params=()):
            self.sql.append((sql, params))
        def fetchone(self):
            return next(self.reads, None)
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
    cursor = Cursor()
    released_cursor = Cursor()
    released_cursor.reads = iter([{"lease_id": "original-proxy-lease", "state": "released"}])
    class Conn:
        def __init__(self, bound):
            self.bound = bound
        def cursor(self):
            return self.bound
        def commit(self):
            return None
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
    with patch("core.storage.postgres.connect", side_effect=[
        Conn(cursor), OSError("original release still unconfirmed"), Conn(released_cursor),
    ]):
        with pytest.raises(task_gateway.OperationSettlementPending):
            cleanup.release()
        assert cleanup.release_confirmed is False
        assert cleanup.release() is True
    assert calls == ["provider-returned"]


def test_route_is_owned_before_resource_registration_can_fail():
    ctx = context()
    route = SimpleNamespace(provider="synthetic", lease=None, release=Mock())
    attach = getattr(operation_results, "own_account_route", None)
    assert attach is not None, "native route acquisition needs immediate cleanup ownership"
    with patch.object(operation_task_store, "register_resource", side_effect=OSError("resource DB outage")):
        with pytest.raises(task_gateway.OperationResourceCleanupPending):
            attach(ctx, route, purpose="plan-check")
    assert ctx.register_cleanup.call_count == 1
    handle = ctx.register_cleanup.call_args.args[0]
    assert handle.route is route
    assert handle.release() is True


def test_plan_late_route_failure_retains_frozen_success_and_exact_handle():
    ctx = context()
    successes = []
    ctx.finish.side_effect = lambda **result: successes.append(result)
    route = SimpleNamespace(
        proxy_url="", provider="synthetic", lease=None, public_dict=lambda: {},
        release=Mock(side_effect=[OSError("pool commit unavailable"), None]),
    )
    with (
        patch.object(plans.db, "mark_account_plan_check_running", return_value=True),
        patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
        patch.object(plans, "_query_account_plan", return_value={"ok": True, "current_plan_type": "plus"}) as query,
        patch.object(plans.db, "update_account_plan_check", return_value=True) as writeback,
        patch.object(plans, "_log_plan_result"),
    ):
        with pytest.raises(task_gateway.OperationSettlementPending):
            plans._run_plan_check(
                account_id=41, email=ctx.email, access_token="fixture",
                trigger="manual", proxy=None, timezone_offset_min="-",
                task_id=42, operation_context=ctx, config_snapshot={},
            )
        assert [result["status"] for result in successes] == ["success"]
        assert query.call_count == writeback.call_count == 1
        assert ctx.register_cleanup.call_count == 1
        cleanup = ctx.register_cleanup.call_args.args[0]
        assert cleanup.route is route
        assert cleanup.release_confirmed is False
        assert cleanup.release() is True
        assert query.call_count == writeback.call_count == 1
    assert ctx.add_settlement_obligation.call_args.args == ("resource_release",)
    assert ctx.add_settlement_obligation.call_args.kwargs["blocks_permit"] is True


def test_email_actor_is_quiescent_while_original_proxy_cleanup_remains_owned():
    from tests.accounts.test_email_change_reporting import EmailChangeReportingTests
    from core.proxy.account_routes import AccountProxyRoute
    from core.proxy.provider import ProxyLease
    from datetime import datetime

    lease = ProxyLease("email-original", "1024proxy", "", "", datetime.now(),
                       metadata={"persistent_lease": True})
    route = AccountProxyRoute("", "1024proxy", "pool", lease=lease)
    with EmailChangeReportingTests().scenario() as scenario:
        scenario.proxy.return_value = route
        with (
            patch("core.storage.proxy.leases.release", side_effect=OSError("synthetic release unconfirmed")),
            patch.object(followup, "_enqueue_live_check_child", return_value={"accepted": False}),
        ):
            result = email_change._handle_email_change(scenario.context)
        assert result.status == "success"
        assert result.summary["actor_quiescent"] is True
        assert result.summary["cleanup_pending"] is True
        actor, proxy = [
            call.args[0] for call in scenario.context.register_cleanup.call_args_list
        ]
        assert actor.release_confirmed is True
        assert proxy.release_confirmed is False
        assert proxy.route is route


def test_midcountry_cleanup_stops_next_country_and_carries_observed_unpersisted_fact():
    import time
    from core.storage.accounts import plan_countries

    ctx = context()
    ctx.execution_fence = {"run_id": 43}
    progress = {
        "deadline_at": time.time() + 120, "wait_limit": 60, "max_attempts": 2,
        "countries": {
            country: {"pending": True, "http_attempts": 0, "wait_used": 0,
                      "retry_not_before": 0, "wait_slice_deadline_at": time.time() + 60,
                      "history": []}
            for country in ("US", "CA")
        },
    }
    actions = []

    def update(_account, country, _progress, *, action, **kwargs):
        actions.append((country, action))
        if action == "http_start":
            progress["countries"][country]["http_attempts"] += 1
        return [], progress

    route = SimpleNamespace(
        proxy_url="", provider="synthetic", lease=None,
        public_dict=lambda: {"proxy_region": "US"},
        release=Mock(side_effect=OSError("exact first route unavailable")),
    )
    with (
        patch.object(plans, "configured_workers", return_value=3),
        patch.object(plan_countries, "initialize_country_checks", return_value=([], progress)),
        patch.object(plan_countries, "update_country_progress", side_effect=update),
        patch("core.proxy.account_routes.acquire_account_proxy", return_value=route) as acquire,
        patch.object(plans, "check_account_plan", return_value={"ok": True, "http_status": 200}) as query,
        patch.object(plans, "_wait_for_rate_slot"),
    ):
        with pytest.raises(task_gateway.OperationSettlementPending) as raised:
            plans._run_country_plan_checks(
                account_id=41, email=ctx.email, access_token="fixture",
                trigger="manual", proxy=None, timezone_offset_min="-", countries=["US", "CA"],
                reporter=Mock(), operation_context=ctx, config_snapshot={}, proxy_source=None,
                fence=ctx.execution_fence,
            )
    assert acquire.call_count == query.call_count == 1
    assert ("CA", "http_start") not in actions
    assert ("US", "result") not in actions
    assert raised.value.facts["observed_steps"][0]["country"] == "US"
    assert raised.value.facts["observed_steps"][0]["ok"] is True
    assert raised.value.facts["observed_steps"][0]["local_business_writeback_confirmed"] is False
    assert list(raised.value.facts["unexecuted_steps"]) == ["CA"]
    assert ctx.register_cleanup.call_args.args[0].release_confirmed is False


@pytest.mark.parametrize("original", [
    {"state": "shared_leased", "data": {"allow_reuse": True}, "expires_at": "2099-01-01T00:00:00"},
    {"state": "leased", "data": {}, "expires_at": "2000-01-01T00:00:00"},
    {"state": "recent", "data": {}, "expires_at": "2099-01-01T00:00:00", "recent_until": "2000-01-01T00:00:00"},
])
def test_original_shared_or_expired_persistent_release_does_not_extend_cooldown(original):
    from core.proxy.provider import ProxyLease
    from datetime import datetime

    lease = ProxyLease("exact-original", "1024proxy", "", "", datetime.now(),
                       metadata={"persistent_lease": True, "recent_ttl": 300})
    route = SimpleNamespace(lease=lease, release=Mock(return_value=None))
    cleanup = operation_results.AccountRouteCleanup(route, run_id=43)
    writes = []

    def record_retry(**kwargs):
        writes.append(cleanup._recent_until)

    with (
        patch.object(cleanup, "_read_original", side_effect=[original, {"state": "released"}]),
        patch.object(cleanup, "_retry_original", side_effect=record_retry),
    ):
        assert cleanup.release() is True
    assert writes == ([] if original["state"] == "recent" else [None])
