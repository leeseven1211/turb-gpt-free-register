"""原诊断步骤的职责拆分；全部参数和替换点仍归原入口。"""
from __future__ import annotations
from tools.diagnostics import diagnose_roxy_auth_interface as api

class AuthPageMethods:
    def page_class(self, state: dict[str, api.Any] | None = None) -> str:
        state = state or api._login_challenge_state(self.driver)
        # /mfa-challenge 同样使用 one-time-code 输入框。必须先判明确的
        # Authenticator/MFA，再使用通用邮箱 OTP 识别，否则会白等邮件。
        if api._is_totp_login_page(self.driver, state):
            return "totp"
        if api._is_email_verification_page(self.driver):
            return "email_otp"
        if api._is_login_password_page(self.driver):
            return "password_login"
        if api._is_login_advanced(self.driver, state):
            return "advanced"
        if api._path(state.get("url")) == "/auth/login":
            return "login_shell"
        return "unknown"


    def safe_page(self, state: dict[str, api.Any] | None = None) -> dict[str, api.Any]:
        state = state or api._login_challenge_state(self.driver)
        combined = (
            " ".join(str(item) for item in (state.get("errors") or []))
            + " "
            + str(state.get("text") or "")
        ).lower()
        error_kinds = []
        if any(marker in combined for marker in api._PASSWORD_REJECTED_MARKERS):
            error_kinds.append("password_rejected")
        if state.get("errors"):
            error_kinds.append("visible_error")
        if any(
            str(item.get("ariaInvalid") or "").lower() == "true"
            for item in (state.get("inputs") or [])
        ):
            error_kinds.append("aria_invalid")
        inputs = [
            {
                key: api._clean(item.get(key))
                for key in (
                    "type",
                    "name",
                    "id",
                    "autocomplete",
                    "inputmode",
                    "ariaInvalid",
                )
                if item.get(key)
            }
            for item in (state.get("inputs") or [])[:20]
        ]
        buttons = [
            {
                key: api._clean(item.get(key))
                for key in (
                    "tag",
                    "type",
                    "name",
                    "value",
                    "aria",
                    "testid",
                    "action",
                    "text",
                )
                if item.get(key)
            }
            for item in (state.get("buttons") or [])[:20]
        ]
        return {
            "path": api._path(state.get("url")),
            "page_class": self.page_class(state),
            "inputs": inputs,
            "buttons": buttons,
            "error_kinds": sorted(set(error_kinds)),
        }


    def wait_until_not(self, current_class: str, timeout: int) -> tuple[str, dict, float]:
        started = api.time.monotonic()
        last_state: dict[str, api.Any] = {}
        while api.time.monotonic() - started < timeout:
            try:
                last_state = api._login_challenge_state(self.driver)
                page_class = self.page_class(last_state)
                safe = self.safe_page(last_state)
                if page_class != current_class or safe.get("error_kinds"):
                    return page_class, last_state, api.time.monotonic() - started
            except Exception:
                pass
            api.time.sleep(0.5)
        try:
            last_state = api._login_challenge_state(self.driver)
        except Exception:
            last_state = {}
        return self.page_class(last_state), last_state, api.time.monotonic() - started


    def wait_for_one_of(self, classes: set[str], timeout: int) -> tuple[str, dict, float]:
        started = api.time.monotonic()
        last_state: dict[str, api.Any] = {}
        while api.time.monotonic() - started < timeout:
            try:
                last_state = api._login_challenge_state(self.driver)
                page_class = self.page_class(last_state)
                if page_class in classes:
                    return page_class, last_state, api.time.monotonic() - started
            except Exception:
                pass
            api.time.sleep(0.5)
        try:
            last_state = api._login_challenge_state(self.driver)
        except Exception:
            last_state = {}
        return self.page_class(last_state), last_state, api.time.monotonic() - started


    def strict_submit_email_otp(self) -> dict[str, api.Any]:
        try:
            result = self.driver.execute_script(
                r"""
                const visible = el => !!el && !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length)
                  && getComputedStyle(el).visibility !== 'hidden' && getComputedStyle(el).display !== 'none'
                  && !el.disabled && String(el.getAttribute('aria-disabled') || '').toLowerCase() !== 'true';
                const inputs = [...document.querySelectorAll('input')].filter(visible).filter(el => {
                  const attrs = [el.type, el.name, el.id, el.autocomplete, el.inputMode, el.getAttribute('aria-label')].join(' ').toLowerCase();
                  return /one-time|otp|code|numeric|tel/.test(attrs);
                });
                if (inputs.length !== 1) return {ok:false, reason:'otp_input_count_' + inputs.length};
                const form = inputs[0].closest('form');
                if (!form) return {ok:false, reason:'otp_form_missing'};
                const submitters = [...form.querySelectorAll('button,input[type="submit"]')].filter(visible);
                const validators = submitters.filter(el =>
                  String(el.getAttribute('name') || '').toLowerCase() === 'intent'
                  && String(el.getAttribute('value') || '').toLowerCase() === 'validate'
                );
                const submitter = validators.length === 1
                  ? validators[0]
                  : submitters.length === 1
                    ? submitters[0]
                    : null;
                if (!submitter) return {
                  ok:false,
                  reason:'otp_validate_submitter_count_' + validators.length + '_all_' + submitters.length
                };
                if (typeof form.requestSubmit === 'function') form.requestSubmit(submitter);
                else form.dispatchEvent(new Event('submit', {bubbles:true, cancelable:true}));
                return {ok:true, reason:'otp_form_request_submit', name:submitter.name || '', value:submitter.value || ''};
                """
            ) or {"ok": False, "reason": "empty_result"}
            return {
                "ok": bool(result.get("ok")),
                "reason": api._clean(result.get("reason")),
                "name": api._clean(result.get("name")),
                "value": api._clean(result.get("value")),
            }
        except Exception as exc:
            return {"ok": False, "reason": type(exc).__name__}
