"""原诊断步骤的职责拆分；全部参数和替换点仍归原入口。"""
from __future__ import annotations
from tools.diagnostics import diagnose_roxy_auth_interface as api

class AuthVerificationMethods:
    def submit_email_otp(self, state: dict[str, api.Any]) -> tuple[str, dict[str, api.Any]]:
        self.events.append({"email_otp_page": self.safe_page(state)})
        if not self.args.allow_email_otp:
            return "email_otp", state
        network_start = len(self.network.events)
        api._install_email_otp_validate_hook(self.driver)
        code = str(
            api.wait_for_otp(
                self.email,
                after_ts=self.otp_after_ts or api.time.time(),
                max_wait=int(self.args.otp_wait),
                poll_interval=3,
                settle_seconds=2,
            )
            or ""
        ).strip()
        if not api.re.fullmatch(r"\d{6}", code):
            raise RuntimeError("email_otp_format_invalid")
        api.clear_otp_inputs(self.driver)
        api.type_otp(self.driver, code, timeout=15)
        code = ""
        api.time.sleep(3)
        submit_result = {"ok": True, "reason": "auto_submit_or_page_advanced"}
        if api._is_email_verification_page(self.driver):
            submit_result = self.strict_submit_email_otp()
        self.result["email_otp_submitted"] = bool(submit_result.get("ok"))
        otp_result = api._wait_after_email_otp_submit(self.driver, timeout=45)
        page_class, next_state, elapsed = self.wait_until_not("email_otp", 10)
        self.events.append(
            {
                "after_email_otp": self.safe_page(next_state),
                "otp_result": api._clean(otp_result),
                "submit": submit_result,
                "elapsed_seconds": round(elapsed, 2),
                "network": self.network.snapshot(network_start),
            }
        )
        return page_class, next_state


    def submit_totp(self, state: dict[str, api.Any]) -> tuple[str, dict[str, api.Any]]:
        self.events.append({"totp_page": self.safe_page(state)})
        if not self.args.allow_totp:
            return "totp", state
        network_start = len(self.network.events)
        api._submit_saved_login_totp(self.driver, self.email, self.totp_secret)
        self.totp_secret = ""
        self.result["totp_submitted"] = True
        page_class, next_state, elapsed = self.wait_until_not("totp", 45)
        self.events.append(
            {
                "after_totp": self.safe_page(next_state),
                "elapsed_seconds": round(elapsed, 2),
                "network": self.network.snapshot(network_start),
            }
        )
        return page_class, next_state


    def fetch_session(self) -> None:
        try:
            session = api.fetch_chatgpt_session(
                self.driver,
                timeout=60,
                auto_jump_wait=8,
            )
            has_token = bool(
                session.get("accessToken")
                or session.get("access_token")
                or session.get("token")
            )
            self.result["session_access_token_present"] = has_token
            self.events.append(
                {"session_fetch": "completed", "access_token_present": has_token}
            )
        except Exception as exc:
            self.events.append({"session_fetch_error_type": type(exc).__name__})
