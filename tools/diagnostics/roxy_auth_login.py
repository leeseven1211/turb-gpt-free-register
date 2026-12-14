"""原诊断步骤的职责拆分；全部参数和替换点仍归原入口。"""
from __future__ import annotations
from tools.diagnostics import diagnose_roxy_auth_interface as api

class AuthLoginMethods:
    def setup(self) -> None:
        self.account = api.get_account(int(self.args.account_id)) or {}
        if not self.account:
            raise RuntimeError("account_not_found")
        self.email, self.password, self.totp_secret = api._saved_credentials(self.account)
        if not self.email:
            raise RuntimeError("email_missing")
        if self.args.allow_password and not self.password:
            raise RuntimeError("saved_password_missing")
        if self.args.allow_totp and not self.totp_secret:
            raise RuntimeError("saved_totp_missing")
        self.before_assets = api._account_snapshot(self.account)
        self.events.append(
            {
                "preflight": "ok",
                "saved_password": bool(self.password),
                "saved_totp": bool(self.totp_secret),
                "has_access_token": bool(self.account.get("access_token")),
            }
        )
        self.route = api.acquire_account_proxy(
            account_id=int(self.args.account_id),
            email=self.email,
            purpose="manual-roxy-real-auth-interface",
        )
        self.events.append(
            {
                "route": "acquired",
                "provider": self.route.provider,
                "mode": self.route.mode,
                "region": self.route.region or "",
                "has_proxy_lease": bool(self.route.lease),
            }
        )
        self.opened = self.client.open_profile(
            proxy_url=self.route.proxy_url,
            headless=False,
        )
        self.events.append(
            {
                "roxy_open": "ok",
                "created_by_run": bool(self.opened.created_by_run),
            }
        )
        self.driver = api.build_driver(self.opened)
        api.center_browser_window(self.driver)
        self.driver.set_page_load_timeout(45)
        self.driver.set_script_timeout(30)
        api.clear_roxy_browser_auth_state(self.driver)
        attached = self.network.attach(self.opened.debugger_address or "")
        self.events.append({"cdp_network_probe": attached})


    def login_email(self) -> tuple[str, dict[str, api.Any]]:
        self.driver.get("https://chatgpt.com/auth/login")
        page_class, state, elapsed = self.wait_for_one_of(
            {"login_shell", "password_login", "email_otp", "totp", "advanced"},
            25,
        )
        self.events.append(
            {
                "initial_page": self.safe_page(state),
                "elapsed_seconds": round(elapsed, 2),
            }
        )
        if page_class != "login_shell":
            return page_class, state

        api.type_email_address(self.driver, self.email, timeout=20)
        self.otp_after_ts = api.time.time()
        api.submit_email_step(self.driver)
        self.events.append({"email_submitted_once": True})
        started = api.time.monotonic()
        nextauth_done = False
        resubmit_done = False
        last_state = state
        while api.time.monotonic() - started < 45:
            last_state = api._login_challenge_state(self.driver)
            page_class = self.page_class(last_state)
            if page_class != "login_shell":
                self.events.append(
                    {
                        "after_email": self.safe_page(last_state),
                        "elapsed_seconds": round(api.time.monotonic() - started, 2),
                    }
                )
                return page_class, last_state
            current_url = str(last_state.get("url") or "").lower()
            elapsed = api.time.monotonic() - started
            if "email=" in current_url and elapsed >= 3 and not nextauth_done:
                result = api.submit_email_via_browser_nextauth(self.driver, self.email)
                nextauth_done = True
                self.events.append(
                    {
                        "email_nextauth_fallback": bool(result.get("ok")),
                        "at_seconds": round(elapsed, 2),
                    }
                )
            elif (
                "email=" in current_url
                and elapsed >= 10
                and nextauth_done
                and not resubmit_done
            ):
                result = api.recover_email_submit_if_stuck(self.driver, self.email)
                resubmit_done = True
                self.events.append(
                    {
                        "email_form_resubmit": bool(result.get("ok")),
                        "at_seconds": round(elapsed, 2),
                    }
                )
            api.time.sleep(0.5)
        self.events.append(
            {
                "after_email": self.safe_page(last_state),
                "elapsed_seconds": round(api.time.monotonic() - started, 2),
                "result": "timeout_still_login_shell",
            }
        )
        return "login_shell", last_state


    def submit_password(self, state: dict[str, api.Any]) -> tuple[str, dict[str, api.Any]]:
        self.events.append({"password_page": self.safe_page(state)})
        if not self.args.allow_password:
            if self.args.allow_email_otp:
                network_start = len(self.network.events)
                self.otp_after_ts = api.time.time()
                result = api._click_passwordless_signup_if_present(self.driver)
                safe_result = {
                    "ok": bool(result.get("ok")),
                    "reason": api._clean(result.get("reason")),
                    "name": api._clean(result.get("name")),
                    "value": api._clean(result.get("value")),
                    "text": api._clean(result.get("text")),
                }
                self.events.append({"passwordless_fallback": safe_result})
                if result.get("ok"):
                    page_class, next_state, elapsed = self.wait_until_not(
                        "password_login",
                        30,
                    )
                    self.events.append(
                        {
                            "after_passwordless_fallback": self.safe_page(next_state),
                            "elapsed_seconds": round(elapsed, 2),
                            "network": self.network.snapshot(network_start),
                        }
                    )
                    return page_class, next_state
            return "password_login", state
        network_start = len(self.network.events)
        self.otp_after_ts = api.time.time()
        password_mode = (
            "random_wrong" if self.args.use_random_wrong_password else "saved"
        )
        password_value = self.password
        if self.args.use_random_wrong_password:
            password_value = "T3st!" + api.secrets.token_urlsafe(24)
            if password_value == self.password:
                password_value += "x"
        api._submit_saved_login_password(self.driver, self.email, password_value)
        password_value = ""
        self.password = ""
        self.result["password_submitted"] = True
        page_class, next_state, elapsed = self.wait_until_not(
            "password_login",
            int(self.args.password_wait),
        )
        safe = self.safe_page(next_state)
        if page_class == "password_login" and not safe.get("error_kinds"):
            password_result = "timeout_still_password_page"
        elif "password_rejected" in safe.get("error_kinds", []):
            password_result = "rejected"
        elif page_class != "password_login":
            password_result = f"advanced_to_{page_class}"
        else:
            password_result = "visible_error"
        self.result["password_result"] = password_result
        self.events.append(
            {
                "after_password": safe,
                "password_result": password_result,
                "password_mode": password_mode,
                "elapsed_seconds": round(elapsed, 2),
                "network": self.network.snapshot(network_start),
                "otp_window_started": bool(self.otp_after_ts),
            }
        )
        if (
            self.args.use_random_wrong_password
            and self.args.allow_email_otp
            and page_class == "password_login"
        ):
            self.otp_after_ts = api.time.time()
            fallback = api._click_passwordless_signup_if_present(self.driver)
            safe_fallback = {
                "ok": bool(fallback.get("ok")),
                "reason": api._clean(fallback.get("reason")),
                "name": api._clean(fallback.get("name")),
                "value": api._clean(fallback.get("value")),
                "text": api._clean(fallback.get("text")),
            }
            self.events.append({"wrong_password_email_fallback": safe_fallback})
            if fallback.get("ok"):
                page_class, next_state, fallback_elapsed = self.wait_until_not(
                    "password_login",
                    30,
                )
                self.events.append(
                    {
                        "after_wrong_password_fallback": self.safe_page(next_state),
                        "elapsed_seconds": round(fallback_elapsed, 2),
                    }
                )
        return page_class, next_state
