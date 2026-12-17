"""验证 sentinel_rs 注册后处理闭环在 Rust 同会话完成且 zero Python 协议 HTTP 调用。"""
from __future__ import annotations

import base64
from contextlib import ExitStack
import json
import stat
from types import SimpleNamespace
from unittest.mock import patch

from core.kernels.rust import sentinel_rs
from core.kernels.rust.sentinel_rs import bridge
from core.kernels.rust.sentinel_rs.plan_projection import project_native_plan_check
from core.registration import registration_options


def _jwt_with_account(acct_id: str = "acct-rust-1") -> str:
    payload = {"https://api.openai.com/auth": {"chatgpt_account_id": acct_id, "user_id": "user-rust-1"}}
    seg = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"header.{seg}.sig"


def test_sentinel_rs_options_follow_plan_check_and_skip_browser_twofa_gate(monkeypatch):
    with patch("config.roxybrowser.REGISTRATION_DRIVER", "sentinel_rs"), \
         patch("config.register.REGISTRATION_PLAN_CHECK_ENABLED", True):
        snap_on = registration_options.registration_config_snapshot()
    with patch("config.roxybrowser.REGISTRATION_DRIVER", "sentinel_rs"), \
         patch("config.register.REGISTRATION_PLAN_CHECK_ENABLED", False):
        snap_off = registration_options.registration_config_snapshot()
    assert snap_on["registration_driver"] == "sentinel_rs"
    assert snap_on["plan_check_enabled"] is True
    assert snap_off["plan_check_enabled"] is False

    from core.kernels.rust.sentinel_rs.registration_postprocess import build_registration_env_overrides

    with patch("config.proxy.PLAN_CHECK_REGISTRATION_RECHECK_DELAY", 2.0):
        assert build_registration_env_overrides(snap_on)["SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS"] == "2000"
    with patch("config.proxy.PLAN_CHECK_REGISTRATION_RECHECK_DELAY", 0.0):
        assert build_registration_env_overrides(snap_on)["SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS"] == "0"

    # 通过环境模拟，避免首次导入 capabilities 时永久绑定临时替身。
    monkeypatch.setenv("TURB_BROWSER_ENABLED", "0")
    unavail = registration_options.registration_deployment_unavailable({
        "registration_driver": "sentinel_rs", "twofa_enabled": True,
        "twofa_driver": "browser", "codex_enabled": False,
    })
    assert unavail is None


_NATIVE_CHILD_SCRIPT = r'''#!/usr/bin/env python3
import json, os, sqlite3, sys
def emit(kind, data):
    print(json.dumps({"v": 1, "type": kind, "data": data}), flush=True)
def recv():
    return json.loads(sys.stdin.readline())
assert os.environ["SENTINEL_ENABLE_BOOTSTRAP"] == "0"
assert os.environ["SENTINEL_ENABLE_PLAN_CHECK"] == "1"
email = open(os.environ["REG_MAIL_EMAIL_FILE"]).read().strip().split("----", 1)[0]
emit("ready", {"v": 1, "capabilities": ["checkpoint", "landing", "session", "bootstrap", "plan_check", "totp_checkpoint"]})
assert recv()["type"] == "start"
emit("checkpoint_prepare", {"kind": "password", "email": email, "password": "pw-1", "challenge_id": "ch-pw"})
assert recv()["data"]["persisted"] is True
emit("session", {"session": {"accessToken": "at-1", "user": {"id": "u-1", "email": email}}, "cookies": [{"name": "__Secure-next-auth.session-token", "value": "st-secret", "domain": "chatgpt.com", "path": "/", "secure": True, "host_only": True}], "device_id": "did-native"})
emit("bootstrap", {"enabled": False, "ok": True, "total_requests": 0})
emit("plan_check", {"enabled": True, "ok": True, "initial": {"ok": True, "http_status": 200, "accounts_json": {"accounts": {"default": {"account": {"plan_type": "free"}}}}}})
emit("checkpoint_prepare", {"kind": "totp", "email": email, "secret": "SECRET-XYZ", "challenge_id": "ch-totp"})
ack = recv()
assert ack["data"]["persisted"] is True
emit("twofa", {"enabled": True, "ok": True, "http_status": 200})
db = sys.argv[sys.argv.index("--db") + 1]
with sqlite3.connect(db) as con:
    con.execute("CREATE TABLE accounts(id INTEGER,email TEXT,password TEXT,access_token TEXT,totp_secret TEXT,cookies TEXT,status TEXT)")
    con.execute("INSERT INTO accounts VALUES(1,?,'pw-1','at-1','SECRET-XYZ','','registered')", (email,))
'''


