# -*- coding: utf-8 -*-
"""Codex workspace 目标 scope 与凭证归属校验。

注册调用不设置目标时保持旧行为。账号任务设置目标后，OAuth 的所有凭证保存
入口都必须经过本模块校验，避免 callback 或远端回执把其他 workspace 的凭证
写入当前账号。
"""
from __future__ import annotations

import base64
import contextvars
import json
from contextlib import contextmanager
from functools import wraps
from typing import Any, Iterator

from core.codex.credential_identity import parse_credential_identity


_TARGET = contextvars.ContextVar("codex_workspace_target", default=None)
_PERSONAL_CANDIDATE = contextvars.ContextVar(
    "codex_personal_workspace_candidate", default=None
)


class CodexWorkspaceError(RuntimeError):
    """Codex workspace 目标无法确认或与真实凭证不一致。"""

    def __init__(self, code: str, message: str):
        self.code = str(code)
        self.message = str(message)
        super().__init__(self.message)


def current_workspace_target() -> dict | None:
    """返回当前调用链继承的 workspace 目标。"""
    target = _TARGET.get()
    return dict(target) if isinstance(target, dict) else None


@contextmanager
def workspace_target_scope(target: dict | None) -> Iterator[dict | None]:
    """建立 workspace 目标 scope；嵌套传 None 时继承外层目标。"""
    parent = _TARGET.get()
    inherited = parent if target is None else target
    if inherited is not None and not isinstance(inherited, dict):
        raise CodexWorkspaceError(
            "codex_workspace_unconfirmed",
            "Codex workspace 目标格式无效，无法确认授权归属",
        )
    target_token = _TARGET.set(dict(inherited) if isinstance(inherited, dict) else None)
    candidate_token = None
    if target is not None:
        candidate_token = _PERSONAL_CANDIDATE.set(None)
    try:
        yield current_workspace_target()
    finally:
        _TARGET.reset(target_token)
        if candidate_token is not None:
            _PERSONAL_CANDIDATE.reset(candidate_token)


def workspace_scoped(func):
    """让 OAuth 入口建立可递归继承的 workspace 目标 scope。"""

    @wraps(func)
    def wrapped(*args, **kwargs):
        target = kwargs.get("workspace_target")
        with workspace_target_scope(target):
            return func(*args, **kwargs)

    return wrapped


def confirm_workspace_candidate(workspace_id: str, *, structure: str) -> None:
    """记录本轮已从 Auth 元数据明确确认的 personal workspace 候选。"""
    target = current_workspace_target()
    if not target or target.get("kind") != "personal":
        return
    normalized = str(structure or "").strip().lower()
    candidate = str(workspace_id or "").strip()
    if normalized != "personal" or not candidate:
        return
    _PERSONAL_CANDIDATE.set({"workspace_id": candidate, "structure": "personal"})


def confirmed_workspace_candidate() -> dict | None:
    """供协议 kernel 读取本轮确认结果；不暴露 token 或其他会话字段。"""
    candidate = _PERSONAL_CANDIDATE.get()
    return dict(candidate) if isinstance(candidate, dict) else None


def _decode_jwt_payload(token: Any) -> dict:
    if not isinstance(token, str) or not token.strip():
        return {}
    parts = token.split(".")
    if len(parts) < 2:
        return {}
    try:
        padding = "=" * (-len(parts[1]) % 4)
        value = base64.urlsafe_b64decode(parts[1] + padding)
        payload = json.loads(value.decode("utf-8"))
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def _token_identities(storage: dict) -> tuple[list[str], list[str]]:
    account_ids = []
    emails = []
    for token_name in ("id_token", "access_token"):
        claims = _decode_jwt_payload(storage.get(token_name))
        auth = claims.get("https://api.openai.com/auth")
        auth = auth if isinstance(auth, dict) else {}
        profile = claims.get("https://api.openai.com/profile")
        profile = profile if isinstance(profile, dict) else {}
        account_id = str(
            auth.get("chatgpt_account_id")
            or claims.get("https://api.openai.com/auth.chatgpt_account_id")
            or claims.get("chatgpt_account_id")
            or ""
        ).strip()
        email = str(claims.get("email") or profile.get("email") or "").strip().lower()
        if account_id:
            account_ids.append(account_id)
        if email:
            emails.append(email)
    return account_ids, emails


