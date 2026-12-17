# -*- coding: utf-8 -*-
"""无版本协议登录共用步骤；不拥有账号任务或刷新状态机。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from core.auth.protocol.session import BrowserSession

@dataclass(frozen=True)
class WarmProtocolLoginContextDependencies:
    """Capabilities resolved by the domain at this invocation."""
    _clear_optional_bootstrap_circuit: Any
    _protocol_cfg: Any
    get_providers: Any
    human_delay: Any
    network_preflight: Any
    probe_auth_session: Any


def _warm_protocol_login_context(session: BrowserSession, *, _deps: WarmProtocolLoginContextDependencies) -> None:
    """按真实登录页顺序建立 Cookie、动态 build 与匿名 NextAuth 上下文。"""
    _clear_optional_bootstrap_circuit = _deps._clear_optional_bootstrap_circuit
    _protocol_cfg = _deps._protocol_cfg
    get_providers = _deps.get_providers
    human_delay = _deps.human_delay
    network_preflight = _deps.network_preflight
    probe_auth_session = _deps.probe_auth_session
    network_preflight(session)
    human_delay("navigate")
    if getattr(_protocol_cfg, "CHATGPT_ANON_BOOTSTRAP_ENABLED", True):
        from core.auth.protocol.chatgpt_bootstrap import anonymous_bootstrap

        anonymous_bootstrap(
            session,
            strict=bool(getattr(_protocol_cfg, "CHATGPT_BOOTSTRAP_STRICT", False)),
        )
        human_delay("navigate")
    # best-effort bootstrap 的非关键接口不能阻断正式认证链；随后复现
    # 成功浏览器样本的 providers → session → CSRF → session 顺序。
    _clear_optional_bootstrap_circuit(session)
    get_providers(session)
    probe_auth_session(session)


@dataclass(frozen=True)
class ClearOptionalBootstrapCircuitDependencies:
    """Capabilities resolved by the domain at this invocation."""
    pass


def _clear_optional_bootstrap_circuit(session: BrowserSession, *, _deps: ClearOptionalBootstrapCircuitDependencies) -> None:
    """Clear a best-effort bootstrap circuit without replacing the cookie jar."""
    reset = getattr(session, "reset_circuit_breaker", None)
    if callable(reset):
        reset()
        return
    if getattr(session, "blocked_until", 0.0):
        session.blocked_until = 0.0
        session.blocked_reason = ""


@dataclass(frozen=True)
class WarmAuthenticatedSessionDependencies:
    """Capabilities resolved by the domain at this invocation."""
    _clear_optional_bootstrap_circuit: Any
    logger: Any
    _reraise_control: Any


def _warm_authenticated_session(session: BrowserSession, access_token: str, *, _deps: WarmAuthenticatedSessionDependencies) -> None:
    """Warm the authenticated HTTP session; optional failures stay non-fatal."""
    _clear_optional_bootstrap_circuit = _deps._clear_optional_bootstrap_circuit
    logger = _deps.logger
    _reraise_control = _deps._reraise_control
    if not str(access_token or "").strip():
        return
    from core.auth.protocol.chatgpt_bootstrap import authenticated_bootstrap

    primary = None
    try:
        authenticated_bootstrap(session, access_token, strict=False)
    except Exception as exc:
        primary = exc
        _reraise_control(exc)
        logger.warning(
            "[Recent Login] 登录态预热失败，继续正式认证链：%s: %s",
            type(exc).__name__,
            str(exc)[:180],
        )
    finally:
        try:
            _clear_optional_bootstrap_circuit(session)
        except Exception as cleanup:
            if primary is not None:
                _reraise_control(primary)
            _reraise_control(cleanup)
            raise


@dataclass(frozen=True)
class SessionIdentityPayloadDependencies:
    """Capabilities resolved by the domain at this invocation."""
    pass


def _session_identity_payload(session: BrowserSession, *, _deps: SessionIdentityPayloadDependencies) -> dict | None:
    """Carry the stable account identity into a fresh cookie session."""
    device_id = str(getattr(session, "device_id", "") or "").strip()
    browser_profile = getattr(session, "browser_profile", None)
    if not device_id or not isinstance(browser_profile, dict):
        return None
    return {
        "device_id": device_id,
        "identity_id": getattr(session, "protocol_identity_id", None),
        "profile_ref": getattr(session, "protocol_profile_ref", None),
        "profile_version": getattr(session, "protocol_profile_version", None),
        "browser_profile": dict(browser_profile),
    }


@dataclass(frozen=True)
class NetworkPreflightWithRetryDependencies:
    """Capabilities resolved by the domain at this invocation."""
    time: Any
    BrowserSession: Any
    _is_retryable_network_error: Any
    _warm_protocol_login_context: Any
    get_csrf_token: Any
    human_delay: Any
    logger: Any
    probe_auth_session: Any
    signin_openai: Any
    _reraise_control: Any


def _close_failed_session(session, primary, *, _reraise_control):
    """关闭失败会话时，原控制异常优先于收尾异常。"""
    try:
        session.session.close()
    except Exception as cleanup:
        if primary is not None:
            _reraise_control(primary)
        _reraise_control(cleanup)


def _network_preflight_with_retry(
    email: str,
    proxy: str | None,
    max_attempts: int = 4,
    *,
    proxy_supplier: Callable[[int], str | None] | None = None,
    identity=None,
    context_recorder=None,
    on_preflight_failure: Callable[[BaseException], None] | None = None,
    session_initializer: Callable[[BrowserSession], None] | None = None,
    _deps: NetworkPreflightWithRetryDependencies,
) -> tuple[BrowserSession, str]:
    """页面/匿名态预热 → CSRF → Signin；每轮建新会话并可换新代理。

    /api/auth/providers 只是 NextAuth 的能力发现接口，登录流程并不依赖它；
    该接口又更容易被 Cloudflare 单独拦截，因此查活刷新 AT 时直接从 CSRF 开始。
    """
    time = _deps.time
    BrowserSession = _deps.BrowserSession
    _is_retryable_network_error = _deps._is_retryable_network_error
    _warm_protocol_login_context = _deps._warm_protocol_login_context
    get_csrf_token = _deps.get_csrf_token
    human_delay = _deps.human_delay
    logger = _deps.logger
    probe_auth_session = _deps.probe_auth_session
    signin_openai = _deps.signin_openai
    _reraise_control = _deps._reraise_control
    from core.network.at_transport_recovery import current_scope

    if current_scope() is not None:
        # AT 的请求层负责原线恢复，跨线路重启统一由独立 AT worker 管理。
        max_attempts = 1
    session: BrowserSession | None = None
    last_exc: BaseException | None = None
    for attempt in range(1, max_attempts + 1):
        if session is not None:
            if context_recorder is not None:
                context_recorder.finish_session(
                    session,
                    status="rotated",
                    result_code="network_preflight_retry",
                )
            _close_failed_session(session, last_exc, _reraise_control=_reraise_control)
        selected_proxy = proxy_supplier(attempt) if proxy_supplier is not None else proxy
        # 直连没有可轮换的出口。重复创建会话只会再次撞同一个 Auth
        # 边缘路由，并把一次确定性的线路拒绝放大成四次失败。
        attempt_limit = attempt if not str(selected_proxy or "").strip() else max_attempts
        # 空字符串是账号代理服务明确选择“直连”，不能转成 None 后又静默回退 PROXY_POOL。
        session_kwargs = {"proxy": selected_proxy}
        if identity is not None:
            session_kwargs["identity"] = identity
        session = BrowserSession(**session_kwargs)
        if session_initializer is not None:
            try:
                session_initializer(session)
            except BaseException as exc:
                _close_failed_session(session, exc, _reraise_control=_reraise_control)
                _reraise_control(exc)
                raise
        if context_recorder is not None:
            context_recorder.open_protocol_session(session, route_attempt_no=attempt)
        logger.info(
            "[查活] 会话创建完成：proxy=%s device_id=已隐藏（网络预检第 %s/%s 次）",
            session.proxy or "配置随机/直连", attempt, attempt_limit,
        )
        try:
            _warm_protocol_login_context(session)
            csrf = get_csrf_token(session)
            human_delay("api")
            probe_auth_session(session)
            authorize_url = signin_openai(session, csrf, email)
            return session, authorize_url
        except Exception as exc:
            last_exc = exc
            try:
                _reraise_control(exc)
            except Exception:
                _close_failed_session(session, exc, _reraise_control=_reraise_control)
                raise
            if callable(on_preflight_failure):
                try:
                    on_preflight_failure(exc)
                except Exception as observer_error:
                    _close_failed_session(session, observer_error, _reraise_control=_reraise_control)
                    raise
            if attempt >= attempt_limit or not _is_retryable_network_error(exc):
                _close_failed_session(session, exc, _reraise_control=_reraise_control)
                raise
            logger.warning(
                "[查活] 网络预检失败（%s/%s），%s：%s",
                attempt, attempt_limit,
                "释放当前线路并换新代理重试" if proxy_supplier is not None else "同一线路创建新会话重试",
                str(exc)[:200],
            )
            time.sleep(2)
    raise RuntimeError(f"网络预检多次失败：{last_exc}")