def test_protocol_bridge_handles_totp_checkpoint_and_postprocess_events(tmp_path, monkeypatch):
    monkeypatch.setenv("SENTINEL_PROTOCOL", "1")
    binary = tmp_path / "native-child"
    binary.write_text(_NATIVE_CHILD_SCRIPT)
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR)
    (tmp_path / "run").mkdir()
    totp_seen = []
    req = bridge.BridgeRequest(
        email="native@example.test", proxy="socks5h://127.0.0.1:1080",
        code_url="http://mail.invalid/1", binary=binary, workdir=tmp_path / "run",
        timeout_seconds=30, log_level="info",
    )
    account = bridge.run_registration_protocol(
        req,
        hooks={
            "persist_password": lambda e, p: {"persisted": True, "attempt_id": 1},
            "persist_totp": lambda e, s: (totp_seen.append((e, s)) or {"persisted": True, "attempt_id": 1}),
            "email_source": "generic_api",
        },
        env_overrides={"SENTINEL_ENABLE_BOOTSTRAP": "0", "SENTINEL_ENABLE_PLAN_CHECK": "1"},
    )
    assert totp_seen == [("native@example.test", "SECRET-XYZ")]
    assert account.native_device_id == "did-native"
    assert account.native_session["user"]["email"] == "native@example.test"
    assert account.native_cookies[0]["name"] == "__Secure-next-auth.session-token"
    assert account.native_plan_check["ok"] is True
    assert account.native_twofa["ok"] is True
    assert "SECRET-XYZ" not in bridge._protocol_line_for_diagnostics('{"type":"checkpoint_prepare","data":{"secret":"SECRET-XYZ"}}')


def test_plan_projection_covers_promo_recheck_quota_and_errors():
    token = _jwt_with_account("acct-1")
    free_no_promo = {"ok": True, "http_status": 200, "attempt_count": 1, "max_attempts": 2, "timeout_secs": 15,
                     "accounts_json": {"accounts": {"acct-1": {"account": {"plan_type": "free"}, "entitlement": {"subscription_plan": "chatgptfreeplan"}}}},
                     "quota_status": "failed", "quota_http_status": 500, "quota_error": "额度查询 HTTP 500"}
    with_promo = {"ok": True, "http_status": 200, "attempt_count": 1, "max_attempts": 1, "timeout_secs": 15,
                  "accounts_json": {"accounts": {"acct-1": {"account": {"plan_type": "free"}, "eligible_promo_campaigns": {"plus": {"id": "plus-free", "metadata": {"discount": {"percentage": 100}}}}}}},
                  "quota_status": "success", "quota_http_status": 200, "quota_json": {"rate_limit": {"primary_window": {"limit_window_seconds": 18000, "used_percent": 0}}}}
    res = project_native_plan_check({"enabled": True, "ok": True, "initial": free_no_promo, "recheck": with_promo}, access_token=token, proxy="http://u:p@1.2.3.4:8080")
    assert res["ok"] is True and res["plus_promo_kind"] == "free_trial" and res["quota_status"] == "success"
    assert [r["phase"] for r in res["promotion_query_history"]] == ["initial", "registration_recheck"]
    assert res["proxy_used"] == "http://***:***@1.2.3.4:8080"

    recheck_fail = project_native_plan_check({"enabled": True, "ok": True, "initial": free_no_promo, "recheck": {"ok": False, "http_status": 502, "error": "HTTP 502"}}, access_token=token)
    assert recheck_fail["ok"] is True and recheck_fail["current_plan_type"] == "free" and recheck_fail["quota_status"] == "failed"

    err_401 = project_native_plan_check({"enabled": True, "ok": False, "initial": {"ok": False, "http_status": 401, "retryable": False}}, access_token=token)
    assert err_401["ok"] is False and err_401["needs_live_check"] is True and err_401["retryable"] is False
    assert project_native_plan_check(None, access_token=token)["ok"] is False


