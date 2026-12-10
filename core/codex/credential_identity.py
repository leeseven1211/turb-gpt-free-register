"""从已保存的 Codex 凭证提取身份元数据，供本地和远端记录核对。"""

from __future__ import annotations

import base64
import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Literal


_AUTH = "https://api.openai.com/auth"
_PROFILE = "https://api.openai.com/profile"


@dataclass(frozen=True)
class CredentialIdentity:
    email: str
    workspace_id: str
    user_id: str


def _jwt_claims(credential: Mapping[str, Any]) -> Iterator[tuple[dict, dict]]:
    # JWT 仅提供身份元数据，不在此验证签名或用于鉴权。
    for field in ("id_token", "access_token"):
        token = credential.get(field)
        if not isinstance(token, str) or len(parts := token.split(".")) != 3:
            continue
        try:
            claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        except ValueError:
            continue
        if isinstance(claims, dict):
            auth = claims.get(_AUTH)
            yield claims, auth if isinstance(auth, dict) else {}


def _unique_identity_value(values: list[Any], *, normalize_email: bool = False) -> str:
    normalized = set()
    for value in values:
        if value is None:
            continue
        if not isinstance(value, str):
            raise ValueError("Codex 凭证身份字段格式无效")
        if cleaned := value.strip():
            normalized.add(cleaned.casefold() if normalize_email else cleaned)
    if len(normalized) > 1:
        raise ValueError("Codex 凭证身份字段冲突")
    return next(iter(normalized), "")


def parse_credential_identity(credential: Mapping[str, Any], *, fallback_email: str = "") -> CredentialIdentity:
    """合并凭证显式字段和 JWT 元数据，拒绝来源冲突。"""
    workspace_ids = [credential.get("account_id"), credential.get("chatgpt_account_id")]
    user_ids = [credential.get("chatgpt_user_id"), credential.get("user_id")]
    emails = [credential.get("email")]
    subjects = []
    for claims, auth in _jwt_claims(credential):
        workspace_ids.extend((
            auth.get("chatgpt_account_id"),
            claims.get(f"{_AUTH}.chatgpt_account_id"),
            claims.get("chatgpt_account_id"),
        ))
        user_ids.extend((
            auth.get("chatgpt_user_id"), auth.get("user_id"),
            claims.get(f"{_AUTH}.chatgpt_user_id"), claims.get(f"{_AUTH}.user_id"),
            claims.get("chatgpt_user_id"), claims.get("user_id"),
        ))
        profile = claims.get(_PROFILE)
        emails.append(claims.get("email"))
        if isinstance(profile, dict):
            emails.append(profile.get("email"))
        subjects.append(claims.get("sub"))
    # OpenAI 的 JWT subject 与 ChatGPT 用户 ID 可以属于不同命名空间。
    user_id = _unique_identity_value(user_ids) or _unique_identity_value(subjects)
    return CredentialIdentity(
        _unique_identity_value(emails, normalize_email=True) or fallback_email.strip().casefold(),
        _unique_identity_value(workspace_ids),
        user_id,
    )


def compare_credential_identities(
    local: CredentialIdentity, remote: CredentialIdentity,
) -> Literal["same", "different", "unconfirmed"]:
    """区分有证据的身份差异与缺少证据的目标。"""
    if not local.email or not remote.email:
        return "unconfirmed"
    if local.email != remote.email:
        return "different"
    if local.workspace_id != remote.workspace_id:
        return "different" if local.workspace_id and remote.workspace_id else "unconfirmed"
    if local.workspace_id and not (local.user_id and remote.user_id):
        return "unconfirmed"
    if local.user_id != remote.user_id:
        return "different" if local.workspace_id else "unconfirmed"
    return "same"


def jwt_oauth_metadata(credential: Mapping[str, Any]) -> dict[str, str]:
    """保留已有 OAuth 更新使用的套餐和组织元数据。"""
    fields: dict[str, str] = {}
    for _, auth in _jwt_claims(credential):
        organizations = auth.get("organizations")
        organizations = [item for item in organizations if isinstance(item, dict)] if isinstance(organizations, list) else []
        organization = next(
            (item for item in organizations if item.get("is_default") is True),
            organizations[0] if organizations else {},
        )
        for key, value in (
            ("plan_type", auth.get("chatgpt_plan_type")),
            ("organization_id", auth.get("poid") or organization.get("id")),
        ):
            if isinstance(value, str) and value.strip():
                fields.setdefault(key, value.strip())
    return fields
