"""Step 2.4 8B 默认模式/回滚预检、核心认证与 Rust 主副槽位及维护链路测试。"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from http.cookiejar import CookieJar
import os
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cryptography.fernet import Fernet
import pytest

from config import account as account_cfg, runtime, schema, schema_validation
from core.accounts.email_change import execution as email_exec
from core.accounts.liveness import service as liveness_service
from core.accounts.liveness.protocol import refresh as protocol_refresh
from core.accounts.password_setup import session as pw_session
from core.kernels.rust import sentinel_rs
from core.kernels.rust.sentinel_rs import bridge
from core.storage.accounts import device_profiles, protocol_sessions
from tests.storage_support import account_record_access, runtime_config_editor, team_registration_records
from tests.storage_support.device_profiles import profile_state
from tests.storage_support import rust_profile_sources as rust_facts
from tests.rust.refresh_profile_fixtures import RAW, PROFILE, snapshot as raw_snapshot
from tests.support_pg import PostgresTestCase


def _full_profile(os_name: str = "Windows", major: str = "146") -> dict:
    is_win = os_name == "Windows"
    return {
        "device_os": os_name, "browser_os": os_name, "browser_family": "chrome",
        "impersonate": f"chrome{major}", "chrome_major": major, "chrome_full_version": f"{major}.0.0.0",
        "user_agent": (
            f"Mozilla/5.0 ({'Windows NT 10.0; Win64; x64' if is_win else 'Macintosh; Intel Mac OS X 10_15_7'}) "
            f"AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{major}.0.0.0 Safari/537.36"
        ),
        "navigator_platform": "Win32" if is_win else "MacIntel",
        "sec_ch_ua_platform": '"Windows"' if is_win else '"macOS"',
        "screen_width": 1920, "screen_height": 1080, "device_pixel_ratio": 1.0,
        "hardware_concurrency": 8, "device_memory": 8, "js_heap_size_limit": 4294967296,
    }


def _native_snapshot(device_id: str, *, registration=False) -> dict:
    return raw_snapshot(
        device_id,
        capture_kind="registration" if registration else "operation",
        operation="registration" if registration else "refresh_at",
        registration_driver="sentinel_rs", emulation="Chrome149",
        kernel_build={"fingerprint": "fixture-native-build"},
        generator_version="sentinel-rs/device-fingerprint-v1/vm-observation-v2",
        captured_fields=list(RAW), captured_at="2026-12-16T00:00:00+00:00",
        http_observation={"status": "not_observed"},
        vm_observation={"status": "not_observed"}, observation_status="partial",
    )


def test_8b_config_defaults_preservation_and_legacy_rollback_precheck():
    with runtime_config_editor.offline_editor("", {}):
        runtime.load_values(force=True)
        resolved = schema.resolve_config()
    assert resolved["ACCOUNT_AUTH_PROFILE_MODE"].value == "device_profile"
    assert account_cfg.ACCOUNT_AUTH_PROFILE_MODE == "device_profile"
    current_field = schema.CONFIG_SCHEMA["ACCOUNT_AUTH_PROFILE_MODE"]
    assert "device_profile" in current_field.help
    assert [opt.value for opt in current_field.options] == ["device_profile", "current", "account_stable"]

    with runtime_config_editor.offline_editor("", {"ACCOUNT_AUTH_PROFILE_MODE": "current"}):
        runtime.load_values(force=True)
        assert schema.resolve_config()["ACCOUNT_AUTH_PROFILE_MODE"].value == "current"
    with runtime_config_editor.offline_editor("", {"ACCOUNT_AUTH_PROFILE_MODE": "account_stable"}):
        runtime.load_values(force=True)
        assert schema.resolve_config()["ACCOUNT_AUTH_PROFILE_MODE"].value == "account_stable"

    # 模拟旧版两选项（仅 current / account_stable）严格校验器：持久化 device_profile 必须拒绝，恢复兼容后通过
    legacy_options = tuple(opt for opt in current_field.options if opt.value in {"current", "account_stable"})
    legacy_field = replace(current_field, options=legacy_options, default="current")
    with pytest.raises(ValueError, match="不在允许选项中"):
        schema_validation._validate_value(legacy_field, "device_profile", strict=True)
    assert schema_validation._validate_value(legacy_field, "current", strict=True) == "current"
    assert schema_validation._validate_value(legacy_field, "account_stable", strict=True) == "account_stable"

    # 再升级回当前 schema 时，原有兼容覆盖保留不丢失
    with runtime_config_editor.offline_editor("", {"ACCOUNT_AUTH_PROFILE_MODE": "current"}):
        runtime.load_values(force=True)
        assert schema.resolve_config()["ACCOUNT_AUTH_PROFILE_MODE"].value == "current"

    # 旧任务冻结缺键继续走 current，显式 device_profile 才走长期档案，异常回退 None
    with patch("core.accounts.device_profile_service.resolve_account_device_identity") as res:
        assert liveness_service._resolve_protocol_identity(7, "protocol", {}) is None
        res.assert_not_called()
    with patch.object(liveness_service.db, "get_account", side_effect=RuntimeError("db-secret")):
        assert liveness_service._resolve_protocol_identity(7, "protocol", {"auth_profile_mode": "device_profile"}) is None


def test_v3_cache_passes_impersonate_and_pw_session_prefers_device_profile():
    cached = {
        "device_id": "v3-cached-did", "user_id": "u-1", "chatgpt_account_id": "a-1",
        "impersonate": "chrome146", "browser_profile": _full_profile("Windows", "146"),
        "cookies": [{"name": "__Secure-next-auth.session-token", "value": "tok", "domain": "chatgpt.com"}],
    }
    captured_identities = []

    class FakeBS:
        def __init__(self, *, proxy, detect_exit_geo, identity, **_kw):
            captured_identities.append(identity)
            self.proxy = proxy
            self.device_id = identity["device_id"]
            self.browser_profile = identity["browser_profile"]
            self.session = SimpleNamespace(cookies=CookieJar(), close=Mock())

        def get(self, *_a, **_kw):
            return SimpleNamespace(status_code=200, json=lambda: {
                "accessToken": "new-at", "user": {"id": "u-1", "email": "v3@example.test"}, "account": {"id": "a-1"},
            })

        def get_nextauth_headers(self, **_kw):
            return {}

    with (
        patch.object(protocol_refresh.db, "get_account", return_value={"id": 7, "email": "v3@example.test", "user_id": "u-1", "chatgpt_account_id": "a-1"}),
        patch.object(protocol_refresh.protocol_sessions, "load_session", return_value=cached),
        patch.object(protocol_refresh.protocol_sessions, "save_session", return_value=True),
        patch.object(protocol_refresh.device_profiles, "remember_session"),
        patch.object(protocol_refresh, "BrowserSession", side_effect=FakeBS),
    ):
        res = protocol_refresh.refresh_access_token("v3@example.test", account_id=7, proxy="")
    assert res["ok"] is True
    assert captured_identities[0]["impersonate"] == "chrome146"

    # password_setup/session.py: 命中长期档案时不调用 pick_browser_profile，且 preserve_identity=True
    ident = {"device_id": "pw-long-did", "browser_profile": _full_profile("Windows", "146"), "chrome_identity": {"impersonate": "chrome146"}}
    pw_calls = []

    class FakePwBS(FakeBS):
        def __init__(self, **kw):
            pw_calls.append(kw)
            super().__init__(proxy=kw["proxy"], detect_exit_geo=kw["detect_exit_geo"], identity=kw["identity"])

        def get(self, *_a, **_kw):
            return SimpleNamespace(status_code=200, json=lambda: {
                "accessToken": "pw-at", "user": {"id": "u-1", "email": "pw@example.test"}, "account": {"id": "a-1"},
            })

    with (
        patch.object(pw_session.protocol_sessions, "load_session", return_value=None),
        patch.object(pw_session.db, "get_account_chatgpt_session", return_value={"sessionToken": "st"}),
        patch("core.accounts.device_profile_service.resolve_account_device_identity", return_value=ident),
        patch.object(pw_session, "pick_browser_profile", side_effect=AssertionError("命中长期档案不应随机生成")),
        patch.object(pw_session, "BrowserSession", side_effect=FakePwBS),
    ):
        with pw_session.try_reuse_session({"id": 7, "email": "pw@example.test"}, "pw@example.test", proxy="") as ctx:
            assert ctx is not None
    assert pw_calls[0]["identity"] == ident
    assert pw_calls[0]["preserve_identity"] is True


class Phase2AuthAndMaintenanceStorageTests(PostgresTestCase):
    def setUp(self):
        self.key_patch = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)
        account_record_access.initialize_record_schema()

    def test_auth_context_and_email_change_backfill_and_touch_device_profile(self):
        email = "backfill-auth@example.test"
        aid = int(team_registration_records.create_account({"email": email}))
        protocol_sessions.save_session(aid, email, {
            "device_id": "sess-backfill-did",
            "browser_profile": _full_profile("Windows", "145"),
            "cookies": [{"name": "c", "value": "v", "domain": "chatgpt.com"}],
        })
        # execution_auth_context 默认 device_profile 模式触发回填与 touch
        with patch.object(liveness_service.db, "get_account", return_value={"id": aid, "email": email}):
            ident = liveness_service._resolve_protocol_identity(aid, "protocol", None)
        assert ident is not None and ident["device_id"] == "sess-backfill-did"
        assert ident["profile_tier"] == "backfilled"
        stored = device_profiles.load_profile(aid, email)
        assert stored["profile_tier"] == "backfilled" and stored["source"] == "session_backfill"

        # email_change._account_stable_identity 优先复用长期档案，无邮箱时回退 ensure_account_protocol_identity
        with patch.object(email_exec.db, "get_account", return_value={"id": aid, "email": email}):
            wrapped = email_exec._account_stable_identity(aid)
        assert wrapped.session_payload()["device_id"] == "sess-backfill-did"

        aid_empty = int(team_registration_records.create_account({"email": "no-prof@example.test"}))
        with patch.object(email_exec.db, "get_account", return_value={"id": aid_empty, "email": "no-prof@example.test"}):
            legacy = email_exec._account_stable_identity(aid_empty)
        assert getattr(legacy, "profile_ref", None)

    def test_rust_refresh_primary_touch_and_secondary_slot_preserve_birth_primary(self):
        # 1) 兼容 Windows Chrome 149 主档 -> 复用主档 device_id 并 touch
        win_email = "rust-win@example.test"
        win_id = int(rust_facts.prepare_account(win_email))
        assert device_profiles.save_profile(win_id, win_email, {
            "device_id": "win-birth-did", "impersonate": "chrome149", "browser_profile": deepcopy(PROFILE),
        }, origin="registration_native", overwrite=False)
        rust_facts.save(win_id, win_email, _native_snapshot("win-birth-did", registration=True))
        before_win = profile_state(win_id)
        seen_win = []
        with (
            patch("core.accounts.credentials.get_account_login_credentials", return_value=("pw", "sec")),
            patch.object(bridge, "resolve_refresh_binary", return_value="/bin/true"),
            patch.object(bridge, "run_refresh_protocol", side_effect=lambda req, **_kw: seen_win.append(req) or {
                "ok": True, "access_token": "at-win", "device_id": "win-birth-did",
                "browser_profile": deepcopy(PROFILE),
                "session": {"accessToken": "at-win", "user": {"id": "u"}, "account": {"id": "a"}},
                "cookies": [], "methods": ["password"],
            }),
        ):
            r_win = sentinel_rs.run_refresh_at(win_email, account_id=win_id, reuse_session=False, persist_session=True)
        assert r_win["ok"] is True
        assert seen_win[0].device_id == "win-birth-did"
        assert seen_win[0].fingerprint == RAW
        assert profile_state(win_id)["used"] >= before_win["used"]

        # 2) 不兼容 macOS 152 主档 -> 首次不传主档 ID，写入 secondary_profiles["rust"] 不改主档，二次复用副槽
        mac_email = "rust-mac@example.test"
        mac_id = int(rust_facts.prepare_account(mac_email))
        assert device_profiles.save_profile(mac_id, mac_email, {
            "device_id": "mac-birth-did", "impersonate": "chrome152", "browser_profile": _full_profile("macOS", "152"),
        }, origin="registration_roxy", overwrite=False)
        before_mac = profile_state(mac_id)
        seen_mac = []
        with (
            patch("core.accounts.credentials.get_account_login_credentials", return_value=("pw", "sec")),
            patch.object(bridge, "resolve_refresh_binary", return_value="/bin/true"),
            patch.object(bridge, "run_refresh_protocol", side_effect=lambda req, **_kw: seen_mac.append(req) or {
                "ok": True, "access_token": "at-mac", "device_id": "rust-sec-did",
                "browser_profile": deepcopy(PROFILE),
                "device_snapshot": _native_snapshot("rust-sec-did"),
                "session": {"accessToken": "at-mac", "user": {"id": "u"}, "account": {"id": "a"}},
                "cookies": [], "methods": ["password"],
            }),
        ):
            r_opt_out = sentinel_rs.run_refresh_at(mac_email, account_id=mac_id, reuse_session=False, persist_session=False)
            assert r_opt_out["ok"] is True and seen_mac[0].device_id == ""
            assert profile_state(mac_id)["cipher"] == before_mac["cipher"]

            r_sec1 = sentinel_rs.run_refresh_at(mac_email, account_id=mac_id, reuse_session=False, persist_session=True)
            assert r_sec1["ok"] is True and seen_mac[1].device_id == ""
            assert seen_mac[1].fingerprint is None
            assert "device_snapshot_diagnostic" not in r_sec1
            loaded = device_profiles.load_profile(mac_id, mac_email)
            assert loaded["device_id"] == "mac-birth-did"
            assert loaded["profile_tier"] == "birth"
            assert loaded["secondary_profiles"]["rust"]["device_id"] == "rust-sec-did"

            r_sec2 = sentinel_rs.run_refresh_at(mac_email, account_id=mac_id, reuse_session=False, persist_session=True)
            assert r_sec2["ok"] is True and seen_mac[2].device_id == "rust-sec-did"
            assert seen_mac[2].fingerprint == RAW
            assert loaded["secondary_profiles"]["rust"]["browser_profile"] == PROFILE
            assert device_profiles.load_profile(mac_id, mac_email)["browser_profile"] == _full_profile("macOS", "152")
