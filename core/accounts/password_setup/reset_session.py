"""在本轮认证会话中准备密码重置页面。"""

from __future__ import annotations


def _restore_reset_cookies(state, session):
    from core.auth.protocol.auth_errors import _reraise_control
    from core.auth.protocol.session_state_steps import _restore_cookies

    try:
        _restore_cookies(session, state.cached)
    except ValueError as exc:
        _reraise_control(exc)
        # Cookie 校验失败不属于设备画像不兼容，不能触发普通身份的二次预检。
        raise state.entry.ProtocolPasswordResetError(
            "password_reset_session_invalid", "已保存的登录会话 Cookie 无效",
            stage="password_reset", cause_code="cached_session_invalid",
        ) from None


def prepare_reset_session(state):
    from core import db
    from core.storage.accounts import device_profiles, protocol_sessions

    if (
        not state.replay_snapshot
        and state.refresh_before_reset
        and (state.entry._session_stale(state.account) or not state.entry._has_login_cookies(state.cached))
    ):
        state.note("refresh_at", "改密前建立完整登录上下文，取得可重置的会话", state="running")
        refreshed_context = {}
        failure = state.entry._refresh_before_reset(
            state.email,
            proxy=state.proxy,
            proxy_supplier=state.proxy_supplier,
            account=state.account,
            refresh_driver=state.refresh_driver,
            authenticated_context=refreshed_context,
        )
        if failure is not None:
            state.note(
                "refresh_at",
                str(failure.get("message") or "改密前刷新会话失败"),
                state="failed",
                cause_code=failure.get("cause_code") or failure.get("error_code"),
            )
            return failure
        state.note("refresh_at", "改密前登录上下文已就绪", state="success")
        state.account = db.get_account_by_email(state.email) or state.account
        state.cached = refreshed_context or protocol_sessions.load_session(state.account_id, state.email) or {}
        remembered = device_profiles.load_profile(state.account_id, state.email) or {}
        state.identity = state.entry._select_reset_identity(remembered, state.cached)
    if state.replay_snapshot:
        from core.accounts.device_replay import preflight_replayed_session

        state.session, authorize = preflight_replayed_session(
            state.email,
            state.proxy,
            state.replay_snapshot,
            state.checkpoint,
            account=state.account,
        )
    else:
        session_initializer = None
        if state.cached.get("cookies"):
            session_initializer = lambda session: _restore_reset_cookies(state, session)
        try:
            state.session, authorize = state.entry._network_preflight_with_retry(
                state.email,
                state.proxy,
                proxy_supplier=state.proxy_supplier,
                identity=state.identity,
                session_initializer=session_initializer,
            )
        except ValueError:
            # 旧普通路径允许缺失画像；严格重放不会进入此分支。
            state.session, authorize = state.entry._network_preflight_with_retry(
                state.email,
                state.proxy,
                proxy_supplier=state.proxy_supplier,
                session_initializer=session_initializer,
            )
    if not state.prime_login:
        # 登录后重置必须在同一个已登录/已确认 reset-required 的会话里继续；
        # 额外注入登录页的 auth_page 会让远端判成 invalid_auth_step。
        state.session = state.entry.PasswordResetAuthPageSession(state.session)
    if callable(state.checkpoint):
        state.checkpoint()
    authorize_response = state.session.get(
        authorize,
        headers=state.session.get_auth_navigate_headers(referer="https://chatgpt.com/"),
        allow_redirects=True,
    )
    authorize_landing = str(getattr(authorize_response, "url", "") or "")
    initial_authorize_path = state.entry.urlparse(authorize_landing).path
    parsed_authorize = state.entry.urlparse(authorize_landing)
    if parsed_authorize.hostname == "auth.openai.com" and parsed_authorize.path.rstrip("/") == "/email-verification":
        from core.auth.protocol.auth_steps import _open_offered_password_login

        state.note("password_reset", "授权落在邮箱验证页，先进入已有密码登录入口")
        authorize_landing = _open_offered_password_login(state.session, authorize_landing)
    if state.prime_login:
        state.entry._prime_login_required_reset(
            state.session,
            email=state.email,
            password=state.entry._saved_password(state.account),
            landing=authorize_landing,
        )
        state.note("password_reset", "登录页已确认要求重置密码，继续重置流程")
    reset_response = state.session.get(
        state.entry._RESET_PAGE,
        # 跟随实际授权落点进入重置页。固定伪造登录密码页 Referer 会让
        # 服务端看不到本轮真实导航链，页面虽返回 200，后续 send-otp
        # 仍可能被判定为 invalid_state。
        headers=state.session.get_auth_navigate_headers(referer=authorize_landing),
        allow_redirects=True,
    )
    state.entry.check_reset_page_response(reset_response)
    state.note(
        "password_reset",
        "已请求密码重置页面",
        authorize_status=getattr(authorize_response, "status_code", None),
        authorize_path=initial_authorize_path,
        password_entry_path=state.entry.urlparse(authorize_landing).path,
        reset_status=getattr(reset_response, "status_code", None),
        reset_path=state.entry.urlparse(str(getattr(reset_response, "url", "") or "")).path,
        restored_login_cookies=state.entry._has_login_cookies(state.cached),
        auth_page_present=bool(getattr(state.session, "_auth_page", False)),
    )
    # 本轮已选中的设备交给后续重新认证，旧认证 Cookie 不作为新会话保存。
    if getattr(state.session, "device_id", None) and isinstance(getattr(state.session, "browser_profile", None), dict):
        state.identity = {"device_id": state.session.device_id, "browser_profile": dict(state.session.browser_profile)}