def test_run_sentinel_rs_registration_zero_python_protocol_http():
    token = _jwt_with_account("acct-1")
    native_plan = {"enabled": True, "ok": True, "initial": {
        "ok": True, "http_status": 200, "attempt_count": 1, "max_attempts": 2, "timeout_secs": 15,
        "accounts_json": {"accounts": {"acct-1": {"account": {"plan_type": "free"}}}}, "quota_status": "skipped",
    }}

    def make_account(case):
        return bridge.BridgeAccount(
            email="u@example.test", password="pw-1", access_token=token,
            totp_secret="TOTP1" if case == "ok" else "", cookies="", status="registered", account_id=1,
            native_session={"accessToken": token, "user": {"email": "u@example.test", "id": "user-rust-1"}, "account": {"id": "acct-1"}},
            native_cookies=({"name": "__Secure-next-auth.session-token", "value": "st", "domain": "chatgpt.com", "path": "/", "secure": True, "host_only": True},),
            native_device_id="did-rust-1",
            native_bootstrap={"enabled": True, "ok": True, "total_requests": 15},
            native_plan_check=native_plan if case != "disabled" else None,
            native_twofa={"enabled": case != "disabled", "ok": case == "ok", "http_status": 200 if case == "ok" else 401, "error_kind": None if case == "ok" else "auth_required401"},
        )

    saved_sessions, plan_updates, skipped_marks = [], [], []
    for case in ("ok", "401", "disabled"):
        with ExitStack() as stack:
            stack.enter_context(patch("core.auth.protocol.session.BrowserSession", side_effect=AssertionError("forbidden BrowserSession")))
            stack.enter_context(patch("core.auth.protocol.chatgpt_auth.probe_auth_session", side_effect=AssertionError("forbidden probe_auth_session")))
            stack.enter_context(patch("core.auth.protocol.chatgpt_bootstrap.authenticated_bootstrap", side_effect=AssertionError("forbidden bootstrap")))
            stack.enter_context(patch("core.accounts.plans.service.check_registration_account_plan", side_effect=AssertionError("forbidden py plan_check")))
            stack.enter_context(patch("core.accounts.export.setup_2fa_protocol", side_effect=AssertionError("forbidden py 2fa")))
            stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
            stack.enter_context(patch("core.email.provider.retain_email"))
            stack.enter_context(patch("core.db.get_generic_api_email_by_email", return_value={"code_url": "http://mail.invalid/1"}))
            stack.enter_context(patch("core.storage.accounts.claim_account_plan_check", return_value=True))
            stack.enter_context(patch("core.storage.accounts.mark_account_plan_check_running", return_value=True))
            stack.enter_context(patch("core.storage.accounts.get_account", return_value={"id": 88, "email": "u@example.test", "access_token": token}))
            stack.enter_context(patch("core.storage.accounts.update_account_plan_check", side_effect=lambda **kw: plan_updates.append(kw["result"])))
            stack.enter_context(patch("core.db.mark_account_plan_check_skipped", side_effect=lambda aid: skipped_marks.append(aid)))
            stack.enter_context(patch("core.operations.task_gateway.create_task", return_value=99))
            stack.enter_context(patch("core.accounts.plans.service.TaskReporter", return_value=SimpleNamespace(start=lambda **k: None, stage=lambda *a, **k: None, note=lambda *a, **k: None, finish=lambda **k: None)))
            stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=88))
            stack.enter_context(patch("core.registration.service.report_job_progress"))
            stack.enter_context(patch("core.registration.service.check_stop_requested"))
            stack.enter_context(patch("core.registration.checkpoints.save_protocol_totp_checkpoint"))
            stack.enter_context(patch("core.storage.accounts.protocol_sessions.save_session", side_effect=lambda aid, em, p: saved_sessions.append((aid, em, p)) or True))
            stack.enter_context(patch("core.integrations.flow_trigger.trigger_flow", return_value={"status": "skipped", "ok": True}))
            stack.enter_context(patch("core.kernels.rust.sentinel_rs.bridge.resolve_binary", return_value="/bin/true"))
            stack.enter_context(patch("core.kernels.rust.sentinel_rs.bridge.run_registration", return_value=make_account(case)))
            opts = {"plan_check_enabled": case != "disabled", "twofa_enabled": case != "disabled", "codex_enabled": False}
            res = sentinel_rs.run_sentinel_rs_registration("u@example.test", "User", proxy="socks5h://127.0.0.1:1080", registration_options=opts, email_source="generic_api")
        if case == "ok":
            assert res["success"] is True and res["partial_success"] is False, res
            assert res["totp_secret"] == "TOTP1"
        elif case == "401":
            assert res["success"] is True and res["partial_success"] is True, res
            assert res["totp_secret"] is None
            assert "401" in (res.get("error") or "")
        else:
            assert res["success"] is True and res["partial_success"] is False, res
    assert len(saved_sessions) == 3 and saved_sessions[0][2]["device_id"] == "did-rust-1"
    assert len(plan_updates) == 2 and skipped_marks == [88]


