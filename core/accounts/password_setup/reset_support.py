# -*- coding: utf-8 -*-
"""协议密码重置的页面适配、密码生成与原有辅助入口。"""
from __future__ import annotations

import posixpath
import secrets
import string
from urllib.parse import parse_qsl, unquote, urlencode, urlunsplit

from core.accounts.password_setup.reset_errors import ProtocolPasswordResetError as ProtocolPasswordResetError
from core.accounts.password_setup.reset_mailbox import (
    check_reset_mailbox as check_reset_mailbox,
    classify_reset_mailbox_error as classify_reset_mailbox_error,
)
from core.accounts.password_setup.reset_response import (
    check_reset_page_response as check_reset_page_response,
    check_reset_response as check_reset_response,
    reset_send_response_diagnostics as reset_send_response_diagnostics,
)
from core.codex.auth_page import CodexAuthPageSession, _ENTRY_PATH, _trusted_url


_PASSWORD_LENGTH = 14
_PASSWORD_SYMBOLS = string.punctuation
_PASSWORD_ALPHABET = string.ascii_letters + string.digits + _PASSWORD_SYMBOLS


class PasswordResetAuthPageSession(CodexAuthPageSession):
    """改密页面会话：沿用认证页面上下文并补齐可信页面导航参数。"""

    def _navigation_url(self, url: str) -> str:
        auth_page = str(getattr(self, "_auth_page", "") or "")
        if not auth_page:
            return url
        parsed = _trusted_url(url)
        if parsed is None:
            return url
        path = posixpath.normpath("/" + unquote(parsed.path).lstrip("/"))
        if "\\" in path or _ENTRY_PATH.match(path):
            return url
        pairs = parse_qsl(parsed.query, keep_blank_values=True)
        if any(key == "auth_page" for key, _ in pairs):
            return url
        pairs.append(("auth_page", auth_page))
        return urlunsplit(parsed._replace(query=urlencode(pairs, doseq=True)))

    def get(self, url, headers=None, **kwargs):
        """可信页面缺少上下文时传播当前 auth_page，再交给通用适配器观察响应。"""
        return super().get(self._navigation_url(url), headers=headers, **kwargs)


def generate_reset_password(old_password: str = "") -> str:
    """生成独立的 14 位强随机候选密码。"""
    old = str(old_password or "")
    while True:
        chars = [
            secrets.choice(string.ascii_uppercase),
            secrets.choice(string.ascii_lowercase),
            secrets.choice(string.digits),
            secrets.choice(_PASSWORD_SYMBOLS),
        ]
        chars.extend(secrets.choice(_PASSWORD_ALPHABET) for _ in range(_PASSWORD_LENGTH - len(chars)))
        secrets.SystemRandom().shuffle(chars)
        candidate = "".join(chars)
        if candidate != old:
            return candidate


__all__ = [
    "ProtocolPasswordResetError",
    "classify_reset_mailbox_error",
    "check_reset_mailbox",
    "check_reset_response",
    "generate_reset_password",
]