def validate_codex_credential(storage: dict, email: str) -> bool:
    """按当前目标校验真实 token、工作区、邮箱和显式成员归属。"""
    target = current_workspace_target()
    if target is None:
        return True
    if not isinstance(storage, dict):
        raise CodexWorkspaceError(
            "codex_workspace_unconfirmed", "Codex 凭证不是可校验的对象"
        )

    token_account_ids, token_emails = _token_identities(storage)
    storage_account_id = str(storage.get("account_id") or "").strip()
    expected_email = str(email or "").strip().lower()
    stored_email = str(storage.get("email") or "").strip().lower()
    if not token_account_ids or not storage_account_id:
        raise CodexWorkspaceError(
            "codex_workspace_unconfirmed",
            "Codex 凭证缺少真实 token 的 chatgpt_account_id",
        )
    if len(set(token_account_ids)) != 1:
        raise CodexWorkspaceError(
            "codex_workspace_mismatch",
            "Codex id_token 与 access_token 的 workspace 不一致",
        )
    if len(set(token_emails)) > 1:
        raise CodexWorkspaceError(
            "codex_workspace_mismatch",
            "Codex id_token 与 access_token 的邮箱不一致",
        )
    token_account_id = token_account_ids[0]
    token_email = token_emails[0] if token_emails else ""
    if token_account_id != storage_account_id:
        raise CodexWorkspaceError(
            "codex_workspace_mismatch",
            "Codex token 的 chatgpt_account_id 与凭证 account_id 不一致",
        )
    if token_email and expected_email and token_email != expected_email:
        raise CodexWorkspaceError(
            "codex_workspace_mismatch",
            "Codex token 邮箱与任务邮箱不一致",
        )
    if stored_email and expected_email and stored_email != expected_email:
        raise CodexWorkspaceError(
            "codex_workspace_mismatch",
            "Codex 凭证邮箱与任务邮箱不一致",
        )

    if "user_id" in target:
        tokens = {key: storage.get(key) for key in ("id_token", "access_token")}
        try:
            token_member = parse_credential_identity(tokens).user_id
        except ValueError:
            raise CodexWorkspaceError(
                "codex_workspace_mismatch", "Codex token 的身份字段不一致"
            ) from None
        if not token_member:
            raise CodexWorkspaceError(
                "codex_workspace_unconfirmed", "Codex token 缺少可确认的成员身份"
            )
        if token_member != target["user_id"]:
            raise CodexWorkspaceError(
                "codex_workspace_mismatch", "Codex token 不属于本次指定的成员"
            )

    kind = str(target.get("kind") or "").strip().lower()
    target_workspace_id = str(target.get("workspace_id") or "").strip()
    if kind not in {"team", "personal"}:
        raise CodexWorkspaceError(
            "codex_workspace_unconfirmed", "Codex workspace 目标类型无法确认"
        )
    if target_workspace_id:
        if token_account_id != target_workspace_id:
            raise CodexWorkspaceError(
                "codex_workspace_mismatch",
                "Codex token 不属于本次指定的 workspace",
            )
        return True

    if kind != "personal":
        raise CodexWorkspaceError(
            "codex_workspace_unconfirmed",
            "Team workspace 缺少精确 workspace_id",
        )
    candidate = confirmed_workspace_candidate()
    if not candidate:
        raise CodexWorkspaceError(
            "codex_workspace_unconfirmed",
            "个人 workspace 未从本轮 Auth 元数据确认",
        )
    if candidate.get("structure") != "personal":
        raise CodexWorkspaceError(
            "codex_workspace_mismatch",
            "个人 workspace 候选被标记为 Team",
        )
    if candidate.get("workspace_id") != token_account_id:
        raise CodexWorkspaceError(
            "codex_workspace_mismatch",
            "Codex token 不属于本轮确认的个人 workspace",
        )
    return True
