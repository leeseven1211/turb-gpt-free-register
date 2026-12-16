"""认证回调交接与本次挑战完成事实。"""
from __future__ import annotations
from contextvars import ContextVar
from core.auth.protocol.auth_errors import ProtocolV2AuthError
from core.auth.protocol.openai_auth import AccountUnusableError

_AT_CALLBACK_CONTEXT: ContextVar[dict | None] = ContextVar("at_callback_recovery", default=None)


def _record_completed(session, challenge: str) -> None:
    context = _AT_CALLBACK_CONTEXT.get()
    if context is None:
        return
    if context.get("session") != id(session):
        context.update(session=id(session), challenge_chain=[])
    chain = context["challenge_chain"]
    if challenge not in chain:
        chain.append(challenge)


def _callback_facts(context: dict | None) -> dict:
    if context is None:
        return {}
    chain = list(context.get("challenge_chain") or [])
    return {
        "challenge_chain": chain,
        "email_otp_status": "success" if "email_otp" in chain else "skipped",
        "mfa_status": "success" if "totp" in chain else "skipped",
        **({"password_auth_status": "verified"} if "password" in chain else {}),
    }


def _follow_and_fetch(session, continue_url: str, *, referer: str) -> dict:
    from core.auth.protocol import auth_steps

    context = _AT_CALLBACK_CONTEXT.get()
    if context is not None:
        from core.accounts.liveness.protocol.callback import CallbackRecoveryError, complete_callback

        try:
            return complete_callback(
                session, continue_url, referer=referer,
                email=context["email"], checkpoint=context.get("checkpoint"),
            )
        except CallbackRecoveryError as exc:
            error = ProtocolV2AuthError(
                exc.code, category=exc.category, retryable=exc.retryable,
                roxy_fallback_allowed=False,
                response_observed=bool(exc.diagnostics.get("response_observed")),
            )
            error.diagnostics = dict(exc.diagnostics)
            raise error from exc
    if not continue_url:
        raise ProtocolV2AuthError("auth_page_unknown", category="response", roxy_fallback_allowed=True)
    try:
        auth_steps.follow_oauth_callback(session, continue_url, referer=referer)
        return auth_steps.fetch_session(session)
    except AccountUnusableError:
        raise
    except Exception as exc:
        raise ProtocolV2AuthError(
            "oauth_callback_failed",
            category="network",
            retryable=True,
            roxy_fallback_allowed=True,
        ) from exc
