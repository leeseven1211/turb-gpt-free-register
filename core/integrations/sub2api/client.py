# -*- coding: utf-8 -*-
"""sub2api Codex OAuth 凭证导入客户端。"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import requests

from core.codex.credential_identity import (
    CredentialIdentity,
    compare_credential_identities,
    jwt_oauth_metadata,
    parse_credential_identity,
)


class Sub2ApiSyncError(RuntimeError):
    """保存同步失败阶段与原因，消息不包含远端正文或凭据。"""

    def __init__(
        self,
        stage: str,
        code: str,
        message: str,
        *,
        uploaded: bool = False,
        sub2api_account_id: int | None = None,
        backend_identity: str | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.code = code
        self.message = message
        self.uploaded = uploaded
        self.sub2api_account_id = sub2api_account_id
        self.backend_identity = backend_identity


def _safe_sync_failure(stage: str, exc: Exception) -> Sub2ApiSyncError:
    if isinstance(exc, requests.Timeout):
        return Sub2ApiSyncError(stage, "sub2api_timeout", "Sub2API 请求超时，请重试同步")
    if isinstance(exc, requests.ConnectionError):
        return Sub2ApiSyncError(stage, "sub2api_connection_failed", "无法连接 Sub2API，请检查连接配置后重试")
    if isinstance(exc, requests.exceptions.JSONDecodeError):
        return Sub2ApiSyncError(stage, "sub2api_response_invalid", "Sub2API 返回的数据格式无效")
    if isinstance(exc, requests.RequestException):
        return Sub2ApiSyncError(stage, "sub2api_request_failed", "Sub2API 网络请求失败，请重试同步")
    if isinstance(exc, ValueError):
        return Sub2ApiSyncError(stage, "sub2api_response_invalid", "Sub2API 返回的数据格式无效")
    # 兼容旧适配器，只提取固定 HTTP 状态前缀，不传递异常正文。
    match = re.match(r"sub2api 上传失败 HTTP (\d+):", str(exc))
    if match:
        return _sync_http_failure(stage, int(match.group(1)))
    if stage == "upload" and isinstance(exc, RuntimeError):
        return Sub2ApiSyncError(stage, "sub2api_upload_rejected", "Sub2API 拒绝导入 Codex 凭证，请检查服务端导入结果")
    return Sub2ApiSyncError(stage, "sub2api_client_error", "Sub2API 客户端处理失败，请检查同步阶段的服务日志")


def _sync_http_failure(stage: str, status: int) -> Sub2ApiSyncError:
    if status in (401, 403):
        return Sub2ApiSyncError(stage, "sub2api_auth_rejected", "Sub2API 管理接口鉴权失败或权限不足")
    return Sub2ApiSyncError(stage, "sub2api_http_error", f"Sub2API 管理接口返回 HTTP {status}")


_ACCOUNTS_PATH = "/api/v1/admin/accounts"
_IMPORT_PATH = f"{_ACCOUNTS_PATH}/import/codex-session"
_OAUTH_FIELDS = (
    "access_token", "refresh_token", "id_token", "email", "chatgpt_account_id",
    "chatgpt_user_id", "user_id", "expires_at", "token_type", "scope",
    "client_id", "plan_type", "organization_id",
)


@dataclass(frozen=True)
class _ClientConfig:
    base: str
    headers: dict[str, str] = field(repr=False)
    timeout: float
    options: dict[str, Any]
    backend_identity: str


def _config_invalid() -> Sub2ApiSyncError:
    return Sub2ApiSyncError("configuration", "sub2api_config_invalid", "Sub2API 配置无效，请检查目标地址、请求超时与上传参数")


def _normalize_base(raw: str) -> str:
    try:
        parsed = urlsplit(str(raw or "").strip())
        if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError
        port = parsed.port
        host = parsed.hostname.lower()
        if ":" in host:
            host = f"[{host}]"
        if port and not (parsed.scheme.lower() == "https" and port == 443 or parsed.scheme.lower() == "http" and port == 80):
            host += f":{port}"
        return urlunsplit((parsed.scheme.lower(), host, parsed.path.rstrip("/"), "", ""))
    except (ValueError, TypeError):
        raise _config_invalid() from None


def _configured_base() -> str:
    from config import sub2api as cfg

    raw = str(getattr(cfg, "SUB2API_API_BASE", "") or "").strip()
    if not raw:
        url = str(getattr(cfg, "SUB2API_API_URL", "") or "").strip().rstrip("/")
        if not url.endswith(_IMPORT_PATH):
            raise _config_invalid()
        raw = url[:-len(_IMPORT_PATH)]
    return _normalize_base(raw)


def configured_backend_identity() -> str:
    """返回规范化目标地址的稳定摘要，任务中不保存地址或鉴权信息。"""
    import config

    with config._RELOAD_LOCK:
        return hashlib.sha256(_configured_base().encode("utf-8")).hexdigest()


def configured_upload_options() -> dict[str, Any]:
    """只返回显式填写的上传参数；空值不覆盖远端已有设置。"""
    import config

    with config._RELOAD_LOCK:
        return _configured_upload_options_locked()


def configured_monitor_group_ids() -> list[int]:
    """返回独立巡检范围；留空表示扫描全部分组。"""
    import config
    from config import sub2api as cfg

    with config._RELOAD_LOCK:
        groups = str(getattr(cfg, "SUB2API_MONITOR_GROUP_IDS", "") or "").strip()
        if not groups:
            return []
        try:
            return list(dict.fromkeys(_positive_id(item.strip()) for item in groups.split(",")))
        except (ValueError, TypeError):
            raise _config_invalid() from None


def _configured_upload_options_locked() -> dict[str, Any]:
    from config import sub2api as cfg

    options: dict[str, Any] = {}
    try:
        groups = str(getattr(cfg, "SUB2API_UPLOAD_GROUP_IDS", "") or "").strip()
        if groups:
            options["group_ids"] = list(dict.fromkeys(_positive_id(item.strip()) for item in groups.split(",")))
        for key, field in (("SUB2API_UPLOAD_PROXY_ID", "proxy_id"), ("SUB2API_UPLOAD_CONCURRENCY", "concurrency"), ("SUB2API_UPLOAD_PRIORITY", "priority")):
            text = str(getattr(cfg, key, "") or "").strip()
            if text:
                number = _positive_id(text) if field == "proxy_id" else _nonnegative_integer(text)
                if field == "concurrency" and number == 0:
                    raise ValueError
                options[field] = number
        load = str(getattr(cfg, "SUB2API_UPLOAD_LOAD_FACTOR", "") or "").strip()
        if load:
            number = _positive_id(load)
            if number > 10000:
                raise ValueError
            options["load_factor"] = number
        models = str(getattr(cfg, "SUB2API_UPLOAD_MODELS", "") or "").strip()
        if models:
            options["model_whitelist"] = list(dict.fromkeys(item.strip() for item in re.split(r"[,\n\r]", models) if item.strip()))
    except (ValueError, TypeError):
        raise _config_invalid() from None
    return options


def _positive_id(value: Any) -> int:
    if isinstance(value, bool) or not re.fullmatch(r"[1-9]\d*", str(value)):
        raise ValueError
    return int(value)


def _nonnegative_integer(value: Any) -> int:
    if isinstance(value, bool) or not re.fullmatch(r"\d+", str(value)) or not 0 <= int(value) <= 10000:
        raise ValueError
    return int(value)


def _capture_config(expected_backend: str | None = None) -> _ClientConfig:
    import config

    # 与热重载共用锁，只在复制配置时持有；网络请求期间不占用此锁。
    with config._RELOAD_LOCK:
        return _capture_config_locked(expected_backend)


def _capture_config_locked(expected_backend: str | None) -> _ClientConfig:
    from config import sub2api as cfg

    base = _configured_base()
    identity = hashlib.sha256(base.encode("utf-8")).hexdigest()
    if expected_backend is not None and expected_backend != identity:
        raise Sub2ApiSyncError("configuration", "sub2api_backend_changed", "Sub2API 目标已变更，请重新确认同步目标", backend_identity=identity)
    headers = {"Accept": "application/json", "Content-Type": "application/json", "User-Agent": "turb-gpt-free-register/sub2api"}
    token = str(getattr(cfg, "SUB2API_API_KEY", "") or getattr(cfg, "SUB2API_API_TOKEN", "") or "").strip()
    header = str(getattr(cfg, "SUB2API_API_AUTH_HEADER", "x-api-key") or "x-api-key").strip() or "x-api-key"
    prefix = str(getattr(cfg, "SUB2API_API_AUTH_PREFIX", "") or "").strip()
    if token:
        headers[header] = f"{prefix} {token}".strip() if prefix else token
    try:
        timeout = float(getattr(cfg, "SUB2API_API_TIMEOUT", 20) or 20)
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError
        options = configured_upload_options()
    except (ValueError, TypeError, Sub2ApiSyncError):
        error = _config_invalid()
        error.backend_identity = identity
        raise error from None
    return _ClientConfig(base, headers, timeout, options, identity)


def _checkpoint(checkpoint: Callable[[], None] | None, *, config: _ClientConfig, stage: str, account_id: int | None = None, uploaded: bool = False) -> None:
    if checkpoint is None:
        return
    try:
        checkpoint()
    except Exception as exc:
        exc.sub2api_uploaded = uploaded
        exc.sub2api_account_id = account_id
        exc.sub2api_stage = stage
        exc.backend_identity = config.backend_identity
        raise


def _account_missing_response(response: requests.Response) -> bool:
    try:
        body = response.json()
    except ValueError:
        return False
    if not isinstance(body, dict):
        return False
    code = body.get("code")
    if code == "ACCOUNT_NOT_FOUND":
        return True
    if code in (None, 404, "404") and (
        body.get("reason") == "ACCOUNT_NOT_FOUND" or body.get("error_code") == "ACCOUNT_NOT_FOUND"
    ):
        return True
    return code in (404, "404") and str(body.get("message") or "").strip().casefold() == "account not found"


def _request_json(config: _ClientConfig, method: str, path: str, *, stage: str, checkpoint: Callable[[], None] | None = None, account_id: int | None = None, uploaded: bool = False, session: requests.Session | None = None, **kwargs: Any) -> Any:
    account_lookup = (
        method == "get" and stage == "resolve_account" and type(account_id) is int
        and account_id > 0 and path == f"{_ACCOUNTS_PATH}/{account_id}"
    )
    if account_lookup:
        kwargs["allow_redirects"] = False
    transport = session if session is not None else requests
    for attempt in range(2 if method == "get" else 1):
        _checkpoint(checkpoint, config=config, stage=stage, account_id=account_id, uploaded=uploaded)
        can_retry = method == "get" and attempt == 0
        status = None
        try:
            response = getattr(transport, method)(f"{config.base}{path}", headers=config.headers, timeout=config.timeout, **kwargs)
            status = int(response.status_code)
            if can_retry and status in (502, 503, 504):
                response.close()
                continue
            if not 200 <= status < 300:
                if status == 404 and account_lookup and _account_missing_response(response):
                    raise Sub2ApiSyncError(stage, "sub2api_account_missing", "Sub2API 目标账号已不存在")
                raise _sync_http_failure(stage, status)
            body = response.json()
            if not isinstance(body, dict) or body.get("code") not in (None, 0, 200):
                raise Sub2ApiSyncError(stage, "sub2api_operation_rejected", "Sub2API 未确认本次操作成功")
            return body.get("data", body)
        except Exception as exc:
            # 写入结果可能已生效；仅为只读请求重试暂时性网络故障。
            if can_retry and isinstance(exc, (requests.Timeout, requests.ConnectionError)):
                continue
            error = exc if isinstance(exc, Sub2ApiSyncError) else _safe_sync_failure(stage, exc)
            error.diagnostic_http_status = status
            if error is not exc:
                error.diagnostic_exception_type = type(exc).__name__
            error.uploaded = uploaded
            error.sub2api_account_id = account_id
            error.backend_identity = config.backend_identity
            raise error from None


def _remote_email(account: dict[str, Any]) -> str:
    credentials = account.get("credentials") if isinstance(account.get("credentials"), dict) else {}
    extra = account.get("extra") if isinstance(account.get("extra"), dict) else {}
    for value in (credentials.get("email"), extra.get("email")):
        if str(value or "").strip():
            return str(value).strip().casefold()
    name = str(account.get("name") or "").strip()
    if name.casefold().startswith("oauth---"):
        name = name[len("oauth---"):]
    match = re.search(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", name)
    return match.group(0).casefold() if match else ""


def _list_accounts(config: _ClientConfig, *, status: str | None = None, email: str | None = None, group_id: int | None = None, checkpoint: Callable[[], None] | None = None, session: requests.Session | None = None) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[int] = set()
    page = 1
    while page <= 1000:
        params: dict[str, Any] = {"page": page, "page_size": 100, "platform": "openai"}
        if status:
            params["status"] = status
        if group_id is not None:
            params["group"] = group_id
        data = _request_json(config, "get", _ACCOUNTS_PATH, stage="list_accounts", checkpoint=checkpoint, session=session, params=params)
        items = data.get("items") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise Sub2ApiSyncError("list_accounts", "sub2api_response_invalid", "Sub2API 账号列表格式无效", backend_identity=config.backend_identity)
        for account in items:
            if not isinstance(account, dict) or str(account.get("platform") or "").lower() != "openai":
                continue
            if status and str(account.get("status") or "").lower() != status:
                continue
            if email and _remote_email(account) != email.casefold():
                continue
            try:
                account_id = _positive_id(account.get("id"))
            except ValueError:
                continue
            if account_id not in seen:
                result.append(account)
                seen.add(account_id)
        pages = data.get("pages")
        if pages is not None:
            try:
                count = _nonnegative_integer(pages)
            except ValueError:
                raise Sub2ApiSyncError("list_accounts", "sub2api_response_invalid", "Sub2API 分页字段无效", backend_identity=config.backend_identity) from None
            if page >= count:
                return result
        elif len(items) < 100:
            return result
        page += 1
    raise Sub2ApiSyncError("list_accounts", "sub2api_pagination_limit", "Sub2API 账号列表超过单次巡检上限", backend_identity=config.backend_identity)


def list_configured_groups() -> list[dict[str, Any]]:
    """只读查询 OpenAI 分组，只公开选择范围需要的 ID 与名称。"""
    config = _capture_config()
    data = _request_json(config, "get", "/api/v1/admin/groups/all", stage="list_groups", params={"platform": "openai"})
    if not isinstance(data, list):
        raise Sub2ApiSyncError("list_groups", "sub2api_response_invalid", "Sub2API 分组列表格式无效", backend_identity=config.backend_identity)
    result = []
    seen: set[int] = set()
    for group in data:
        if not isinstance(group, dict) or str(group.get("platform") or "openai").lower() != "openai":
            continue
        try:
            group_id = _positive_id(group.get("id"))
        except ValueError:
            continue
        name = str(group.get("name") or "").strip()
        if name and group_id not in seen:
            result.append({"id": group_id, "name": name})
            seen.add(group_id)
    return result


def _account_group_ids(account: dict[str, Any]) -> set[int]:
    values = list(account.get("group_ids") or []) if isinstance(account.get("group_ids"), list) else []
    for field, key in (("account_groups", "group_id"), ("groups", "id")):
        rows = account.get(field)
        if isinstance(rows, list):
            values.extend(item.get(key) for item in rows if isinstance(item, dict))
    result = set()
    for value in values:
        try:
            result.add(_positive_id(value))
        except ValueError:
            continue
    return result


def list_configured_error_accounts(
    *, group_ids: list[int] | None = None, expected_backend: str | None = None,
) -> list[dict[str, Any]]:
    """分页读取 OpenAI 异常账号，并按指定分组筛选。"""
    config = _capture_config(expected_backend)
    try:
        wanted = list(dict.fromkeys(_positive_id(value) for value in (group_ids or [])))
    except ValueError:
        raise _config_invalid() from None
    session = requests.Session()
    try:
        if not wanted:
            return _list_accounts(config, status="error", session=session)
        result = []
        seen: set[int] = set()
        selected = set(wanted)
        for group_id in wanted:
            for account in _list_accounts(config, status="error", group_id=group_id, session=session):
                # 远端忽略查询参数时仍按实际归属限制范围。
                if account["id"] not in seen and _account_group_ids(account) & selected:
                    result.append(account)
                    seen.add(account["id"])
        return result
    finally:
        session.close()


def list_configured_account_inventory(*, expected_backend: str | None = None) -> dict[int, str]:
    """完整分页读取所有 OpenAI 账号，仅保留 ID 与替代核验所需的规范化邮箱。"""
    config = _capture_config(expected_backend)
    return {_positive_id(row["id"]): _remote_email(row) for row in _list_accounts(config)}


def list_configured_account_ids(*, expected_backend: str | None = None) -> set[int]:
    """返回当前后端所有 OpenAI 账号 ID。"""
    return set(list_configured_account_inventory(expected_backend=expected_backend))


def configured_account_exists(account_id: int, *, expected_backend: str | None = None) -> bool:
    """定向读取指定账号；只有远端明确返回账号不存在时才返回 False。"""
    config = _capture_config(expected_backend)
    try:
        account_id = _positive_id(account_id)
    except ValueError:
        raise Sub2ApiSyncError("resolve_account", "sub2api_account_id_invalid", "Sub2API 目标账号 ID 无效", backend_identity=config.backend_identity) from None
    try:
        remote = _request_json(
            config, "get", f"{_ACCOUNTS_PATH}/{account_id}", stage="resolve_account", account_id=account_id,
        )
    except Sub2ApiSyncError as exc:
        if exc.code == "sub2api_account_missing":
            return False
        raise
    if not isinstance(remote, dict) or str(remote.get("id")) != str(account_id):
        raise Sub2ApiSyncError(
            "resolve_account", "sub2api_response_invalid", "Sub2API 账号详情格式无效",
            sub2api_account_id=account_id, backend_identity=config.backend_identity,
        )
    return True


def _validate_credential(auth_json: dict[str, Any], config: _ClientConfig) -> CredentialIdentity:
    if not isinstance(auth_json, dict) or not any(str(auth_json.get(key) or "").strip() for key in ("refresh_token", "access_token")):
        raise Sub2ApiSyncError("upload", "sub2api_credential_invalid", "Codex OAuth 凭证缺少可上传的 Token", backend_identity=config.backend_identity)
    email = str(auth_json.get("email") or "").strip().casefold()
    if not email or "@" not in email:
        raise Sub2ApiSyncError("resolve_account", "sub2api_credential_identity_missing", "Codex OAuth 凭证缺少有效邮箱", backend_identity=config.backend_identity)
    try:
        identity = parse_credential_identity(auth_json)
    except ValueError:
        raise Sub2ApiSyncError("resolve_account", "sub2api_credential_identity_mismatch", "Codex OAuth 凭证身份字段不一致", backend_identity=config.backend_identity) from None
    if identity.workspace_id and not identity.user_id:
        raise Sub2ApiSyncError("resolve_account", "sub2api_credential_identity_missing", "Codex OAuth 凭证缺少空间成员 ID", backend_identity=config.backend_identity)
    return identity


def _remote_identity(remote: dict[str, Any]) -> CredentialIdentity:
    credentials = remote.get("credentials")
    extra = remote.get("extra")
    email = extra.get("email") if isinstance(extra, dict) else None
    return parse_credential_identity(
        credentials if isinstance(credentials, dict) else {},
        fallback_email=email if isinstance(email, str) else "",
    )


def _credentials_payload(auth_json: dict[str, Any], config: _ClientConfig, remote: dict[str, Any], identity: CredentialIdentity) -> dict[str, Any]:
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
    payload = {key: value for key, value in config.options.items() if key != "model_whitelist"}
    if "group_ids" in payload:
        payload["confirm_mixed_channel_risk"] = True
    if "model_whitelist" in config.options:
        credentials["model_mapping"] = {model: model for model in config.options["model_whitelist"]}
    payload["credentials"] = credentials
    return payload


def _load_update_target(config: _ClientConfig, account_id: int, *, checkpoint: Callable[[], None] | None, bound: bool) -> tuple[dict[str, Any], CredentialIdentity]:
    try:
        account_id = _positive_id(account_id)
    except ValueError:
        raise Sub2ApiSyncError("resolve_account", "sub2api_account_id_invalid", "Sub2API 目标账号 ID 无效", backend_identity=config.backend_identity) from None
    try:
        remote = _request_json(config, "get", f"{_ACCOUNTS_PATH}/{account_id}", stage="resolve_account", checkpoint=checkpoint, account_id=account_id)
    except Exception as exc:
        if not bound and hasattr(exc, "sub2api_account_id"):
            exc.sub2api_account_id = None
        raise
    if (
        isinstance(remote, dict) and str(remote.get("id")) == str(account_id)
        and str(remote.get("platform") or "").lower() == "openai"
        and str(remote.get("type") or "").lower() == "oauth"
        and isinstance(remote.get("credentials"), dict)
    ):
        try:
            return remote, _remote_identity(remote)
        except ValueError:
            pass
    raise _target_identity_error(config, account_id=account_id if bound else None)


def _target_identity_error(config: _ClientConfig, *, account_id: int | None = None) -> Sub2ApiSyncError:
    return Sub2ApiSyncError(
        "resolve_account", "sub2api_account_identity_mismatch", "Sub2API 目标账号身份不一致或证据不足",
        sub2api_account_id=account_id, backend_identity=config.backend_identity,
    )


def _write_account(config: _ClientConfig, auth_json: dict[str, Any], identity: CredentialIdentity, remote: dict[str, Any], *, checkpoint: Callable[[], None] | None, enable: bool) -> dict[str, Any]:
    account_id = _positive_id(remote["id"])
    payload = _credentials_payload(auth_json, config, remote, identity)
    _request_json(config, "put", f"{_ACCOUNTS_PATH}/{account_id}", stage="upload", checkpoint=checkpoint, account_id=account_id, json=payload)
    if enable:
        _enable_account(config, account_id, checkpoint)
    return {"ok": True, "status": "success", "uploaded": True, "enabled": enable, "sub2api_account_id": account_id, "backend_identity": config.backend_identity, "created": 0, "updated": 1}


def _enable_account(config: _ClientConfig, account_id: int, checkpoint: Callable[[], None] | None) -> None:
    for stage, endpoint, payload in (("reset_error", "clear-error", {}), ("enable_scheduling", "schedulable", {"schedulable": True})):
        _request_json(config, "post", f"/api/v1/admin/accounts/{account_id}/{endpoint}", stage=stage, checkpoint=checkpoint, account_id=account_id, uploaded=True, json=payload)


def update_and_enable_configured_account(auth_json: dict[str, Any], account_id: int, *, checkpoint: Callable[[], None] | None = None, expected_backend: str | None = None) -> dict[str, Any]:
    """校验指定远端账号后增量更新凭据、清错并恢复调度。"""
    config = _capture_config(expected_backend)
    identity = _validate_credential(auth_json, config)
    remote, target = _load_update_target(config, account_id, checkpoint=checkpoint, bound=True)
    if compare_credential_identities(identity, target) != "same":
        raise _target_identity_error(config, account_id=_positive_id(account_id))
    return _write_account(config, auth_json, identity, remote, checkpoint=checkpoint, enable=True)


@dataclass(frozen=True)
class ReplacementCandidate:
    """身份匹配与凭据同步证据分开记录，隐藏 Token 不代表凭据已相同。"""

    account_id: int
    credentials_confirmed: bool


def find_confirmed_replacement(
    auth_json: dict[str, Any], missing_account_id: int, *,
    checkpoint: Callable[[], None] | None = None, expected_backend: str | None = None,
    account_inventory: Mapping[int, str] | None = None,
) -> ReplacementCandidate | None:
    """只读确认唯一健康的同身份目标；隐藏凭据时要求继续实际同步。"""
    config = _capture_config(expected_backend)
    identity = _validate_credential(auth_json, config)
    if not identity.workspace_id or not all(
        str(auth_json.get(field) or "").strip() for field in ("access_token", "refresh_token")
    ):
        return None
    matches = []
    identity_candidates = 0
    candidates = (
        [remote_id for remote_id, address in account_inventory.items() if address == identity.email]
        if account_inventory is not None else
        [_positive_id(row["id"]) for row in _list_accounts(config, email=identity.email, checkpoint=checkpoint)]
    )
    for remote_id in candidates:
        if remote_id == missing_account_id:
            continue
        remote = _request_json(
            config, "get", f"{_ACCOUNTS_PATH}/{remote_id}",
            stage="resolve_account", checkpoint=checkpoint, account_id=remote_id,
        )
        credentials = remote.get("credentials") if isinstance(remote, dict) else None
        if not isinstance(credentials, dict):
            continue
        if (
            str(remote.get("id")) != str(remote_id)
            or str(remote.get("platform") or "").lower() != "openai"
            or str(remote.get("type") or "").lower() != "oauth"
            or str(remote.get("status") or "").lower() != "active"
            or remote.get("schedulable") is not True
            or remote.get("error_message")
        ):
            continue
        try:
            relation = compare_credential_identities(identity, _remote_identity(remote))
        except ValueError:
            return None
        if relation == "unconfirmed":
            return None
        if relation != "same":
            continue
        identity_candidates += 1
        fields = ("access_token", "refresh_token")
        status = remote.get("credentials_status")
        status = status if isinstance(status, dict) else {}
        # 已返回的凭据必须一致；未返回的字段只有明确声明存在，才视为脱敏而非缺失。
        if any(
            credentials[field] != auth_json[field] if field in credentials
            else status.get(f"has_{field}") is not True
            for field in fields
        ):
            continue
        matches.append(ReplacementCandidate(
            remote_id, credentials_confirmed=all(field in credentials for field in fields),
        ))
    _checkpoint(checkpoint, config=config, stage="resolve_account")
    return matches[0] if len(matches) == 1 and identity_candidates == 1 else None


def _configured_upload(auth_json: dict[str, Any], *, checkpoint: Callable[[], None] | None, enable: bool, expected_backend: str | None = None) -> dict[str, Any]:
    config = _capture_config(expected_backend)
    if isinstance(auth_json, dict):
        auth_json = auth_json.copy()
    identity = _validate_credential(auth_json, config)
    existing = _list_accounts(config, checkpoint=checkpoint)
    matches = []
    for candidate in existing:
        if str(candidate.get("type") or "").lower() not in ("", "oauth"):
            continue
        try:
            listed_identity = _remote_identity(candidate)
        except ValueError:
            listed_identity = None
        if listed_identity:
            if listed_identity.email and listed_identity.email != identity.email:
                continue
            # 列表可能省略邮箱；仅在空间明确不同时排除候选。
            if (
                not listed_identity.email and listed_identity.workspace_id and identity.workspace_id
                and listed_identity.workspace_id != identity.workspace_id
            ):
                continue
        remote, target = _load_update_target(config, candidate["id"], checkpoint=checkpoint, bound=False)
        relation = compare_credential_identities(identity, target)
        if relation == "unconfirmed" or (listed_identity and listed_identity.email and listed_identity.email != target.email):
            raise _target_identity_error(config)
        if relation == "same":
            matches.append(remote)
    if len(matches) > 1:
        raise Sub2ApiSyncError("resolve_account", "sub2api_account_ambiguous", "Sub2API 中同一身份存在多条账号，请按远端 ID 分别同步", backend_identity=config.backend_identity)
    if matches:
        return _write_account(config, auth_json, identity, matches[0], checkpoint=checkpoint, enable=enable)

    _checkpoint(checkpoint, config=config, stage="upload")
    try:
        result = upload_codex_oauth_credential(
            auth_json, f"{config.base}{_IMPORT_PATH}", api_token=config.headers.get("x-api-key"),
            timeout=config.timeout, upload_options=config.options, request_headers=config.headers,
        )
    except Exception as exc:
        error = exc if isinstance(exc, Sub2ApiSyncError) else _safe_sync_failure("upload", exc)
        error.backend_identity = config.backend_identity
        raise error from None
    result["backend_identity"] = config.backend_identity
    body = result.get("response", {})
    data = body.get("data", body)
    try:
        if not isinstance(data, dict):
            raise ValueError
        counters = tuple(int(data.get(key) or 0) for key in ("total", "created", "updated", "failed", "skipped"))
        items = data.get("items")
        if counters != (1, 1, 0, 0, 0) or not isinstance(items, list) or len(items) != 1:
            raise ValueError
        item = items[0]
        if item.get("index") != 1 or item.get("action") != "created":
            raise ValueError
        account_id = _positive_id(item.get("account_id"))
        if any(_positive_id(row["id"]) == account_id for row in existing):
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise Sub2ApiSyncError("resolve_account", "sub2api_import_result_invalid", "Sub2API 导入结果无法唯一确认新建账号", backend_identity=config.backend_identity) from None
    remote, target = _load_update_target(config, account_id, checkpoint=checkpoint, bound=False)
    if compare_credential_identities(identity, target) != "same":
        raise _target_identity_error(config)
    if not enable and not config.options:
        # 手动导入不执行恢复请求；仅在回执唯一确认成功账号时补回远端 ID。
        result["sub2api_account_id"] = account_id
        return result
    # 导入接口不保证支持所有可选设置；按导入结果确认的原 ID 增量应用。
    if config.options:
        try:
            updated = _write_account(config, auth_json, identity, remote, checkpoint=checkpoint, enable=enable)
        except Exception as exc:
            if isinstance(exc, Sub2ApiSyncError):
                exc.uploaded = True
                exc.sub2api_account_id = account_id
            else:
                exc.sub2api_uploaded = True
                exc.sub2api_account_id = account_id
            exc.backend_identity = config.backend_identity
            raise
        updated.update(created=1, updated=0)
        return updated
    _enable_account(config, account_id, checkpoint)
    return {"ok": True, "status": "success", "uploaded": True, "enabled": True, "sub2api_account_id": account_id, "backend_identity": config.backend_identity, "created": 1, "updated": 0}


def upload_and_enable_configured_codex_oauth_credential(auth_json: dict[str, Any], *, checkpoint: Callable[[], None] | None = None, expected_backend: str | None = None) -> dict[str, Any]:
    """上传或增量更新 OAuth 凭证，并恢复错误状态与调度。"""
    return _configured_upload(auth_json, checkpoint=checkpoint, enable=True, expected_backend=expected_backend)


def configured_codex_import_url() -> str:
    """返回当前配置的 sub2api Codex Session 导入地址。"""
    from config import sub2api as sub2api_cfg

    api_base = str(getattr(sub2api_cfg, "SUB2API_API_BASE", "") or "").strip()
    if api_base:
        return api_base.rstrip("/") + "/api/v1/admin/accounts/import/codex-session"
    return str(getattr(sub2api_cfg, "SUB2API_API_URL", "") or "").strip()


def export_configured_accounts() -> list[dict[str, Any]]:
    """读取完整账号导出，异常中不包含远端正文或凭据。"""
    config = _capture_config()
    data = _request_json(config, "get", "/api/v1/admin/accounts/data", stage="export_accounts")
    accounts = data.get("accounts") if isinstance(data, dict) else None
    if not isinstance(accounts, list):
        raise Sub2ApiSyncError("export_accounts", "sub2api_response_invalid", "Sub2API 账号导出缺少账号列表", backend_identity=config.backend_identity)
    return [item for item in accounts if isinstance(item, dict)]


def upload_configured_codex_oauth_credential(auth_json: dict[str, Any], *, checkpoint: Callable[[], None] | None = None, expected_backend: str | None = None) -> dict[str, Any]:
    """使用当前配置同步 OAuth 凭证，保留未显式配置的远端参数。"""
    return _configured_upload(auth_json, checkpoint=checkpoint, enable=False, expected_backend=expected_backend)


def upload_codex_oauth_credential(
    auth_json: dict[str, Any],
    api_url: str,
    *,
    api_token: str | None = None,
    auth_header: str = "x-api-key",
    auth_prefix: str = "",
    timeout: float = 20.0,
    upload_options: dict[str, Any] | None = None,
    request_headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """把 Codex OAuth JSON 导入 sub2api 的 Codex Session 接口。"""
    if not isinstance(auth_json, dict):
        raise ValueError("Codex OAuth 凭证必须是 JSON 对象")
    # 远端会优先读取某些嵌套字段，导入内容只保留核对过的顶层 OAuth 表示。
    contents = {}
    for key in ("access_token", "refresh_token", "id_token", "plan_type", "organization_id", "auth_provider", "expires_at", "expires"):
        value = auth_json.get(key)
        if isinstance(value, str) and value.strip():
            contents[key] = value.strip()
    if not (contents.get("refresh_token") or contents.get("access_token")):
        raise ValueError("Codex OAuth 凭证缺少 refresh_token/access_token")
    for key in ("expires_at", "expires"):
        value = auth_json.get(key)
        if type(value) in (int, float):
            contents[key] = value

    url = str(api_url or "").strip()
    if not url:
        raise ValueError("SUB2API_API_BASE 为空，无法上传到 sub2api")

    identity = parse_credential_identity(auth_json)
    for key, value in (
        ("email", identity.email), ("account_id", identity.workspace_id), ("chatgpt_user_id", identity.user_id),
    ):
        if value:
            contents[key] = value
    email = str(auth_json.get("email") or "").strip() or identity.email
    account_id = identity.workspace_id
    payload = {
        "contents": [json.dumps(contents, ensure_ascii=False)],
        "name": email or (f"codex-{account_id[:8]}" if account_id else "codex-oauth"),
        "update_existing": False,
        "confirm_mixed_channel_risk": True,
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "turb-gpt-free-register/sub2api",
    }
    token = str(api_token or "").strip()
    header_name = str(auth_header or "x-api-key").strip() or "x-api-key"
    prefix = str(auth_prefix or "").strip()
    if token:
        headers[header_name] = f"{prefix} {token}".strip() if prefix else token

    if request_headers is not None:
        headers = dict(request_headers)
    for key in ("group_ids", "proxy_id", "concurrency", "priority", "load_factor"):
        if key in (upload_options or {}):
            payload[key] = upload_options[key]
    if (upload_options or {}).get("model_whitelist"):
        payload["credential_extras"] = {
            "model_mapping": {model: model for model in upload_options["model_whitelist"]},
        }
    status = None
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        status = int(getattr(resp, "status_code", 0) or 0)
        if not 200 <= status < 300:
            raise _sync_http_failure("upload", status)
        body = resp.json()
        if not isinstance(body, dict):
            raise Sub2ApiSyncError("upload", "sub2api_response_invalid", "Sub2API 导入响应格式无效")
        if body.get("code") not in (None, 0, 200):
            raise Sub2ApiSyncError("upload", "sub2api_upload_rejected", "Sub2API 拒绝导入 Codex 凭证")
        data = body.get("data") if isinstance(body.get("data"), dict) else body
        if int(data.get("failed") or 0):
            raise Sub2ApiSyncError("upload", "sub2api_upload_rejected", "Sub2API 未完成 Codex 凭证导入，请检查远端导入状态")
    except Exception as exc:
        error = exc if isinstance(exc, Sub2ApiSyncError) else _safe_sync_failure("upload", exc)
        error.diagnostic_http_status = status
        if error is not exc:
            error.diagnostic_exception_type = type(exc).__name__
        raise error from None

    return {
        "ok": True,
        "uploaded": True,
        "url": url,
        "status_code": status,
        "email": email or None,
        "account_id": account_id or None,
        "total": data.get("total") if isinstance(data, dict) else None,
        "created": data.get("created") if isinstance(data, dict) else None,
        "updated": data.get("updated") if isinstance(data, dict) else None,
        "skipped": data.get("skipped") if isinstance(data, dict) else None,
        "response": body,
    }
