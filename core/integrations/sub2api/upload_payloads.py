"""Sub2API 凭据增量更新载荷；已有分组由远端继续持有。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from core.codex.credential_identity import CredentialIdentity, jwt_oauth_metadata


_OAUTH_FIELDS = (
    "access_token", "refresh_token", "id_token", "email", "chatgpt_account_id",
    "chatgpt_user_id", "user_id", "expires_at", "token_type", "scope",
    "client_id", "plan_type", "organization_id",
)


def _remote_groups_explicitly_empty(remote: Mapping[str, Any]) -> bool:
    groups = [remote[key] for key in ("group_ids", "account_groups", "groups") if key in remote]
    # 缺字段、格式不明或任一表示非空都不能证明无分组；省略写入以保留远端现状。
    return bool(groups) and all(isinstance(value, list) and not value for value in groups)


def credentials_payload(
    auth_json: Mapping[str, Any], options: Mapping[str, Any], remote: Mapping[str, Any],
    identity: CredentialIdentity,
) -> dict[str, Any]:
    credentials = {**remote["credentials"], **jwt_oauth_metadata(auth_json)}
    for field in _OAUTH_FIELDS:
        if auth_json.get(field) is not None and str(auth_json[field]).strip():
            credentials[field] = auth_json[field]
    if identity.workspace_id:
        credentials["chatgpt_account_id"] = identity.workspace_id
    if identity.user_id:
        credentials["chatgpt_user_id"] = identity.user_id
    if auth_json.get("expired"):
        credentials["expires_at"] = auth_json["expired"]
    payload = {key: value for key, value in options.items() if key != "model_whitelist"}
    if not _remote_groups_explicitly_empty(remote):
        payload.pop("group_ids", None)
    if "group_ids" in payload:
        payload["confirm_mixed_channel_risk"] = True
    if "model_whitelist" in options:
        credentials["model_mapping"] = {model: model for model in options["model_whitelist"]}
    payload["credentials"] = credentials
    return payload
