"""Step 2.3 单国/401 查套餐、Team 认证与 Codex 协议 OAuth/2FA 统一设备档案复用测试。"""
from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.accounts.plans import execution as plan_execution, query_execution
from core.codex import oauth as codex_oauth, retry_service as codex_retry
from core.teams.auth import TeamAuthenticator


def _sample_identity(device_id: str = "consumer-did-1", impersonate: str = "chrome146") -> dict:
    return {
        "device_id": device_id,
        "browser_profile": {
            "device_os": "Windows",
            "browser_os": "Windows",
            "browser_family": "chrome",
            "impersonate": impersonate,
            "chrome_major": "146",
            "chrome_full_version": "146.0.0.0",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/146.0.0.0 Safari/537.36",
            "navigator_platform": "Win32",
            "sec_ch_ua_platform": '"Windows"',
            "screen_width": 1920,
            "screen_height": 1080,
            "device_pixel_ratio": 1,
            "hardware_concurrency": 8,
            "device_memory": 8,
            "js_heap_size_limit": 4294967296,
        },
        "chrome_identity": {"impersonate": impersonate},
    }


def test_single_country_plan_and_401_recheck_reuse_and_close_account_sessions():
    ident = _sample_identity("plan-401-did", "chrome146")
    closed = []
    seen_sessions = []

    class FakeSession:
        def __init__(self, *, proxy, detect_exit_geo, identity, preserve_identity):
            self.proxy = proxy
            self.detect_exit_geo = detect_exit_geo
            self.identity = identity
            self.preserve_identity = preserve_identity

        def close(self):
            closed.append(self.identity["device_id"])

    calls = {"n": 0}

    def fake_query_account_plan(**kwargs):
        calls["n"] += 1
        seen_sessions.append(kwargs.get("session"))
        if calls["n"] == 1:
            return {"ok": False, "http_status": 401, "promotion_query_history": [{"phase": "initial"}]}
        return {"ok": True, "http_status": 200, "current_plan_type": "free", "promotion_query_history": []}

    route_idx = {"n": 0}

    def fake_acquire(**_kwargs):
        route_idx["n"] += 1
        r = SimpleNamespace(
            proxy_url=f"http://proxy-{route_idx['n']}.invalid:8080",
            region="JP",
            public_dict=lambda: {"proxy_region": "JP", "network_route": "proxy"},
            release=Mock(),
        )
        return r

    owner = SimpleNamespace(
        os=SimpleNamespace(getenv=lambda k, d="": "1" if k == "TURB_PLAN_REUSE_REGISTRATION_PROFILE" else d),
        datetime=datetime,
        logger=Mock(),
        db=SimpleNamespace(
            claim_account_plan_check=Mock(return_value=True),
            mark_account_plan_check_running=Mock(return_value=True),
            get_account=Mock(return_value={"id": 42, "email": "plan@example.test", "access_token": "old-at"}),
            update_account_plan_check=Mock(return_value=True),
        ),
        account_task_store=SimpleNamespace(
            OperationLeaseLost=RuntimeError,
            OperationSettlementPending=RuntimeError,
            OperationSettlementConflict=RuntimeError,
            OperationSettlementFenced=RuntimeError,
            create_task=Mock(return_value=1),
        ),
        OperationCancelled=RuntimeError,
        _ReporterAdapter=lambda *_a, **_kw: Mock(
            start=Mock(), stage=Mock(), resource=Mock(), note=Mock(), finish=Mock(),
        ),
        accounts_health=Mock(stopped=lambda *a: {}, plan_observation=lambda *a, **kw: {}),
        _checkpoint=Mock(),
        _snapshot_value=lambda _snap, _k, default=None: default,
        _payment_methods_enabled=lambda _snap: False,
        _record_promotion_queries=Mock(),
        _observe_plan_writeback=lambda fn, **_kw: fn(),
        _log_plan_result=Mock(),
        _plan_result_summary=lambda r: {"ok": r.get("ok")},
        _checkout_summary=lambda _r: {"checkout_failed_count": 0},
        _plan_promotion_log_summary=lambda _r: "free",
        _checkout_message=lambda _r: "",
        _plan_check_session=lambda r, aid, em: query_execution._plan_check_session(owner, r, aid, em),
        _query_account_plan=fake_query_account_plan,
        _QUEUE_SLOTS=SimpleNamespace(release=Mock()),
    )
    at_recovery = SimpleNamespace(
        summary={},
        needs_refresh=Mock(return_value=False),
        refresh=Mock(return_value="new-at"),
    )

    with (
        patch("core.accounts.device_profile_service.resolve_account_device_identity", return_value=ident) as resolver,
        patch("core.auth.protocol.session.BrowserSession", side_effect=FakeSession),
        patch("core.proxy.account_routes.acquire_account_proxy", side_effect=fake_acquire),
        patch("core.accounts.operation_results.own_account_route", side_effect=lambda _c, r, **_k: r),
        patch("core.accounts.plans.route_cleanup.release_before_at_refresh"),
        patch("core.accounts.plans.route_cleanup.release_after_plan_check"),
        patch("core.storage.accounts.credential_results.bind_fence", side_effect=lambda r, _f: r),
    ):
        res = plan_execution.run_plan_check(
            owner, account_id=42, email="plan@example.test", access_token="old-at",
            trigger="manual", proxy="http://proxy-1.invalid:8080", timezone_offset_min="-",
            at_recovery=at_recovery, release_queue_slot=False,
        )

    assert res["ok"] is True
    assert resolver.call_count == 2
    assert len(seen_sessions) == 2
    assert all(s is not None and s.identity == ident and s.preserve_identity is True for s in seen_sessions)
    assert closed == ["plan-401-did", "plan-401-did"]