def test_plan_and_bootstrap_report_safe_explanations_without_changing_policy():
    from core.kernels.rust.sentinel_rs.registration_postprocess import apply_native_bootstrap_result

    initial = {"http_status": 401, "error": "HTTP 401，远端说明=Session expired.", "retryable": False}
    result = project_native_plan_check({"enabled": True, "initial": initial}, access_token="test")
    assert result["error"].startswith("HTTP 401，远端说明=Session expired.")
    assert result["token_expired"] and result["needs_live_check"] and not result["retryable"]
    for forged in ("HTTP 401，远端说明=otp 123456", "HTTP 502，远端说明=Session expired."):
        initial["error"] = forged
        result = project_native_plan_check({"enabled": True, "initial": initial}, access_token="test")
        assert "远端说明" not in result["error"] and "HTTP 401" in result["error"]
    payload = {"bootstrap": {"enabled": True, "ok": False,
                              "error": "bootstrap.models: HTTP 503，远端说明=Service unavailable."}}
    assert apply_native_bootstrap_result(payload, strict=False) is None
    assert "HTTP 503，远端说明=Service unavailable." in apply_native_bootstrap_result(payload, strict=True)


def test_plan_and_quota_do_not_echo_unverified_diagnostics():
    def project(**attempt):
        return project_native_plan_check({"enabled": True, "initial": attempt}, access_token="test")

    missing = project_native_plan_check({"enabled": True, "error": "PRIVATE"}, access_token="test")
    assert missing["error"] == "Rust 内核未返回套餐查询结果"
    assert project(error="套餐查询超时")["error"] == "套餐查询超时"
    valid = {"ok": True, "http_status": 200, "quota_status": "failed",
             "accounts_json": {"accounts": {"default": {"account": {"plan_type": "free"}}}}}
    for status in (None, "PRIVATE", {"value": "PRIVATE"}, True, 123456, 200):
        result = project(http_status=status, error="PRIVATE")
        quota = project(**valid, quota_http_status=status, quota_error="PRIVATE")
        assert result["error"] == "套餐查询失败"
        assert quota["quota_error"] == "额度查询失败"
        assert result["http_status"] == quota["quota_http_status"] == (200 if status == 200 else None)
        assert "PRIVATE" not in str((result, quota))
    assert project(**valid, quota_error="额度查询超时")["quota_error"] == "额度查询超时"
    explanation = "额度查询 HTTP 401，远端说明=Session expired."
    assert project(**valid, quota_http_status=401, quota_error=explanation)["quota_error"] == (
        explanation + "（AT 已过期/失效）"
    )
    assert project(**valid, quota_http_status=502, quota_error=explanation)["quota_error"] == "额度查询 HTTP 502"
    with patch("core.accounts.plans.client.parse_accounts_check", side_effect=ValueError("PRIVATE")):
        assert project(**valid)["error"] == "套餐响应解析失败"
