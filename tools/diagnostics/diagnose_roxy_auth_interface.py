#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""受控验证 Roxy 登录、邮箱 OTP、TOTP 和 session 接口。

默认只读到登录页面；真实凭据和验证码步骤必须分别显式传入开关。
输出只包含账号 ID、URL path、控件技术属性、HTTP 状态和脱敏错误码。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import queue
import re
import secrets
import sys
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
import websocket

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PROJECT_ROOT))

from config import roxybrowser as roxy_cfg  # noqa: E402
from core.storage.accounts.record_reads import get_account  # noqa: E402
from core.proxy.account_routes import acquire_account_proxy  # noqa: E402
from core.email.provider import wait_for_otp  # noqa: E402
from core.proxy.provider import active_proxy_leases  # noqa: E402
from core.auth.browser.selenium_auth import build_driver, center_browser_window, clear_otp_inputs, fetch_chatgpt_session, recover_email_submit_if_stuck, submit_email_step, submit_email_via_browser_nextauth, type_email_address, type_otp
from core.codex.roxy.oauth import _click_passwordless_signup_if_present, _install_email_otp_validate_hook, _is_email_verification_page, _is_login_advanced, _is_login_password_page, _is_totp_login_page, _login_challenge_state, _submit_saved_login_password, _submit_saved_login_totp, _wait_after_email_otp_submit, clear_roxy_browser_auth_state
from core.browser.roxy.client import RoxyBrowserClient, cleanup_orphaned_profiles

sys.modules["tools.diagnostics.diagnose_roxy_auth_interface"] = sys.modules[__name__]
from tools.diagnostics.roxy_auth_payload import _account_snapshot, _clean, _digest, _path, _saved_credentials
from tools.diagnostics.roxy_auth_cdp import CdpNetworkProbe
from tools.diagnostics.roxy_auth_pages import AuthPageMethods
from tools.diagnostics.roxy_auth_login import AuthLoginMethods
from tools.diagnostics.roxy_auth_verification import AuthVerificationMethods

logging.disable(logging.CRITICAL)

_INTERESTING_PATH = re.compile(
    r"/api/auth|/api/accounts|/oauth|/log-in|/email-otp|/mfa|/totp",
    re.IGNORECASE,
)
_PASSWORD_REJECTED_MARKERS = (
    "incorrect password",
    "invalid password",
    "wrong password",
    "password is incorrect",
    "incorrect email or password",
    "密码错误",
    "密码不正确",
    "パスワードが正しくありません",
    "パスワードが違います",
    "メールアドレスまたはパスワード",
)


class AuthInterfaceRun(AuthPageMethods, AuthLoginMethods, AuthVerificationMethods):
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.client = RoxyBrowserClient()
        self.route = None
        self.opened = None
        self.driver = None
        self.network = CdpNetworkProbe()
        self.account: dict[str, Any] = {}
        self.email = ""
        self.password = ""
        self.totp_secret = ""
        self.otp_after_ts = 0.0
        self.before_assets: dict[str, str] | None = None
        self.events: list[dict[str, Any]] = []
        self.result: dict[str, Any] = {
            "account_id": int(args.account_id),
            "outcome": "not_started",
            "password_result": "not_submitted",
            "password_submitted": False,
            "email_otp_submitted": False,
            "totp_submitted": False,
            "session_access_token_present": False,
            "events": self.events,
            "assets_unchanged": False,
            "cleanup": {},
        }


    def execute(self) -> None:
        self.setup()
        page_class, state = self.login_email()
        if page_class == "password_login":
            page_class, state = self.submit_password(state)
        if page_class == "email_otp":
            page_class, state = self.submit_email_otp(state)
        if page_class == "totp":
            page_class, state = self.submit_totp(state)
        if page_class == "advanced":
            self.events.append({"advanced_page": self.safe_page(state)})
            self.fetch_session()

        if self.result["session_access_token_present"]:
            self.result["outcome"] = "authenticated_session_confirmed"
        elif page_class == "password_login":
            self.result["outcome"] = str(
                self.result.get("password_result") or "stopped_on_password_page"
            )
        elif page_class == "email_otp":
            self.result["outcome"] = "stopped_on_email_otp"
        elif page_class == "totp":
            self.result["outcome"] = "stopped_on_totp"
        elif page_class == "login_shell":
            self.result["outcome"] = "email_submit_unconfirmed"
        else:
            self.result["outcome"] = f"ended_on_{page_class}"

    def cleanup(self) -> None:
        self.password = ""
        self.totp_secret = ""
        self.network.close()
        if self.driver is not None:
            try:
                self.driver.quit()
            except Exception:
                pass
        if self.opened is not None:
            try:
                self.client.cleanup_profile(self.opened)
            except Exception:
                pass
        else:
            try:
                cleanup_orphaned_profiles()
            except Exception:
                pass
        if self.route is not None:
            try:
                self.route.release(reason="manual-roxy-real-auth-interface-complete")
            except Exception:
                pass
        time.sleep(1)

        try:
            after = get_account(int(self.args.account_id)) or {}
            self.result["assets_unchanged"] = (
                self.before_assets is not None
                and _account_snapshot(after) == self.before_assets
            )
        except Exception:
            self.result["assets_unchanged"] = False

        registry_count = -1
        try:
            registry_path = _PROJECT_ROOT / "logs" / "run" / "roxy_active_profiles.json"
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            items = (
                registry.get("items", [])
                if isinstance(registry, dict)
                else registry
                if isinstance(registry, list)
                else []
            )
            registry_count = len(items)
        except Exception:
            pass
        try:
            active_leases = len(active_proxy_leases())
        except Exception:
            active_leases = -1
        try:
            self.client.list_workspaces()
            api_ok = True
        except Exception:
            api_ok = False
        self.result["cleanup"] = {
            "roxy_api_ok": api_ok,
            "tracked_profiles": registry_count,
            "active_proxy_leases": active_leases,
        }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account-id", type=int, required=True)
    parser.add_argument("--allow-password", action="store_true")
    parser.add_argument("--use-random-wrong-password", action="store_true")
    parser.add_argument("--allow-email-otp", action="store_true")
    parser.add_argument("--allow-totp", action="store_true")
    parser.add_argument("--password-wait", type=int, default=60)
    parser.add_argument("--otp-wait", type=int, default=180)
    args = parser.parse_args()
    if args.use_random_wrong_password and not args.allow_password:
        parser.error("--use-random-wrong-password requires --allow-password")
    return args


def main() -> int:
    args = _parse_args()
    from core.runtime.standalone import require_standalone_owner
    require_standalone_owner()
    roxy_cfg.ROXY_SELENIUM_TIMEOUT = 60
    roxy_cfg.ROXY_API_RETRIES = 1
    run = AuthInterfaceRun(args)
    try:
        run.execute()
    except Exception as exc:
        run.result["outcome"] = f"failed:{type(exc).__name__}"
        run.events.append({"error_type": type(exc).__name__})
    finally:
        run.cleanup()
    print(json.dumps(run.result, ensure_ascii=False))
    return 0 if not str(run.result["outcome"]).startswith("failed:") else 1


if __name__ == "__main__":
    raise SystemExit(main())
