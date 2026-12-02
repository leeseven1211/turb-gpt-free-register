"""注册外围的安全失败事实；不参与请求、认证分支或重试决策。"""
from __future__ import annotations

import logging

from core.network.response_diagnostics import auth_error_from_body
from core.registration.route_recovery import registration_request_diagnostics, registration_request_operation


_EXCEPTION_TYPES = frozenset({
    "Exception", "RuntimeError", "ValueError", "TypeError", "KeyError", "AttributeError",
    "OSError", "TimeoutError", "ConnectionError", "ConnectionResetError", "ConnectionAbortedError",
    "ConnectionRefusedError", "BrokenPipeError", "HTTPError", "RequestException", "Timeout",
    "ConnectTimeout", "ReadTimeout", "ProxyError", "SSLError", "TlsError", "ProxyConnectionError",
    "JSONDecodeError", "ProtocolOssRequestUnknown", "ModuleNotFoundError", "ImportError", "EmailButlerClientError",
    "GenericApiMailError",
})
_STAGES = frozenset({
    "browser", "submit_email", "auth_redirect", "password", "login_password", "email_otp", "profile", "token",
})


def _exception_chain(error: BaseException) -> list[BaseException]:
    chain = []
    while isinstance(error, BaseException) and len(chain) < 8 and not any(error is item for item in chain):
        chain.append(error)
        error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
    return chain


def _exception_type(error: BaseException) -> str:
    name = type(error).__name__
    return name if name in _EXCEPTION_TYPES else "Exception"


def _operation(method: str, url: object) -> str:
    """URL 只用于匹配固定类别；地址、参数和凭据均不进入诊断。"""
    operation = registration_request_operation(method, url)
    return "password_submit" if operation in {"password_create", "password_verify"} else operation or "other"


class RegistrationFailureDiagnostics:
    """在当前执行内关联请求异常对象，只导出固定字段和枚举。"""

    def __init__(self):
        self.stage = "browser"
        self.last_confirmed_stage = ""
        self.otp_received = False
        self.profile_confirmed = False
        self.sequence = 0
        self._response_count = 0
        self._events: list[tuple[int, dict, BaseException | None]] = []
        self._bound: list[tuple[BaseException, dict]] = []

    def progress(self, stage: str, state: str) -> None:
        if stage not in _STAGES:
            return
        self.stage = stage
        if state == "success":
            self.last_confirmed_stage = stage
        if stage == "profile" and state == "success":
            self.profile_confirmed = True

    def received_otp(self) -> None:
        self.otp_received = True

    def observe_request(self, method: str, url: object, *, response=None, error=None, stream=False) -> None:
        operation = _operation(method, url)
        status = getattr(response, "status_code", None) if response is not None else None
        status = status if type(status) is int and 100 <= status <= 599 else None
        auth_error = {}
        if not stream and operation not in {"other", "preauth", "callback", "session"} and status is not None and status >= 400:
            try:
                auth_error = auth_error_from_body(response.text)
            except Exception:
                # 正文不可读时仍保留已确认的端点类别与状态码。
                pass
        data = {
            "operation": operation, "http_status": status, "auth_error": auth_error,
            "failure_kind": "transport_error" if error is not None else "http_error" if status is not None and status >= 400 else "unknown",
            **registration_request_diagnostics(method, url),
        }
        self.sequence += 1
        if status is not None:
            self._response_count += 1
        self._events.append((self.sequence, data, error))
        self._events = self._events[-16:]

    def bind_failure(self, error: BaseException, operation: str, since: int | None) -> None:
        """只有原动作实际抛出的同一异常才能关联该动作的最后错误响应。"""
        data = {"operation": operation, "http_status": None, "auth_error": {}, "failure_kind": "unknown"}
        if self._events:
            sequence, observed, request_error = self._events[-1]
            if since is not None and sequence > since and observed["operation"] == operation and (
                request_error is not None or observed["failure_kind"] == "http_error"
            ):
                data = dict(observed)
        self._bound.append((error, data))
        self._bound = self._bound[-8:]

    def failure(self, error: BaseException) -> dict:
        chain = _exception_chain(error)
        selected = None
        fallback = None
        for cause in chain:
            if self.stage == "email_otp" and not self.otp_received:
                from core.email.email_butler.client import EmailButlerClientError
                from core.email.generic_api.client import GenericApiMailError
                from core.operations.errors import safe_registration_diagnostics

                if isinstance(cause, EmailButlerClientError):
                    # 只读取最终异常链中的邮箱事实，不用当前阶段或较早请求猜测未收信。
                    no_mail = cause.error_code == "inbound_code_timeout" and cause.status_code in {None, 408}
                    selected = safe_registration_diagnostics({
                        "operation": "mailbox_wait", "http_status": cause.status_code, "auth_error": {},
                        "failure_kind": "no_mail" if no_mail else "mailbox_error",
                        "mailbox_error_code": "" if cause.error_code == "inbound_code_timeout" else cause.error_code,
                    })
                    break
                if isinstance(cause, GenericApiMailError):
                    # 只依据最终取码异常的固定代码，不把读取错误推断为未收到验证码。
                    selected = safe_registration_diagnostics({
                        "operation": "mailbox_wait", "auth_error": {},
                        "failure_kind": "no_mail" if cause.error_code == "email_otp_no_mail" else "mailbox_error",
                        "mailbox_error_code": cause.error_code,
                    })
                    break
            selected = next((data for _, data, observed in reversed(self._events) if observed is cause), None)
            if selected is not None:
                break
            bound = next((data for observed, data in reversed(self._bound) if observed is cause), None)
            if bound is not None:
                if bound["failure_kind"] != "unknown":
                    selected = bound
                    break
                if fallback is None:
                    fallback = bound
        if selected is None:
            # 预认证可能把网络异常吞掉后返回 False；全程没有任何 HTTP 响应才
            # 能把这类最终失败归为传输，不能拿早期拒绝或瞬时错误代替最终原因。
            only_transport = self._events and self._response_count == 0 and all(row[2] is not None for row in self._events)
            selected = dict(self._events[-1][1]) if only_transport else fallback or {
                "operation": "session" if self.profile_confirmed else "other",
                "http_status": None, "auth_error": {},
                "failure_kind": "missing_session" if self.profile_confirmed else "unknown",
            }
        return {
            **selected,
            "exception_type": _exception_type(error),
            "exception_chain": [_exception_type(cause) for cause in chain],
            "failure_stage": self.stage, "last_confirmed_stage": self.last_confirmed_stage,
            "otp_received": self.otp_received, "profile_confirmed": self.profile_confirmed,
        }



def registration_observed_driver(driver: str | None, existing_password: object) -> str | None:
    """已带原密码时，Rust 注册入口沿现有契约转交 proto2。"""
    if driver == "sentinel_rs" and isinstance(existing_password, str) and existing_password.strip():
        return "protocol_oss_2"
    return driver


def collect_terminal_diagnostic(result, *, status, driver, route_attempt_no=None, error=None):
    """诊断整理失败时继续使用原终态和已有证据。"""
    try:
        from core.operations.diagnostics.adapters.registration import (
            registration_diagnostic_source, registration_observation,
        )

        observation = registration_observation(
            result, status=status, driver=driver, route_attempt_no=route_attempt_no, error=error,
        )
        return observation, registration_diagnostic_source(observation, driver)
    except Exception as exc:
        logging.getLogger(__name__).warning("注册终态诊断整理失败：%s", type(exc).__name__)
        return None, None