def test_team_auth_passes_device_identity_to_reuse_and_login_and_falls_back(caplog):
    ident = _sample_identity("team-did", "chrome149")
    reuse_kwargs = []
    preflight_kwargs = []

    def fake_browser(**kwargs):
        reuse_kwargs.append(kwargs)
        return SimpleNamespace(
            session=SimpleNamespace(cookies=Mock(), close=Mock()),
            get_chatgpt_headers=lambda **_kw: {},
            get_nextauth_headers=lambda **_kw: {},
            get_auth_headers=lambda **_kw: {},
            get=Mock(return_value=SimpleNamespace(status_code=401, json=lambda: {})),
        )

    fresh = SimpleNamespace(
        session=SimpleNamespace(cookies=Mock(), close=Mock()),
        get_chatgpt_headers=lambda **_kw: {},
        get_nextauth_headers=lambda **_kw: {},
        get_auth_headers=lambda **_kw: {},
        get=Mock(return_value=SimpleNamespace(status_code=200, json=lambda: {"accounts": {}})),
    )

    def fake_preflight(email, proxy, **kwargs):
        preflight_kwargs.append(kwargs)
        return fresh, "https://auth.openai.com/log-in/password"

    account = {"id": 9, "email": "team@example.test", "user_id": "u-team", "access_token": "tok"}
    route = SimpleNamespace(proxy_url="http://proxy.invalid", release=Mock())
    auth = TeamAuthenticator(
        account_loader=lambda _aid: account,
        account_session_loader=lambda _aid: None,
        context_loader=lambda *_a: {},
        login_cache_loader=lambda *_a: None,
        route_factory=lambda **_k: route,
    )
    info = {"user": {"id": "u-team", "email": "team@example.test"}, "account": {"id": "personal"}, "accessToken": "tok"}

    with ExitStack() as stack:
        stack.enter_context(patch("core.accounts.device_profile_service.resolve_account_device_identity", return_value=ident))
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", side_effect=fake_browser))
        stack.enter_context(patch("core.accounts.credentials.get_account_login_credentials", return_value=("pw", "sec")))
        stack.enter_context(patch("core.accounts.liveness.protocol.v3._network_preflight_with_retry", side_effect=fake_preflight))
        stack.enter_context(patch("core.accounts.liveness.protocol.v3._authenticate", return_value=(info, ["password"])))
        stack.enter_context(patch("core.accounts.plans.client.token_claims", return_value={"token_expired": False}))
        with auth.open(9, "team-ws") as ctx:
            assert ctx.access_token == "tok"

    assert reuse_kwargs[0]["identity"] == ident
    assert reuse_kwargs[0]["preserve_identity"] is True
    assert preflight_kwargs[0]["identity"] == ident

    # 异常时脱敏告警并回退默认无 identity 会话
    reuse_kwargs.clear()
    with ExitStack() as stack:
        stack.enter_context(patch(
            "core.accounts.device_profile_service.resolve_account_device_identity",
            side_effect=RuntimeError("team-secret-error"),
        ))
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", side_effect=fake_browser))
        stack.enter_context(patch("core.accounts.credentials.get_account_login_credentials", return_value=("pw", "sec")))
        stack.enter_context(patch("core.accounts.liveness.protocol.v3._network_preflight_with_retry", return_value=(fresh, "https://auth.openai.com/log-in/password")))
        stack.enter_context(patch("core.accounts.liveness.protocol.v3._authenticate", return_value=(info, ["password"])))
        stack.enter_context(patch("core.accounts.plans.client.token_claims", return_value={"token_expired": False}))
        with auth.open(9, "team-ws") as ctx:
            assert ctx.access_token == "tok"
    assert "identity" not in reuse_kwargs[0]
    assert "team-secret-error" not in caplog.text
    assert "team@example.test" not in caplog.text


def test_codex_oauth_and_retry_service_reuse_device_identity_and_fallback(caplog):
    ident = _sample_identity("codex-did", "chrome145")
    with ExitStack() as stack:
        stack.enter_context(patch("core.accounts.device_profile_service.resolve_email_device_identity", return_value=ident))
        bs = stack.enter_context(patch.object(codex_oauth, "BrowserSession"))
        stack.enter_context(patch.object(codex_oauth, "check_cancelled"))
        stack.enter_context(patch.object(codex_oauth, "report_stage"))
        stack.enter_context(patch.object(codex_oauth, "human_delay"))
        stack.enter_context(patch.object(codex_oauth, "_codex_auth_url_source", return_value="local"))
        stack.enter_context(patch.object(codex_oauth, "_generate_pkce", return_value=("v", "c")))
        stack.enter_context(patch.object(codex_oauth, "_generate_state", return_value="s"))
        stack.enter_context(patch.object(codex_oauth, "network_preflight", side_effect=RuntimeError("stop-here")))
        res = codex_oauth.run_codex_oauth("codex@example.test", proxy="", force=True, driver_override="protocol")
    assert res["status"] == "failed"
    assert bs.call_args.kwargs["identity"] == ident
    assert bs.call_args.kwargs["preserve_identity"] is True

    with patch("core.accounts.device_profile_service.resolve_email_device_identity", return_value=ident):
        assert codex_retry._resolve_codex_device_identity("codex@example.test") == ident
    caplog.clear()
    with patch("core.accounts.device_profile_service.resolve_email_device_identity", side_effect=RuntimeError("codex-secret")):
        assert codex_retry._resolve_codex_device_identity("codex@example.test") is None
    assert "codex-secret" not in caplog.text
    assert "codex@example.test" not in caplog.text
