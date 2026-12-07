# -*- coding: utf-8 -*-
"""统一配置 schema、环境解析、校验和非敏感快照。

这里是 WebUI 可编辑配置的运行时契约。完整字段定义（文件归属、类型、
分组、文案、默认值、范围、选项、别名、敏感性和生效策略）全部由本模块
拥有；WebUI 只能消费这里生成的 metadata，CLI/config 模块不依赖 WebUI。

配置模块通过 :func:`schema_default` 取得默认值，环境覆盖通过
``config.env_loader.apply_env_overrides`` 走本 registry。请求处理不再读取
``config/*.py`` 源码；源码 AST 解析仅保留在旧兼容 helper 中。
"""
from __future__ import annotations

import copy
import math
import os
import re
import threading
from dataclasses import dataclass, field as dataclass_field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from config.operation_drivers import PROTOCOL_VERSION_OPTIONS, operation_driver_options


class ConfigValidationError(ValueError):
    """候选配置不符合 schema 时抛出的稳定异常。"""

    def __init__(self, errors: Mapping[str, str] | str, *, code: str = "config_validation_error"):
        if isinstance(errors, str):
            normalized = {"__config__": errors}
        else:
            normalized = {str(key): str(value) for key, value in errors.items()}
        self.errors = MappingProxyType(dict(normalized))
        self.code = code
        message = "; ".join(f"{key}: {value}" for key, value in normalized.items())
        super().__init__(message or "配置校验失败")


@dataclass(frozen=True)
class ConfigOption:
    value: str
    label: str


@dataclass(frozen=True)
class ConfigField:
    """一个可配置字段的完整 schema。"""

    key: str
    file: str | None
    type: str
    default: Any
    group: str
    label: str
    help: str
    storage: str = "database"
    options: tuple[ConfigOption, ...] = ()
    min_value: int | float | None = None
    max_value: int | float | None = None
    secret: bool = False
    aliases: Mapping[str, str] = dataclass_field(default_factory=lambda: MappingProxyType({}))
    restart: bool = False
    hot_edit: str = "safe"
    allow_prefix: str | None = None
    csv_options: tuple[str, ...] = ()
    editable: bool = True

    @property
    def module(self) -> str | None:
        if not self.file:
            return None
        return f"config.{Path(self.file).stem}"

    @property
    def range(self) -> dict[str, int | float]:
        out: dict[str, int | float] = {}
        if self.min_value is not None:
            out["min"] = self.min_value
        if self.max_value is not None:
            out["max"] = self.max_value
        return out

    def clone_default(self) -> Any:
        return copy.deepcopy(self.default)

    def public_value(self, value: Any) -> Any:
        """规范化只用于展示/API 的值，不改变兼容模块中的旧别名。"""
        if self.type != "str" or not isinstance(value, str):
            return copy.deepcopy(value)
        return self.aliases.get(value.strip(), value.strip())

    def metadata(self) -> dict[str, Any]:
        """转换为前端可直接消费的字段元数据。"""
        out: dict[str, Any] = {
            "key": self.key,
            "file": self.file,
            "module": self.module,
            "type": self.type,
            "default": self.clone_default(),
            "group": self.group,
            "label": self.label,
            "help": self.help,
            "storage": self.storage,
            "secret": self.secret,
            "aliases": dict(self.aliases),
            "restart": self.restart,
            "requires_restart": self.restart,
            "hot_edit": self.hot_edit,
            "editable": self.editable,
        }
        if self.options:
            out["options"] = [
                {"value": option.value, "label": option.label}
                for option in self.options
                if self.key != "EMAIL_SOURCE" or option.value in _LOCAL_EMAIL_SOURCE_VALUES
            ]
        if self.range:
            out["range"] = self.range
            if "min" in self.range:
                out["min"] = self.range["min"]
            if "max" in self.range:
                out["max"] = self.range["max"]
        if self.allow_prefix:
            out["allow_prefix"] = self.allow_prefix
        if self.csv_options:
            out["csv_options"] = [value for value in self.csv_options
                                  if self.key != "EMAIL_SOURCE" or value in _LOCAL_EMAIL_SOURCE_VALUES]
        if self.key in {"PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES", "PROXY_POOL_DEFAULT_COUNTRY", "REGISTRATION_COUNTRY", "ACCOUNT_AT_REFRESH_COUNTRY"}:
            from config.countries import ISO_3166_ALPHA2

            out["country_codes"] = sorted(ISO_3166_ALPHA2)
        return out


@dataclass(frozen=True)
class ConfigResolution:
    value: Any
    source: str
    source_key: str | None = None
    configured: bool = False
    invalid: bool = False


def _option(value: str, label: str | None = None) -> ConfigOption:
    return ConfigOption(value, label or value)


def _options(*items: tuple[str, str] | str) -> tuple[ConfigOption, ...]:
    return tuple(
        _option(item[0], item[1]) if isinstance(item, tuple) else _option(item)
        for item in items
    )


# 默认值集中在这里。配置模块只保留兼容常量名，并通过 schema_default() 取值。
CONCURRENCY_WORKER_DEFAULTS = {
    "GLOBAL_TASK_WORKERS": 3,
    "REGISTRATION_ROXY_WORKERS": 3,
    "REGISTRATION_PROTO2_WORKERS": 3,
    "REGISTRATION_RUST_WORKERS": 3,
    "ACCOUNT_LIVE_CHECK_WORKERS": 3,
    "ACCOUNT_TOKEN_REFRESH_WORKERS": 3,
    "ACCOUNT_PLAN_CHECK_WORKERS": 3,
    "ACCOUNT_DEACTIVATION_MAIL_WORKERS": 3,
    "ACCOUNT_PASSWORD_SETUP_WORKERS": 3,
    "ACCOUNT_PASSWORD_CHANGE_WORKERS": 3,
    "ACCOUNT_TWOFA_SETUP_WORKERS": 3,
    "ACCOUNT_TWOFA_CHANGE_WORKERS": 3,
    "ACCOUNT_SETUP_WORKERS": 3,
    "ACCOUNT_EMAIL_CHANGE_WORKERS": 3,
    "ACCOUNT_INSPECTION_WORKERS": 3,
    "CODEX_OAUTH_WORKERS": 3,
    "CODEX_TOKEN_REFRESH_WORKERS": 3,
    "SUB2API_SYNC_WORKERS": 3,
    "C2A_SYNC_WORKERS": 3,
    "EXTRACT_LINK_WORKERS": 3,
    "EMAIL_IMPORT_WORKERS": 1,
    "SUB2API_SCAN_WORKERS": 1,
    "MAINTENANCE_CHECK_WORKERS": 1,
    "SALES_SYNC_WORKERS": 1,
}
_DEFAULTS: dict[str, Any] = {
    **CONCURRENCY_WORKER_DEFAULTS,
    "SALES_EXECUTOR_ID": "local",
    "SALES_LIANDONG_TOKEN": "",
    "CONCURRENCY_POLICY_REVISION": 1,
    "ACCOUNT_BATCH_WORKERS": 3,
    "EMAIL_BUTLER_RISK_SCAN_ENABLED": True,
    "EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS": 21600,
    "EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS": 90,
    "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS": 120,
    "AT_AUTO_REFRESH_ENABLED": True,
    "AT_REFRESH_SCAN_INTERVAL_SECONDS": 3600,
    "AT_REFRESH_BEFORE_HOURS": 24,
    "AT_REFRESH_INITIAL_DELAY_SECONDS": 120,
    "AT_REFRESH_MAX_PER_CYCLE": 20,
    "CODEX_TOKEN_AUTO_REFRESH_ENABLED": True,
    "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS": 86400,
    "WEBUI_AUTH_CODE": "",
    "WEBUI_SESSION_SECRET": "",
    "ENABLE_CODEX_AUTO": False,
    "OPENAI_PROTOCOL_VERSION": "v1",
    "OPENAI_CF_PREFLIGHT_ENABLED": False,
    "REGISTRATION_DRIVER": "roxy",
    "SENTINEL_RS_BIN": "",
    "SENTINEL_RS_REFRESH_BIN": "",
    "SENTINEL_RS_TIMEOUT_SECONDS": 1200,
    "SENTINEL_RS_LOG_LEVEL": "info",
    "REGISTRATION_AUTH_MODE": "password",
    "REGISTRATION_COUNTRY": "JP",
    "REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS": 60,
    "REGISTRATION_PLAN_CHECK_ENABLED": True,
    "REGISTRATION_AUTO_RETRY_ENABLED": False,
    "REGISTRATION_AUTO_RETRY_MAX_ATTEMPTS": 2,
    "REGISTRATION_AUTO_RETRY_DELAY_SECONDS": 180,
    "ACCOUNT_COMPLETION_PASSWORD_ENABLED": True,
    "ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED": True,
    "ACCOUNT_COMPLETION_2FA_ENABLED": True,
    "ACCOUNT_COMPLETION_CODEX_ENABLED": True,
    "ACCOUNT_COMPLETION_REFRESH_AT_ENABLED": False,
    "ACCOUNT_PASSWORD_RESET_ENABLED": False,
    "ACCOUNT_PASSWORD_DRIVER": "roxy",
    "ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET": True,
    "ACCOUNT_PLAN_CHECK_DRIVER": "protocol",
    "ACCOUNT_PASSWORD_PROXY_MODE": "registration",
    "ACCOUNT_2FA_PROXY_MODE": "registration",
    "ACCOUNT_PLAN_CHECK_PROXY_MODE": "direct",
    "ACCOUNT_LIVE_CHECK_PROXY_MODE": "direct",
    "ACCOUNT_REFRESH_AT_PROXY_MODE": "registration",
    "ACCOUNT_CODEX_PROXY_MODE": "registration",
    "ACCOUNT_EMAIL_CHANGE_ENABLED": True,
    "ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS": 24,
    "ACCOUNT_EMAIL_CHANGE_PROXY_MODE": "registration",
    "ACCOUNT_LIVE_CHECK_DRIVER": "protocol_current",
    "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED": False,
    "ACCOUNT_AT_REFRESH_DRIVER": "protocol",
    "ACCOUNT_AT_REFRESH_COUNTRY": "",
    "ACCOUNT_AT_REFRESH_NETWORK_RETRIES": 2,
    "ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS": 900,
    "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED": False,
    "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK": False,
    "ACCOUNT_AUTH_PROFILE_MODE": "current",
    "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED": False,
    "ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS": 30,
    "TASK_CENTER_RETENTION_DAYS": 7,
    "TASK_CENTER_ARCHIVE_RETENTION_DAYS": 30,
    "LIVE_CHECK_ROXY_FALLBACK_ENABLED": True,
    "ACCOUNT_2FA_DRIVER": "auto",
    "ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED": True,
    "ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED": True,
    "ACCOUNT_CODEX_DRIVER": "same_as_registration",
    "REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS": 1800,
    "REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED": True,
    "REGISTRATION_FAILURE_DIAGNOSTICS_RESOURCE_LIMIT": 80,
    "REGISTRATION_FAILURE_DIAGNOSTICS_TEXT_MAX_KB": 32,
    "REGISTRATION_DEBUG_MAX_HELD_SESSIONS": 16,
    "REGISTRATION_DEBUG_BODY_MAX_KB": 1024,
    "REGISTRATION_DEBUG_BODY_BUDGET_MB": 128,
    "REGISTRATION_DEBUG_GLOBAL_BUDGET_MB": 5120,
    "REGISTRATION_DEBUG_RETENTION_DAYS": 7,
    "REGISTRATION_DEBUG_QUEUE_SIZE": 20000,
    "ROXY_API_BASE": "http://127.0.0.1:50100",
    "ROXY_API_TOKEN": "",
    "ROXY_PROFILE_ID": "",
    "ROXY_WORKSPACE_ID": "90143",
    "ROXY_PROJECT_ID": "97471",
    "ROXY_WORKSPACE_LIST_PATH": "/browser/workspace",
    "ROXY_OPEN_PATH": "/browser/open",
    "ROXY_CREATE_INTERVAL": 1.5,
    "ROXY_OPEN_HEADLESS": False,
    "ROXY_CODEX_OPEN_HEADLESS": False,
    "ROXY_CLOSE_PATH": "/browser/close",
    "ROXY_KEEP_BROWSER_OPEN": False,
    "ROXY_WINDOW_WAIT_TIMEOUT": 900,
    "ROXY_WINDOW_WAIT_INTERVAL": 10,
    "ROXY_ONE_PROFILE_PER_ACCOUNT": True,
    "ROXY_REUSE_ACCOUNT_PROFILE": True,
    "ROXY_DELETE_PROFILE_AFTER_RUN": False,
    "ROXY_RANDOM_OS_ON_CREATE": True,
    "ROXY_RANDOM_OS_CHOICES": "Windows,macOS",
    "ROXY_RANDOM_PROFILE_NAME_ON_CREATE": True,
    "ROXY_PROFILE_NAME_PREFIX": "rb",
    "ROXY_CREATE_USE_PROXY_POOL": False,
    "ROXY_PROXY_CHECK_CHANNEL": "IPRust.io",
    "ROXY_DELETE_PATH": "/browser/delete",
    "CODEX_OAUTH_DRIVER": "roxy",
    "CODEX_OAUTH_AUTO_UPLOAD_SUB2API": False,
    "CODEX_TOKEN_REFRESH_BEFORE_HOURS": 24,
    "CODEX_TOKEN_REFRESH_INITIAL_DELAY_SECONDS": 120,
    "CODEX_TOKEN_REFRESH_MAX_PER_CYCLE": 20,
    "CODEX_TOKEN_AUTO_SYNC_SUB2API": True,
    "ROXY_CODEX_CALLBACK_TIMEOUT": 180,
    "ENABLE_2FA": False,
    "TWOFA_DRIVER": "auto",
    "TWOFA_REAUTH_MAX_ATTEMPTS": 3,
    "TWOFA_REAUTH_RETRY_DELAY": 3.0,
    "ENABLE_FLOW_TRIGGER": False,
    "ENABLE_HUMANIZE_DELAY": True,
    "HUMANIZE_DELAY_FACTOR": 1.0,
    "ENABLE_HUMANIZE_BROWSER_ACTIONS": True,
    "USE_EMAIL_SERVICE": False,
    "REGISTER_EMAIL": "",
    "REGISTER_NAME": "",
    "OTP_MAX_WAIT": 240,
    "OTP_RESEND_COUNT": 1,
    "OTP_POLL_INTERVAL": 3,
    "EMAIL_SOURCE": "outlook,generic_api,mailnest",
    "EMAIL_DERIVATION_ENABLED": False,
    "EMAIL_DERIVATION_SOURCES": "icloud_hide",
    "EMAIL_DERIVATION_MAX_CHILDREN": 3,
    "EMAIL_DERIVATION_TAG_LENGTH": 6,
    "EMAIL_BUTLER_API_BASE": "",
    "EMAIL_BUTLER_API_KEY": "",
    "EMAIL_BUTLER_REQUEST_TIMEOUT": 20,
    "GPTMAIL_API_KEY": "",
    "CLOUDFLARE_API_BASE": "",
    "CLOUDFLARE_API_KEY": "",
    "CLOUDFLARE_SIGNAL_API_KEY": "",
    "CLOUDFLARE_SIGNAL_PATH": "/signals/scan",
    "CLOUDFLARE_AUTH_MODE": "none",
    "CLOUDFLARE_CUSTOM_AUTH": "",
    "CLOUDFLARE_PATH_MESSAGES": "/api/mails",
    "CLOUDFLARE_REQUEST_TIMEOUT": 20,
    "OUTLOOK_FETCH_MODE": "auto",
    "OUTLOOK_API_BASE": "https://mail.chatai.codes",
    "EMAIL_DOMAIN": "",
    "QQ_EMAIL": "",
    "QQ_IMAP_PASSWORD": "",
    "MAIL_NEST_API_KEY": "",
    "MAILCODE_API_KEY": "",
    "MAILCODE_REQUEST_TIMEOUT": 20,
    "XIGUA_API_BASE": "https://xigua.dasiqo.com",
    "XIGUA_API_KEY": "",
    "XIGUA_REQUEST_TIMEOUT": 20,
    "XIGUA_POLL_ATTEMPTS": 10,
    "XIGUA_POLL_INTERVAL": 5,
    "REMAIL_API_BASE": "https://remail.aishop6.com",
    "REMAIL_API_KEY": "",
    "REMAIL_PROJECT_ID": 2,
    "REMAIL_EMAIL_SUFFIX": "outlook.com",
    "REMAIL_SERVICE_MODE": "purchase",
    "REMAIL_SUPPLY_POLICY": "public_only",
    "REMAIL_ORDER_WAIT_SECONDS": 30,
    "REMAIL_REQUEST_TIMEOUT": 20,
    "CLOUDMAIL_API_BASE": "",
    "CLOUDMAIL_AUTH_TOKEN": "",
    "ICLOUD_HME_API_BASE": "http://127.0.0.1:8081",
    "ICLOUD_HME_ACCOUNT_ID": "",
    "ICLOUD_HME_API_TOKEN": "",
    "ICLOUD_HME_REQUEST_TIMEOUT": 35,
    "ICLOUD_HME_SYNC_TTL": 300,
    "ICLOUD_HME_INBOX_MODE": "sidecar",
    "ICLOUD_HME_BUTLER_BRIDGE_ENABLED": False,
    "ICLOUD_HME_FORWARD_IMAP_SERVER": "imap.gmail.com",
    "ICLOUD_HME_FORWARD_IMAP_PORT": 993,
    "ICLOUD_HME_FORWARD_IMAP_EMAIL": "",
    "ICLOUD_HME_FORWARD_IMAP_PASSWORD": "",
    "ICLOUD_HME_AUTO_CREATE": False,
    "ICLOUD_HME_CREATE_LABEL_PREFIX": "turb",
    "BROWSER_LOCALE_PROFILE": "jp",
    "AUTO_BROWSER_LOCALE_FROM_IP": True,
    "IP_GEO_TIMEOUT": 6.0,
    "BROWSER_DATA_SAVER_MODE": False,
    "BROWSER_DATA_SAVER_AUTH_FLOWS": ["token_refresh", "live_check", "codex_oauth", "account_action"],
    "BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES": ["image", "media"],
    "BROWSER_DATA_SAVER_BLOCKED_URL_PATTERNS": [
        "**://auth.openai.com/awe/api/v2/rum**",
        "**://chatgpt.com/ces/statsc/flush**",
        "**://connect.facebook.net/**",
        "**://analytics.tiktok.com/**",
        "**://snap.licdn.com/**",
        "**://bat.bing.com/**",
        "**://accounts.google.com/gsi/client**",
        "**://*/favicon.ico**",
        "**://chatgpt.com/ces/v1/rgstr**",
    ],
    "BROWSER_PUBLIC_ASSET_CACHE_MODE": "off",
    "BROWSER_PUBLIC_ASSET_CACHE_MAX_MB": 256,
    "BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS": ["dl.google.com", "gvt1.com"],
    "BROWSER_TRAFFIC_DETAIL_LOG": False,
    "BROWSER_TRAFFIC_DETAIL_MAX_ENTRIES": 2000,
    "BROWSER_JS_COVERAGE_LOG": False,
    "BROWSER_JS_COVERAGE_MAX_ENTRIES": 1000,
    "REGISTRATION_PROXY_MODE": "pool",
    "PROXY_1024_API_URL": "",
    "PROXY_1024_REGION": "",
    "PROXY_1024_PROTOCOL": "http",
    "PROXY_1024_SESSION_MINUTES": 30,
    "PROXY_1024_ROTATE_SESSION_TIME": True,
    "PROXY_1024_API_TIMEOUT": 12.0,
    "PROXY_1024_MAX_ATTEMPTS": 5,
    "PROXY_1024_ACQUIRE_TIMEOUT": 60.0,
    "REGISTRATION_PROXY_RETRIES": 3,
    "REGISTRATION_PROXY_RETRY_DELAY": 1.0,
    "ACCOUNT_ACTION_PROXY_RETRIES": 2,
    "ACCOUNT_ACTION_PROXY_RETRY_DELAY": 1.0,
    "PROXY_1024_VALIDATE": True,
    "PROXY_1024_VALIDATE_ATTEMPTS": 2,
    "PROXY_1024_RECENT_TTL": 1800,
    "PROXY_1024_ACQUIRE_INTERVAL": 0.6,
    "PROXY_711_API_URL": "",
    "PROXY_711_PROTOCOL": "http",
    "PROXY_711_SESSION_MINUTES": 30,
    "PROXY_711_API_TIMEOUT": 12.0,
    "PROXY_711_ACQUIRE_TIMEOUT": 60.0,
    "PROXY_711_VALIDATE_ATTEMPTS": 2,
    "PROXY_711_RECENT_TTL": 1800,
    "PROXY_711_ACQUIRE_INTERVAL": 0.6,
    "PROXY_POOL": ["socks5://127.0.0.1:7897"],
    "PROXY_POOL_SOURCE": "1024proxy",
    "PROXY_POOL_DEFAULT_COUNTRY": "JP",
    "PROXY_POOL_COUNTRIES": [],
    "PROXY_POOL_MIN_READY": 2,
    "PROXY_POOL_MAX_SIZE": 20,
    "PROXY_POOL_WAIT_TIMEOUT": 0,
    "PROXY_POOL_MIN_TTL": 300,
    "PROXY_POOL_CHECK_INTERVAL": 60,
    "PROXY_POOL_MAX_IDLE": 300,
    "PROXY_POOL_WORKERS": 2,
    "PROXY_POOL_ENGINE": "v1",
    "PROXY_POOL_BATCH_SIZE": 100,
    "PROXY_POOL_LOW_WATERMARK": 10,
    "PROXY_POOL_PENDING_MIN_REMAINING": 600,
    "PROXY_POOL_PREFLIGHT_MODE": "light",
    "PROXY_POOL_REGISTRATION_PREFLIGHT_ENABLED": False,
    "PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES": [],
    "PLAN_CHECK_PROXY_MODE": "auto",
    "PLAN_CHECK_PROXY": "",
    "PLAN_CHECK_PROXY_ALLOW_REUSE": True,
    "PLAN_CHECK_PROXY_REUSE_LIMIT": 3,
    "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED": True,
    "PLAN_CHECK_PAYMENT_METHODS_ENABLED": False,
    "PLAN_CHECK_COUNTRIES": ["JP", "VN", "IN"],
    "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT": 60,
    "ACCOUNT_ACTION_PROXY_MODE": "registration",
    "ACCOUNT_ACTION_PROXY": "",
    "PLAN_CHECK_TIMEOUT": 15.0,
    "PLAN_CHECK_MAX_ATTEMPTS": 2,
    "PLAN_CHECK_RETRY_DELAY": 1.5,
    "PLAN_CHECK_REGISTRATION_RECHECK_DELAY": 2.0,
    "PLAN_CHECK_WORKERS": 3,
    "PLAN_CHECK_QUEUE_LIMIT": 500,
    "PLAN_CHECK_MIN_INTERVAL": 0.4,
    "PLAN_CHECK_JITTER": 0.3,
    "EXTRACT_LINK_API_BASE": "https://ple.bzb.qzz.io",
    "EXTRACT_LINK_CDK": "",
    "EXTRACT_LINK_TYPE": "pix",
    "EXTRACT_LINK_QUEUE_LIMIT": 500,
    "EXTRACT_LINK_POLL_ACTIVE_SECONDS": 3,
    "EXTRACT_LINK_POLL_IDLE_SECONDS": 15,
    "EXTRACT_LINK_POLL_BACKOFF_MAX_SECONDS": 300,
    "EXTRACT_LINK_REQUEST_TIMEOUT": 30,
    "EXTRACT_LINK_EVENT_TIMEOUT": 180,
    "EXTRACT_LINK_ENABLED": True,
    "EXTRACT_LINK_DEFAULT_PROVIDER": "legacy",
    "EXTRACT_LINK_DEFAULT_MODE": "extract_only",
    "EXTRACT_LINK_BATCH_WORKERS": 1,
    "EXTRACT_LINK_EXTRACT_ENABLED": True,
    "EXTRACT_LINK_PREFLIGHT_ENABLED": True,
    "EXTRACT_LINK_PREFLIGHT_REFRESH_AT_ENABLED": True,
    "EXTRACT_LINK_MANUAL_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_AUTO_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_POST_PAYMENT_CHECK_ENABLED": False,
    "EXTRACT_LINK_POST_PAYMENT_REFRESH_AT_ENABLED": False,
    "EXTRACT_LINK_POST_PAYMENT_PLAN_CHECK_ENABLED": False,
    "EXTRACT_LINK_LEGACY_ENABLED": True,
    "EXTRACT_LINK_LEGACY_EXTRACT_ENABLED": True,
    "EXTRACT_LINK_LEGACY_MANUAL_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_LEGACY_AUTO_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_LEGACY_AUTO_PAYMENT_SOURCE": "native",
    "EXTRACT_LINK_LEGACY_PAYMENT_CDK": "",
    "EXTRACT_LINK_LEGACY_CONCURRENCY": 1,
    "EXTRACT_LINK_LUMEN_FLOW_ENABLED": False,
    "EXTRACT_LINK_LUMEN_FLOW_EXTRACT_ENABLED": True,
    "EXTRACT_LINK_LUMEN_FLOW_MANUAL_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_LUMEN_FLOW_AUTO_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_LUMEN_FLOW_AUTO_PAYMENT_SOURCE": "native",
    "EXTRACT_LINK_LUMEN_FLOW_CONCURRENCY": 1,
    "EXTRACT_LINK_LUMEN_FLOW_DEFAULT_TYPE": "pix",
    "EXTRACT_LINK_LUMEN_FLOW_API_BASE": "",
    "EXTRACT_LINK_LUMEN_FLOW_CDK": "",
    "EXTRACT_LINK_LUMEN_FLOW_REQUEST_TIMEOUT": 30,
    "EXTRACT_LINK_LUMEN_FLOW_POLL_INTERVAL": 3,
    "EXTRACT_LINK_LUMEN_FLOW_EVENT_TIMEOUT": 180,
    "EXTRACT_LINK_HUANGUANG_ENABLED": False,
    "EXTRACT_LINK_HUANGUANG_EXTRACT_ENABLED": True,
    "EXTRACT_LINK_HUANGUANG_MANUAL_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_HUANGUANG_AUTO_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_HUANGUANG_AUTO_PAYMENT_SOURCE": "native",
    "EXTRACT_LINK_HUANGUANG_CONCURRENCY": 1,
    "EXTRACT_LINK_HUANGUANG_DEFAULT_TYPE": "upi",
    "EXTRACT_LINK_HUANGUANG_API_BASE": "",
    "EXTRACT_LINK_HUANGUANG_CDK": "",
    "EXTRACT_LINK_HUANGUANG_PAYMENT_CDK": "",
    "EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY": "",
    "EXTRACT_LINK_HUANGUANG_SCAN_FALLBACK_ENABLED": False,
    "EXTRACT_LINK_HUANGUANG_ENTRY_PROXIES": [],
    "EXTRACT_LINK_HUANGUANG_EXIT_PROXIES": [],
    "EXTRACT_LINK_HUANGUANG_REQUEST_TIMEOUT": 30,
    "EXTRACT_LINK_HUANGUANG_POLL_INTERVAL": 10,
    "EXTRACT_LINK_HUANGUANG_EVENT_TIMEOUT": 180,
    "EXTRACT_LINK_HUANGUANG_RECONCILE_TIMEOUT": 3600,
    "EXTRACT_LINK_HUANGUANG_NO_PROGRESS_TIMEOUT": 900,
    "EXTRACT_LINK_HUANGUANG_MAX_QUERY_FAILURES": 12,
    "EXTRACT_LINK_ANGUANG_ENABLED": False,
    "EXTRACT_LINK_ANGUANG_AUTO_PAYMENT_ENABLED": False,
    "EXTRACT_LINK_ANGUANG_API_BASE": "https://ytc.xxsyun.xyz/openapi/v1",
    "EXTRACT_LINK_ANGUANG_API_KEY": "",
    "EXTRACT_LINK_ANGUANG_CONCURRENCY": 1,
    "EXTRACT_LINK_ANGUANG_REQUEST_TIMEOUT": 30,
    "EXTRACT_LINK_ANGUANG_POLL_INTERVAL": 10,
    "EXTRACT_LINK_ANGUANG_PROCESSING_MODE": "STANDARD",
    "EXTRACT_LINK_ANGUANG_PLAN_NAME": "chatgptplusplan",
    "EXTRACT_LINK_ANGUANG_AUTO_RETRY": False,
    "EXTRACT_LINK_PAYMENT_XXSYUN_API_BASE": "https://upi.xxsyun.xyz/api/v1",
    "EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY": "",
    "EXTRACT_LINK_PAYMENT_XXSYUN_REQUEST_TIMEOUT": 30,
    "EXTRACT_LINK_PAYMENT_XXSYUN_POLL_INTERVAL": 10,
    "EXTRACT_LINK_PAYMENT_XXSYUN_CONCURRENCY": 1,
    "SUB2API_API_BASE": "",
    "SUB2API_API_KEY": "",
    "SUB2API_API_TIMEOUT": 20,
    "SUB2API_UPLOAD_GROUP_IDS": '',
    "SUB2API_UPLOAD_PROXY_ID": '',
    "SUB2API_UPLOAD_CONCURRENCY": '',
    "SUB2API_UPLOAD_PRIORITY": '',
    "SUB2API_UPLOAD_LOAD_FACTOR": '',
    "SUB2API_UPLOAD_MODELS": '',
    "SUB2API_SYNC_RETRY_ENABLED": False,
    "SUB2API_MONITOR_ENABLED": False,
    "SUB2API_MONITOR_GROUP_IDS": '',
    "SUB2API_MONITOR_INTERVAL_SECONDS": 300,
    "SUB2API_MONITOR_COOLDOWN_SECONDS": 300,
    "SUB2API_MONITOR_MAX_PER_CYCLE": 20,
    "C2A_API_BASE": "",
    "C2A_API_KEY": "",
    "C2A_API_TIMEOUT": 20,
    "C2A_MONITOR_ENABLED": False,
    "C2A_MONITOR_INTERVAL_SECONDS": 300,
    "C2A_MONITOR_COOLDOWN_SECONDS": 300,
    "C2A_MONITOR_MAX_PER_CYCLE": 500,
    "CODEX_AUTH_URL_SOURCE": "cpa",
    "CPA_MANAGEMENT_URL": "http://127.0.0.1:8317/management.html",
    "CPA_MANAGEMENT_KEY": "",
    "CPA_REQUEST_TIMEOUT": 30,
    "CPA_CREDENTIAL_CONFIRM_TIMEOUT": 12,
    "CPA_SAVE_CALLBACK_RECEIPT": True,
    "CODEX_PHONE_ENABLED": True,
    "SMS_PROVIDER": "l",
    "SMS_COUNTRY": "10",
    "SMS_SERVICE": "openai",
    "SMS_MAX_PRICE": "",
    "SMS_AUTO_SELECT_COUNTRY": True,
    "SMS_AUTO_COUNTRY_MIN_RATIO": 25,
    "SMS_MAX_RETRIES": 10,
    "SMS_CODE_WAIT": 120,
    "CODEX_PHONE_TOTAL_TIMEOUT": 300,
    "SMS_API_KEY": "",
    "H_API_BASE": "http://localhost:8788",
    "H_ADMIN_AUTH_CODE": "",
    "H_PHONE_PREFIX": "",
    "H_PHONE_ACQUIRE_MODE": "reusable",
    "L_API_BASE": "http://localhost:8788",
    "L_ADMIN_AUTH_CODE": "",
    "L_PHONE_PREFIX": "",
}


_FIELD_DEFINITIONS = [
    # ---- 并发控制 ----
    *({"key": key, "file": "concurrency.py", "type": "int", "group": "并发控制",
       "label": label, "help": help_text}
      for key, label, help_text in (
          ("GLOBAL_TASK_WORKERS", "全局业务并发上限", "同一部署全部受管业务执行的合计上限；不限制调度、心跳、代理供给等支撑线程。填写不小于 1 的整数，无固定上限。"),
          ("REGISTRATION_ROXY_WORKERS", "Roxy 注册", "Roxy 完整注册与原身份续跑共用此类型上限；另受注册批次上限约束。"),
          ("REGISTRATION_PROTO2_WORKERS", "Proto2 注册", "protocol_oss_2 完整注册与原身份续跑共用此类型上限；另受注册批次上限约束。"),
          ("REGISTRATION_RUST_WORKERS", "Rust 注册", "sentinel_rs 完整注册与原身份续跑共用此类型上限；另受注册批次上限约束。"),
          ("ACCOUNT_LIVE_CHECK_WORKERS", "查活", "独立查活任务上限。"),
          ("ACCOUNT_TOKEN_REFRESH_WORKERS", "刷新 AT", "独立刷新 AT 任务上限；巡检、提链和注册内部同步刷新归属其父任务。"),
          ("ACCOUNT_PLAN_CHECK_WORKERS", "查套餐", "独立查套餐任务上限；巡检、提链和注册内部同步查询归属其父任务。"),
          ("ACCOUNT_DEACTIVATION_MAIL_WORKERS", "查封号邮件", "独立封号邮件扫描上限；HME 合并扫描按一个扫描 Run 计数，覆盖账号数单独展示。"),
          ("ACCOUNT_PASSWORD_SETUP_WORKERS", "补密码", "独立补密码任务上限。"),
          ("ACCOUNT_PASSWORD_CHANGE_WORKERS", "改密码", "独立改密码任务上限。"),
          ("ACCOUNT_TWOFA_SETUP_WORKERS", "补 2FA", "仅执行补 2FA 的独立任务归属此类型；包含补密码、套餐和 2FA 的历史注册补跑归多步骤账号配置。"),
          ("ACCOUNT_TWOFA_CHANGE_WORKERS", "改 2FA", "独立改 2FA 任务上限。"),
          ("ACCOUNT_SETUP_WORKERS", "多步骤账号配置", "尚在直接执行业务的账号配置占用此类型；独立子任务分别按实际动作计数，父流程等待时不重复计数。"),
          ("ACCOUNT_EMAIL_CHANGE_WORKERS", "换绑邮箱", "独立换绑邮箱任务上限；挂起后创建的独立 AT 子任务另行排队。"),
          ("ACCOUNT_INSPECTION_WORKERS", "一键巡检", "按单账号巡检 Run 计数；内部同步查活、刷新和查套餐复用巡检许可，每轮账号数限制继续生效。"),
          ("CODEX_OAUTH_WORKERS", "Codex 授权", "独立 Codex OAuth 任务上限；注册页仅补 Codex 也归属此类型。"),
          ("CODEX_TOKEN_REFRESH_WORKERS", "刷新 Codex Token", "独立 Codex Token 刷新任务上限。"),
          ("SUB2API_SYNC_WORKERS", "Sub2API 上传与同步", "Turb 本地上传与同步执行上限；与上传到远端账号的调度属性 SUB2API_UPLOAD_CONCURRENCY 分开。"),
          ("C2A_SYNC_WORKERS", "C2A 同步", "C2A 手动导入与巡检 AT 同步的共享执行上限。"),
          ("EXTRACT_LINK_WORKERS", "提链任务", "提链及同 Run 支付阶段的执行上限；同时受批次、平台和未结束远端订单名额约束。"),
          ("EMAIL_IMPORT_WORKERS", "邮箱导入", "按实际远端交接调用计数；一次最多 25 地址的批量交接算一份执行，兼容并行调用分别计数。"),
          ("SUB2API_SCAN_WORKERS", "Sub2API 异常扫描", "独立远端扫描执行上限；扫描发现的修复任务另行排队。"),
          ("MAINTENANCE_CHECK_WORKERS", "维护检查", "Sentinel 检查与 C2A 巡检任务的共享执行上限。"),
          ("SALES_SYNC_WORKERS", "店铺销售联动", "商品、库存和订单同步及批量上架的共享执行上限；同一店铺的变更串行处理。"),
      )),
    {"key": "CONCURRENCY_POLICY_REVISION", "file": "concurrency.py", "type": "int", "group": "并发控制", "label": "并发策略版本", "help": "完整保存迁移策略时一并落地；用于识别已确认的新策略，不代表历史全局并发。"},
    {"key": "SALES_EXECUTOR_ID", "file": "sales.py", "type": "str", "group": "通用配置",
     "label": "销售执行端名称", "help": "店铺绑定的执行端必须与此名称相同；本地默认 local，Oracle 可设 oracle。同一店铺只由一个销售中心执行。",
     "restart": True},
    {"key": "SALES_LIANDONG_TOKEN", "file": "sales.py", "type": "str", "group": "链动小铺",
     "label": "商户 Token", "help": "保存在当前部署 .env；保存后新销售操作立即读取，无须重启 worker。店铺的 Token 环境变量名须为 SALES_LIANDONG_TOKEN。",
     "secret": True},
    # ---- 通用配置 ----
    {
        "key": "ACCOUNT_BATCH_WORKERS", "file": "codex.py", "type": "int", "group": "通用配置",
        "label": "旧账号操作并发数（迁移参考）", "help": "只读保留历史账号池上限，供迁移预览参考；新策略使用全局与独立任务类型上限，此值不再构成账号公共预算。",
    },
    # ---- 定时任务 ----
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_ENABLED", "file": "email.py", "type": "bool", "group": "定时任务",
        "label": "自动查封号邮件", "help": "周期扫描支持的邮箱来源，识别 OpenAI 封号通知；关闭后仍可在账号页手动触发",
    },
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS", "file": "email.py", "type": "int", "group": "定时任务",
        "label": "查封号邮件间隔（秒）", "help": "两轮扫描之间的最短间隔，范围 900-604800；默认 21600（6 小时）",
    },
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS", "file": "email.py", "type": "int", "group": "定时任务",
        "label": "封号扫描首次延迟（秒）", "help": "服务启动后首次扫描封号邮件的等待时间；修改后重启调度线程生效，范围 5-3600",
    },
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS", "file": "email.py", "type": "int", "group": "定时任务",
        "label": "封号邮件回看天数", "help": "扫描封号信号时向邮箱服务查询的历史天数，范围 1-365",
    },
    {
        "key": "AT_AUTO_REFRESH_ENABLED", "file": "codex.py", "type": "bool", "group": "定时任务",
        "label": "自动刷新账号 AT", "help": "临近过期时自动刷新 ChatGPT accessToken；关闭后仍可在账号页手动刷新",
    },
    {
        "key": "AT_REFRESH_SCAN_INTERVAL_SECONDS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "刷新账号 AT 间隔（秒）", "help": "两轮扫描之间的最短间隔，范围 300-86400；默认 3600（1 小时）",
    },
    {
        "key": "AT_REFRESH_BEFORE_HOURS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "AT 提前刷新窗口（小时）", "help": "ChatGPT access token 距离过期进入此窗口后才入队刷新，范围 1-168",
    },
    {
        "key": "AT_REFRESH_INITIAL_DELAY_SECONDS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "AT 启动后首次巡检（秒）", "help": "服务启动后首次扫描 AT 的等待时间；修改后重启调度线程生效，范围 10-3600",
    },
    {
        "key": "AT_REFRESH_MAX_PER_CYCLE", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "AT 单轮最多刷新数", "help": "每轮最多加入刷新队列的账号数，范围 1-200",
    },
    # ---- WebUI 授权 ----
    {
        "key": "WEBUI_AUTH_CODE", "file": "codex.py", "type": "str", "group": "WebUI 授权",
        "label": "WebUI 授权码", "help": "仅保存在 .env（WEBUI_AUTH_CODE），避免出现在进程命令行中；保存后重启 WebUI 生效",
        "storage": "env", "secret": True,
    },
    {
        "key": "WEBUI_SESSION_SECRET", "file": "codex.py", "type": "str", "group": "WebUI 授权",
        "label": "Session 签名密钥", "help": "可选，保存在 .env（WEBUI_SESSION_SECRET）；不填则从固定授权码派生，修改授权码会使已有登录失效",
        "storage": "env", "secret": True,
    },
    # ---- 注册主链路 ----
    {
        "key": "OPENAI_CF_PREFLIGHT_ENABLED", "file": "openai_protocol.py", "type": "bool", "group": "注册主链路",
        "label": "协议登录预检挑战恢复（实验）", "help": "默认关闭；仅处理提交邮箱前的匿名登录页，每会话最多一次。缺少依赖或隔离环境时保留原预检结果，不重放密码或验证码。",
    },
    {
        "key": "ENABLE_CODEX_AUTO", "file": "codex.py", "type": "bool", "group": "注册主链路",
        "label": "启用 Codex OAuth", "help": "注册成功后自动跑 Codex 授权，凭证保存到数据库；手机验证按接码开关处理",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "刷新 AT 驱动", "help": "protocol 使用所选协议版本刷新；browser_roxy 直接使用 Roxy 指纹浏览器重新登录；rust 使用 sentinel-rs 原生内核（先复用会话，再按挑战重登）。普通查活保持独立。",
    },
    {
        "key": "SENTINEL_RS_REFRESH_BIN", "file": "sentinel_rs.py", "type": "str", "group": "账号补全",
        "label": "Rust 刷新专用二进制", "help": "可选，仅供普通 Rust 刷新 AT 使用；留空沿用原产物。注册、原生改密命令和严格设备回放仍使用原产物，不改变已有快照的构建绑定。部署固定路径优先。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_COUNTRY", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "刷新 AT 国家", "help": "留空跟随账号注册国家；也可指定本次刷新使用的国家。协议与 Roxy 刷新共用，任务入队后固定本次策略，登录开始前选定国家和线路；普通查活及注册使用各自国家策略。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_NETWORK_RETRIES", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "AT 网络故障换线次数", "help": "明确网络故障先尽可能沿原线路恢复一次，仍失败时换线重新登录；默认最多换线 2 次。0 表示仅原线路恢复。收件超时、验签失败、凭据拒绝及 403/429 限制不触发换线。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "AT 网络恢复总时限（秒）", "help": "首次 AT 登录及自动恢复共用的时间预算，默认 900 秒；包含原线路恢复、换线等待和重新登录。达到时限后保留具体错误及全部尝试记录，可继续手动重跑。",
    },
    {
        "key": "OPENAI_PROTOCOL_VERSION", "file": "openai_protocol.py", "type": "str", "group": "账号补全",
        "label": "刷新 AT 协议版本", "help": "v1 使用邮箱认证；v2 支持密码和 MFA；v3 优先复用已验证会话并增强 MFA、工作区兼容。仅影响协议刷新 AT；Roxy、注册、2FA、套餐和普通查活不读取此配置。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "Roxy 刷新调试", "help": "实际使用 Roxy 刷新 AT 时，以有头浏览器全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。网络恢复或总时限耗尽时会关闭本次窗口。仅影响 Roxy 刷新，默认关闭。",
    },
    {
        "key": "REGISTRATION_AUTO_RETRY_ENABLED", "file": "register.py", "type": "bool", "group": "注册主链路",
        "label": "失败自动重试",
        "help": "注册任务失败后按原身份自动重试；身份验证等不可自动重试的失败会直接跳过。",
    },
    {
        "key": "REGISTRATION_AUTO_RETRY_MAX_ATTEMPTS", "file": "register.py", "type": "int", "group": "注册主链路",
        "label": "自动重试上限", "help": "每个失败任务最多自动重试几次；达到上限后停止。",
    },
    {
        "key": "REGISTRATION_AUTO_RETRY_DELAY_SECONDS", "file": "register.py", "type": "int", "group": "注册主链路",
        "label": "自动重试延迟(秒)", "help": "任务失败后等待多少秒再自动触发重试，避免与收尾清理冲突。",
    },
    {
        "key": "REGISTRATION_DRIVER", "file": "roxybrowser.py", "type": "str", "group": "注册主链路",
        "label": "注册主流程驱动", "help": "选择注册实现：roxy=本地 Roxy，protocol_oss_2=开源protocol-2，sentinel_rs=Rust 原生内核；历史驱动自动映射到现行实现",
    },
    {
        "key": "SENTINEL_RS_BIN", "file": "sentinel_rs.py", "type": "str", "group": "注册主链路",
        "label": "sentinel-rs 二进制", "help": "留空时自动查找 native/sentinel-rs/target/release/sentinel-rs、/srv/apps/sentinel-rs/target/release/sentinel-rs 或 PATH 中的 sentinel-rs",
    },
    {
        "key": "SENTINEL_RS_TIMEOUT_SECONDS", "file": "sentinel_rs.py", "type": "int", "group": "注册主链路",
        "label": "Rust 注册总时限（秒）", "help": "单次 sentinel-rs 原生进程的总时限，包含取码等待和回调；默认 1200 秒",
    },
    {
        "key": "SENTINEL_RS_LOG_LEVEL", "file": "sentinel_rs.py", "type": "str", "group": "注册主链路",
        "label": "sentinel-rs 日志级别", "help": "传给原生进程的日志级别；Turb 只保留脱敏后的失败尾部诊断，不转发正文",
    },
    {
        "key": "REGISTRATION_COUNTRY", "file": "register.py", "type": "str", "group": "注册主链路",
        "label": "注册国家", "help": "可多选；每个新任务从所选国家中随机取一个国家向统一代理池申请线路，与代理池默认国家独立。任务入队后固定本次国家，缺少此配置时兼容迁移原有效默认国家",
    },
    {
        "key": "REGISTRATION_AUTH_MODE", "file": "register.py", "type": "str", "group": "注册主链路",
        "label": "注册密码策略", "help": "当前页面提供登录或创建密码入口时优先使用；没有密码入口时继续邮箱验证码。取得匹配邮箱的 Token 且有本轮密码证据后才确认密码生效",
    },
    {
        "key": "REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS", "file": "register.py", "type": "int", "group": "注册主链路",
        "label": "密码提交跳转等待(秒)", "help": "从点击创建密码页的继续按钮后独立计时；默认 60 秒，避免慢代理下页面迟到进入邮箱验证码页却被提前判失败",
    },
    {
        "key": "REGISTRATION_PLAN_CHECK_ENABLED", "file": "register.py", "type": "bool", "group": "注册主链路",
        "label": "注册后自动查套餐", "help": "注册核心保存后独立查询套餐；关闭后不影响账号落库，之后可在账号管理中手动查询或补全",
    },
    # ---- 账号补全策略 ----
    {
        "key": "ACCOUNT_COMPLETION_PASSWORD_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全账号密码", "help": "“补全账号”发现账号缺少登录密码时补充；关闭后不会处理密码",
    },
    {
        "key": "ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全套餐状态", "help": "“补全账号”发现套餐未成功确认时补查；关闭后不会处理套餐",
    },
    {
        "key": "ACCOUNT_COMPLETION_2FA_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全 Authenticator 2FA", "help": "“补全账号”发现账号缺少 Authenticator 2FA 时启用；关闭后不会处理 2FA",
    },
    {
        "key": "ACCOUNT_COMPLETION_CODEX_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全 Codex", "help": "“补全账号”发现 Codex 未完成时提交 Codex OAuth；关闭后不会处理 Codex",
    },
    {
        "key": "ACCOUNT_COMPLETION_REFRESH_AT_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全时允许刷新 AT", "help": "默认关闭。开启后仅对已完成注册但缺少/无法使用 AT 的账号允许刷新；注册尚未完成的账号会优先继续原注册任务，不会刷新 AT",
    },
    {
        "key": "ACCOUNT_PASSWORD_RESET_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "允许邮箱重置账号密码", "help": "默认关闭。开启后，账号补全登录时若本地没有 OpenAI 密码，会点击忘记密码、读取邮箱验证码并设置新密码；只影响账号补全，不影响注册、查活和刷新 AT",
    },
    {
        "key": "ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "改密前先刷新 AT",
        "help": "协议改密时，若账号 AT 已过期或缺失，先跑一次刷新 AT，再进入重置流程；关闭后只支持会话仍有效的账号。",
    },
    {
        "key": "ACCOUNT_PASSWORD_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "密码补全驱动", "help": "roxy=RoxyBrowser（默认）；protocol=纯协议添加密码或显式修改密码，无需浏览器。补密码保留原添加流程；修改密码使用邮箱验证码重置并验证新密码",
    },
    {
        "key": "ACCOUNT_EMAIL_CHANGE_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "启用协议邮箱换绑", "help": "只通过 BrowserSession HTTP 协议执行邮箱换绑；远端结果不确定时不会自动打开浏览器兜底",
    },
    {
        "key": "ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "邮箱换绑最小账号年龄（小时）", "help": "默认 24。低于该账号年龄时在提交前拒绝，避免租用邮箱后被远端以账号过新拒绝；设为 0 可关闭门槛。",
    },
    {
        "key": "ACCOUNT_PLAN_CHECK_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "套餐补全驱动", "help": "当前唯一实现为纯协议，暂不可切换",
    },
    {
        "key": "ACCOUNT_PASSWORD_PROXY_MODE", "file": "account.py", "type": "str", "group": "代理与网络",
        "label": "补密码代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "ACCOUNT_2FA_PROXY_MODE", "file": "account.py", "type": "str", "group": "代理与网络",
        "label": "补 2FA 代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "ACCOUNT_PLAN_CHECK_PROXY_MODE", "file": "account.py", "type": "str", "group": "代理与网络",
        "label": "查套餐代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "PLAN_CHECK_PROXY_ALLOW_REUSE", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "查询套餐允许复用 IP", "help": "仅影响使用代理池的查套餐；开启后允许复用已检测 IP，各供应商及手动地址仍验证出口国家和健康状态。关闭后查套餐恢复严格独占和冷却，注册及认证任务继续使用独占租约。",
    },
    {
        "key": "PLAN_CHECK_PROXY_REUSE_LIMIT", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "查询套餐同一 IP 租用次数上限", "help": "仅影响使用代理池的查套餐；按实际出口 IP 在租约有效期内累计，包含首次租用。释放或进程重启不会清零，达到上限后换线；各供应商及手动地址仍验证出口国家和健康状态。仅在允许复用 IP 开启时生效。",
    },
    {
        "key": "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "AT 失效时自动刷新", "help": "默认开启。独立查套餐遇到 AT 缺失、本地过期或接口返回 HTTP 401 时，按“刷新 AT”配置自动刷新一次，保存成功后补查失败国家；成功国家保留结果。每次执行最多自动刷新一次，失败仍可手动重跑；不影响注册查套餐。新任务保存配置快照，缺少此项的历史任务重跑时读取当前开关。",
    },
    {
        "key": "PLAN_CHECK_PAYMENT_METHODS_ENABLED", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "查询支付方式", "help": "默认关闭。开启后独立查套餐会额外预检 Plus 活动的应付金额、结账会话和可用支付方式，耗时更长且可能因网络失败。关闭时只查套餐和优惠，不创建结账会话；不影响注册查套餐。新任务入队时生效，重跑沿用原任务设置。",
    },
    {
        "key": "PLAN_CHECK_COUNTRIES", "file": "proxy.py", "type": "list_str_multiline", "group": "代理与网络",
        "label": "独立查套餐国家列表", "help": "账号页独立查套餐按此顺序查询；支持换行、逗号或空格分隔，自动大写去重。留空沿用账号注册国家的单次查询路径；不影响注册查套餐。",
    },
    {
        "key": "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "查套餐单国线路等待（秒）", "help": "独立查套餐每个国家领取已验证线路的最长等待时间，范围 5-300 秒；某国缺货超时后继续后续国家。",
    },
    {
        "key": "ACCOUNT_LIVE_CHECK_PROXY_MODE", "file": "account.py", "type": "str", "group": "代理与网络",
        "label": "查活代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "ACCOUNT_REFRESH_AT_PROXY_MODE", "file": "account.py", "type": "str", "group": "代理与网络",
        "label": "刷新 AT 代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "ACCOUNT_CODEX_PROXY_MODE", "file": "account.py", "type": "str", "group": "代理与网络",
        "label": "Codex OAuth 代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "ACCOUNT_EMAIL_CHANGE_PROXY_MODE", "file": "account.py", "type": "str", "group": "代理与网络",
        "label": "邮箱换绑代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "ACCOUNT_LIVE_CHECK_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "普通查活驱动", "help": "可选 protocol_current 或 browser_roxy；browser_roxy 只验证已有 AT，不登录、不发 OTP、不刷新 AT；全局协议版本设置不影响普通查活",
    },
    {
        "key": "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "开放 Roxy 普通查活", "help": "灰度开关，默认关闭；开启后才允许将普通查活驱动设为 browser_roxy，且仍只验证已有 AT",
    },
    {
        "key": "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "密码错误后邮箱兜底", "help": "默认关闭；开启后仅在新认证会话由远端明确进入邮箱验证码 challenge 时继续，不从密码页盲发 OTP；结果仍保留 password_rejected，不重试密码",
    },
    {
        "key": "ACCOUNT_AUTH_PROFILE_MODE", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "Protocol 设备画像", "help": "current 为新会话生成设备画像；account_stable 在 v2/v3 协议刷新时按账号创建稳定画像。v3 复用已验证会话时保留该会话画像，不影响注册、普通查活和 v1。",
    },
    {
        "key": "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "保存认证原始上下文", "help": "默认关闭；开启后为支持的 v2/v3 或 Roxy 认证运行按白名单保存设备 ID、session 标识和代理上下文到私有表。v3 的加密会话缓存独立于此诊断开关。",
    },
    {
        "key": "ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "认证上下文保留天数", "help": "原始认证上下文的自动清理周期，默认 30 天；设置为 0 表示不自动清理，仍可手工逐行清理",
    },
    {
        "key": "TASK_CENTER_RETENTION_DAYS", "file": "operations.py", "type": "int", "group": "任务中心",
        "label": "任务历史保留天数", "help": "每天自动归档并清理超过此天数的终态任务；默认 7 天，设置为 0 关闭自动清理",
    },
    {
        "key": "TASK_CENTER_ARCHIVE_RETENTION_DAYS", "file": "operations.py", "type": "int", "group": "任务中心",
        "label": "清理归档保留天数", "help": "清理前生成的脱敏本地归档保留天数；默认 30 天，设置为 0 表示永久保留归档",
    },
    {
        "key": "LIVE_CHECK_ROXY_FALLBACK_ENABLED", "file": "proxy.py", "type": "bool", "group": "账号补全",
        "label": "刷新 Roxy 兜底", "help": "控制协议刷新 AT 失败后是否使用 Roxy 登录兜底，v2/v3 明确无新验证码邮件或 Butler 收件请求发生临时网络故障时也会尝试一次；来源验签、收件地址不匹配及凭据拒绝保留原错误。直接选择 Roxy 刷新时不读取此开关，普通查活不登录、不发码。",
    },
    {
        "key": "ACCOUNT_2FA_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "2FA 补全驱动", "help": "auto=自动选择（优先复用有效 AT，需要时协议重认证；组合补密码时复用对应驱动取得的新 AT）；protocol=协议开通并按配置回退浏览器；browser=直接浏览器",
    },
    {
        "key": "ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "2FA 协议失败后浏览器兜底", "help": "仅用于账号补全；auto/protocol 失败后是否允许打开 Roxy 安全设置页面，默认开启",
    },
    {
        "key": "ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "2FA 需要时协议重认证", "help": "仅用于 auto/protocol；没有可复用 AT 或旧 AT 被 MFA 接口要求近期认证时，先走协议邮箱 OTP 换新 AT，再继续开通；默认开启",
    },
    {
        "key": "ACCOUNT_CODEX_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "Codex 补全驱动", "help": "可选纯协议、RoxyBrowser 或跟随注册主流程；三种路由都由 Codex OAuth 执行器处理",
    },
    # ---- 注册调试 ----
    {
        "key": "REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "失败现场保留（秒）", "help": "调试任务最终失败后保留浏览器和代理的最长时间；默认 1800（30 分钟）",
    },
    {
        "key": "REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED", "file": "registration_debug.py", "type": "bool", "group": "注册调试",
        "label": "普通模式失败诊断", "help": "普通注册失败时保存脱敏页面现场、失败请求元数据和浏览器错误；不会抓取成功请求或暂停浏览器",
    },
    {
        "key": "REGISTRATION_FAILURE_DIAGNOSTICS_RESOURCE_LIMIT", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "失败资源记录上限", "help": "普通模式失败现场最多保存的资源时序条数；默认 80",
    },
    {
        "key": "REGISTRATION_FAILURE_DIAGNOSTICS_TEXT_MAX_KB", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "失败页面文本上限（KB）", "help": "普通模式失败现场最多保存的页面可见文本大小；默认 32",
    },
    {
        "key": "REGISTRATION_DEBUG_MAX_HELD_SESSIONS", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "最大保留现场数", "help": "允许同时暂停保留的失败浏览器数量；超出后仍保存抓包但自动关闭现场",
    },
    {
        "key": "REGISTRATION_DEBUG_BODY_MAX_KB", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "单正文上限（KB）", "help": "单个文本、HTML 或 JSON 请求/响应正文的最大保存大小",
    },
    {
        "key": "REGISTRATION_DEBUG_BODY_BUDGET_MB", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "单任务正文预算（MB）", "help": "达到预算后继续记录全部请求元数据，但不再保存正文",
    },
    {
        "key": "REGISTRATION_DEBUG_GLOBAL_BUDGET_MB", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "抓包总预算（MB）", "help": "调试目录超过软上限后，新任务自动降级为只记录请求元数据",
    },
    {
        "key": "REGISTRATION_DEBUG_RETENTION_DAYS", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "抓包保留天数", "help": "WebUI 启动时逐文件清理超过此天数的调试产物",
    },
    {
        "key": "REGISTRATION_DEBUG_QUEUE_SIZE", "file": "registration_debug.py", "type": "int", "group": "注册调试",
        "label": "单任务事件队列", "help": "默认 20000；队列满时丢弃后续抓包事件并计数，不阻塞注册线程",
    },

    {
        "key": "ROXY_API_BASE", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "Roxy API 地址", "help": "默认 http://127.0.0.1:50100；需在 Roxy 应用 API 配置中开启",
    },
    {
        "key": "ROXY_API_TOKEN", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "Roxy API Key", "help": "保存在 .env（ROXY_API_TOKEN），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "ROXY_PROFILE_ID", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "Roxy 环境ID", "help": "指定要打开的 Roxy 浏览器环境/Profile ID；留空则尝试创建临时环境",
    },
    {
        "key": "ROXY_WORKSPACE_ID", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "Roxy 工作区ID", "help": "创建一号一环境时必填，会作为 workspaceId 提交给 Roxy 创建 Profile 接口",
    },
    {
        "key": "ROXY_PROJECT_ID", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "Roxy 项目ID", "help": "从 /browser/workspace 的 project_details.projectId 获取；创建 Profile 时会作为 projectId 提交",
    },
    {
        "key": "ROXY_WORKSPACE_LIST_PATH", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "获取团队接口", "help": "默认 /browser/workspace；点击获取团队/项目时会先试此路径，再自动尝试常见兼容路径",
    },
    {
        "key": "ROXY_OPEN_PATH", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "打开接口路径", "help": "默认 /browser/open；如 Roxy 版本不同可在此调整",
    },
    {
        "key": "ROXY_CREATE_INTERVAL", "file": "roxybrowser.py", "type": "float", "group": "RoxyBrowser",
        "label": "创建环境间隔", "help": "多线程时相邻 /browser/create 请求的最小间隔，默认 1.5 秒；设为 0 可关闭",
    },
    {
        "key": "ROXY_OPEN_HEADLESS", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "无头启动窗口", "help": "打开 Roxy 环境时向 /browser/open 传 headless；False=显示窗口，True=无头启动",
    },
    {
        "key": "ROXY_CODEX_OPEN_HEADLESS", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "Codex OAuth 无头启动", "help": "Codex OAuth 单独控制窗口渲染；默认 False=显示窗口，避免授权确认页在无头模式下无法完成",
    },
    {
        "key": "ROXY_CLOSE_PATH", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "关闭接口路径", "help": "默认 /browser/close",
    },
    {
        "key": "ROXY_KEEP_BROWSER_OPEN", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "保留浏览器", "help": "调试时可开启，任务结束后不自动关闭 Roxy 环境",
    },
    {
        "key": "ROXY_WINDOW_WAIT_TIMEOUT", "file": "roxybrowser.py", "type": "int", "group": "RoxyBrowser",
        "label": "窗口忙等待上限(秒)", "help": "仅在 /browser/open 因窗口忙暂时无法打开时等待；/browser/create 的 Profile 总额度不足会立即失败。默认 900 秒",
    },
    {
        "key": "ROXY_WINDOW_WAIT_INTERVAL", "file": "roxybrowser.py", "type": "int", "group": "RoxyBrowser",
        "label": "窗口忙重试间隔(秒)", "help": "等待 /browser/open 的临时窗口忙状态时重新尝试打开的间隔；默认 10 秒",
    },
    {
        "key": "ROXY_ONE_PROFILE_PER_ACCOUNT", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "一号一环境", "help": "每个账号最多绑定一个 Roxy Profile；没有绑定时才创建新环境",
    },
    {
        "key": "ROXY_REUSE_ACCOUNT_PROFILE", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "复用账号环境", "help": "注册续跑和账号级浏览器操作优先打开账号已绑定的 Roxy Profile",
    },
    {
        "key": "ROXY_DELETE_PROFILE_AFTER_RUN", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "结束后删除环境", "help": "高风险开关；默认关闭。开启后删除本轮新建的 Roxy Profile，即使已绑定账号",
    },
    {
        "key": "ROXY_RANDOM_OS_ON_CREATE", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "创建环境随机OS", "help": "创建 Roxy 环境时每次在 Windows / macOS 中随机，不固定 macOS",
    },
    {
        "key": "ROXY_RANDOM_OS_CHOICES", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "随机OS范围", "help": "逗号分隔，默认 Windows,macOS；Roxy 支持 Windows / macOS / Linux / IOS / Android",
    },
    {
        "key": "ROXY_RANDOM_PROFILE_NAME_ON_CREATE", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "创建环境随机名称", "help": "创建 Roxy 环境时自动生成不同名称，避免固定 gpt-free-register",
    },
    {
        "key": "ROXY_PROFILE_NAME_PREFIX", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "随机名称前缀", "help": "默认 rb；实际名称格式类似 rb-时间戳-随机码",
    },
    {
        "key": "ROXY_CREATE_USE_PROXY_POOL", "file": "roxybrowser.py", "type": "bool", "group": "RoxyBrowser",
        "label": "创建环境使用代理池", "help": "仅用于手动代理地址来源；选择 API 供应商时会自动把每个任务的独立租约写入 Roxy proxyInfo，且优先于此开关",
    },
    {
        "key": "ROXY_PROXY_CHECK_CHANNEL", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "代理检测通道", "help": "写入 Roxy proxyInfo.checkChannel；留空则不传，默认 IPRust.io",
    },
    {
        "key": "ROXY_DELETE_PATH", "file": "roxybrowser.py", "type": "str", "group": "RoxyBrowser",
        "label": "删除接口路径", "help": "默认 /browser/delete；如 Roxy 版本不同可调整",
    },
    {
        "key": "CODEX_OAUTH_DRIVER", "file": "codex.py", "type": "str", "group": "注册主链路",
        "label": "Codex 授权驱动", "help": "选择 Codex OAuth 所用的自动化方式：protocol=纯协议，roxy=浏览器，same_as_registration=跟随注册主流程驱动",
    },
    {
        "key": "CODEX_TOKEN_AUTO_REFRESH_ENABLED", "file": "codex.py", "type": "bool", "group": "定时任务",
        "label": "自动刷新 OAuth Token", "help": "进入到期窗口后使用 refresh_token 换新 access token；不重新登录，不收邮箱或短信验证码",
    },
    {
        "key": "CODEX_TOKEN_REFRESH_BEFORE_HOURS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "提前刷新(小时)", "help": "Codex access token 距离过期多少小时开始自动刷新，默认 24",
    },
    {
        "key": "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "刷新巡检间隔(秒)", "help": "后台检查 Codex OAuth 到期状态的间隔，默认 86400 秒（每天一次），最小按 300 秒执行",
    },
    {
        "key": "CODEX_TOKEN_REFRESH_INITIAL_DELAY_SECONDS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "启动后首次巡检(秒)", "help": "WebUI 启动后等待多久执行第一次 Codex OAuth 到期巡检",
    },
    {
        "key": "CODEX_TOKEN_REFRESH_MAX_PER_CYCLE", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "单轮最多刷新", "help": "每轮自动巡检最多加入队列的 Codex 凭证数量",
    },
    {
        "key": "CODEX_TOKEN_AUTO_SYNC_SUB2API", "file": "codex.py", "type": "bool", "group": "定时任务",
        "label": "刷新后同步 sub2api", "help": "仅对曾由当前页面成功上传过 sub2api 的凭证自动更新，避免 refresh_token 轮换后 sub2api 仍使用旧值",
    },
    {
        "key": "ROXY_CODEX_CALLBACK_TIMEOUT", "file": "roxybrowser.py", "type": "int", "group": "RoxyBrowser",
        "label": "Codex回调超时", "help": "Roxy Codex OAuth 等待 localhost:1455 callback 的最长秒数",
    },
    {
        "key": "ENABLE_2FA", "file": "twofa.py", "type": "bool", "group": "注册主链路",
        "label": "启用 2FA(TOTP)", "help": "注册完成后自动设置动态口令（会多收一封 OTP 邮件）",
    },
    {
        "key": "TWOFA_DRIVER", "file": "twofa.py", "type": "str", "group": "注册主链路",
        "label": "2FA 开通方式", "help": "auto=自动选择（协议优先）；protocol=协议开通并按现有流程回退；browser=直接用 RoxyBrowser 安全设置页面",
    },
    {
        "key": "TWOFA_REAUTH_MAX_ATTEMPTS", "file": "twofa.py", "type": "int", "group": "账号补全",
        "label": "2FA 重认证尝试次数", "help": "重认证临时故障的总尝试次数；OTP 仅重试无业务拒绝、无交互挑战的 403/429，复用原会话和验证码",
    },
    {
        "key": "TWOFA_REAUTH_RETRY_DELAY", "file": "twofa.py", "type": "float", "group": "账号补全",
        "label": "2FA 重认证退避基数", "help": "首次重试等待秒数，后续指数退避；OTP 同时尊重服务端 120 秒以内的 Retry-After",
    },
    {
        "key": "ENABLE_FLOW_TRIGGER", "file": "flow_trigger.py", "type": "bool", "group": "注册主链路",
        "label": "启用 Flow 触发", "help": "注册成功后自动调用内部 Flow 接口（不影响注册结果）",
    },
    {
        "key": "ENABLE_HUMANIZE_DELAY", "file": "humanize.py", "type": "bool", "group": "人工节奏",
        "label": "启用随机停顿", "help": "在注册、OTP、授权等步骤之间加入随机等待，更接近人工操作节奏",
    },
    {
        "key": "HUMANIZE_DELAY_FACTOR", "file": "humanize.py", "type": "float", "group": "人工节奏",
        "label": "停顿倍率", "help": "随机停顿整体倍率；1.0=默认，0.5=减半，2.0=加倍",
    },
    {
        "key": "ENABLE_HUMANIZE_BROWSER_ACTIONS", "file": "humanize.py", "type": "bool", "group": "人工节奏",
        "label": "浏览器动作随机化", "help": "Roxy 点击、输入、页面观察使用随机鼠标落点和逐字输入，降低机械操作痕迹",
    },
    # ---- 邮箱 / OTP ----
    {
        "key": "USE_EMAIL_SERVICE", "file": "email.py", "type": "bool", "group": "邮箱 / OTP",
        "label": "自动取邮箱+收码", "help": "True=从邮箱池自动领邮箱并自动收 OTP；False=手动模式：用 REGISTER_EMAIL，OTP 在任务页手填",
    },
    {
        "key": "REGISTER_EMAIL", "file": "register.py", "type": "str", "group": "邮箱 / OTP",
        "label": "手动注册邮箱", "help": "USE_EMAIL_SERVICE=False 时必填。例如你的 outlook.com 地址；OTP 去网页邮箱看，再回任务页提交",
    },
    {
        "key": "REGISTER_NAME", "file": "register.py", "type": "str", "group": "注册主链路",
        "label": "显示名称", "help": "留空则自动生成英文名",
    },
    {
        "key": "OTP_MAX_WAIT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "OTP 最长等待(秒)", "help": "单轮等待验证码邮件的最长秒数；所有注册/登录/刷新共用。超时后按“重发次数”重发再等。",
    },
    {
        "key": "OTP_RESEND_COUNT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "OTP 重发次数", "help": "一轮等待超时后重发验证码的次数；0 表示只等一次不重发。总等待时长≈(1+重发次数)×最长等待，需小于任务卡死阈值。",
    },
    {
        "key": "OTP_POLL_INTERVAL", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "OTP 轮询间隔(秒)", "help": "每隔多少秒查一次新邮件",
    },
    {
        "key": "EMAIL_SOURCE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "CLI 默认本地邮箱顺序", "help": "仅 CLI 未指定来源时按此顺序领取本地库存；WebUI 注册需明确选择本地池。历史收码连接独立保留，不受此列表控制",
    },
    {
        "key": "EMAIL_DERIVATION_ENABLED", "file": "email.py", "type": "bool", "group": "邮箱 / OTP",
        "label": "历史子地址领取开关", "help": "仅兼容历史环境和任务快照；子邮箱现由 Email Butler 管理",
        "editable": False,
    },
    {
        "key": "EMAIL_DERIVATION_SOURCES", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "历史子地址来源", "help": "仅兼容历史环境和任务快照；子邮箱现由 Email Butler 管理",
        "editable": False,
    },
    {
        "key": "EMAIL_DERIVATION_MAX_CHILDREN", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "历史子地址额度", "help": "仅兼容历史环境和任务快照；新生成额度在 Email Butler 管理",
        "editable": False,
    },
    {
        "key": "EMAIL_DERIVATION_TAG_LENGTH", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "历史子地址后缀长度", "help": "仅兼容历史环境和任务快照；新子地址后缀在 Email Butler 管理",
        "editable": False,
    },
    {
        "key": "EMAIL_BUTLER_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Email Butler API 地址", "help": "v2 租约 API 根地址，例如 https://email-butler.leeseven.com/v2；历史固定连接会规范到 v2",
        "storage": "env",
    },
    {
        "key": "EMAIL_BUTLER_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Email Butler API Key", "help": "客户端需授权 openai；读取需要 leases.read/codes.read，导入长租需要 leases.create/leases.long_term，退租需要 leases.release；密钥加密保存",
        "storage": "env", "secret": True,
    },
    {
        "key": "EMAIL_BUTLER_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Email Butler 请求超时(秒)", "help": "单次 HTTP 请求超时，默认 20 秒",
    },
    {
        "key": "GPTMAIL_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "GPTMail API Key", "help": "GPTMail 历史邮箱的取码密钥",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare API 地址", "help": "历史 Cloudflare Worker 邮箱取件与封号信号的 API 根地址，例如 https://mail.example.com",
        "storage": "env",
    },
    {
        "key": "CLOUDFLARE_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare API Key", "help": "匿名可空；admin 模式填 ADMIN_PASSWORD；保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_SIGNAL_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 封号信号 Key", "help": "仅用于查询封号邮件信号，不返回邮件正文；建议使用独立 Key",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_SIGNAL_PATH", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 封号信号路径", "help": "默认 /signals/scan",
    },
    {
        "key": "CLOUDFLARE_AUTH_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 鉴权模式", "help": "none / bearer / x-api-key / x-admin-auth / query-key",
    },
    {
        "key": "CLOUDFLARE_CUSTOM_AUTH", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 全局密码", "help": "Worker PASSWORDS，注入 x-custom-auth；保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_PATH_MESSAGES", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 邮件路径", "help": "默认 /api/mails",
    },
    {
        "key": "CLOUDFLARE_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Cloudflare 请求超时(秒)", "help": "HTTP 请求超时，默认 20",
    },
    {
        "key": "OUTLOOK_FETCH_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Outlook取件模式", "help": "auto=远端优先，远端 402/DEPLOYMENT_DISABLED 自动切 Graph 直连；direct=只用 Microsoft Graph 直连；remote=只用远端服务",
    },
    {
        "key": "OUTLOOK_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Outlook 远端取件地址", "help": "OUTLOOK_FETCH_MODE=remote/auto 时使用的 mail.chatai.codes API 根地址；改为自建兼容服务时填写完整地址",
        "storage": "env",
    },
    {
        "key": "EMAIL_DOMAIN", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "转发域名(cloudflare_domain)", "help": "仅 cloudflare_domain 使用：Email Routing 的域名，如 mydomain.com；与 EMAIL_SOURCE=cloudflare 无关",
    },
    {
        "key": "QQ_EMAIL", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "QQ 邮箱地址", "help": "仅 cloudflare_domain：接收 Email Routing 转发的 QQ 邮箱，如 123456@qq.com",
    },
    {
        "key": "QQ_IMAP_PASSWORD", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "QQ 邮箱 IMAP 授权码", "help": "仅 cloudflare_domain：QQ IMAP 授权码，保存在 .env，不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "MAIL_NEST_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "MailNest API Key", "help": "MailNest 历史邮箱的取码密钥",
        "storage": "env", "secret": True,
    },
    {
        "key": "MAILCODE_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "MailCode API Key", "help": "读取历史 MailCode 订单所需的 API Key；服务地址固定为官网",
        "storage": "env", "secret": True, "external_url": "https://mailcode.bzb.qzz.io", "external_label": "打开官网",
    },
    {
        "key": "MAILCODE_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "MailCode 请求超时(秒)", "help": "单次 API 请求超时，默认 20 秒",
    },
    {
        "key": "XIGUA_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "西瓜 API 地址", "help": "默认 https://xigua.dasiqo.com",
    },
    {
        "key": "XIGUA_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "西瓜 API Key", "help": "西瓜控制台密钥，仅保存在 .env",
        "storage": "env", "secret": True, "external_url": "https://xigua.dasiqo.com", "external_label": "打开官网",
    },
    {
        "key": "XIGUA_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "西瓜请求超时(秒)", "help": "单次 API 请求超时，默认 20 秒",
    },
    {
        "key": "XIGUA_POLL_ATTEMPTS", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "西瓜取码轮询次数", "help": "最多读取原订单的次数；验证码至少连续确认两次",
    },
    {
        "key": "XIGUA_POLL_INTERVAL", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "西瓜取码间隔(秒)", "help": "轮询默认间隔 5 秒；受 OTP 总等待时间和阶段预算限制",
    },
    {
        "key": "REMAIL_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail API 地址", "help": "开放 API 根地址，默认 https://remail.aishop6.com",
        "storage": "env",
    },
    {
        "key": "REMAIL_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail API Key", "help": "选择 remail 邮箱来源时必填；控制台生成的 API Key，只保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "REMAIL_PROJECT_ID", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Remail 项目 ID", "help": "用于 ChatGPT/OpenAI 验证码的项目 ID，默认 2；以平台项目列表为准",
        "editable": False,
    },
    {
        "key": "REMAIL_EMAIL_SUFFIX", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail 邮箱后缀", "help": "项目下单使用的邮箱后缀，默认 outlook.com",
        "editable": False,
    },
    {
        "key": "REMAIL_SERVICE_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail 服务模式", "help": "purchase 为可重复收件的长效购买；code 为短效接码，后续登录收码受服务有效期限制",
        "editable": False,
    },
    {
        "key": "REMAIL_SUPPLY_POLICY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail 库存策略", "help": "public_only 只使用公开库存；private_first 优先使用自己的库存",
        "editable": False,
    },
    {
        "key": "REMAIL_ORDER_WAIT_SECONDS", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Remail 订单等待(秒)", "help": "订单未立即返回收件凭证时，等待订单详情补齐凭证的最长时间，默认 30 秒",
        "editable": False,
    },
    {
        "key": "REMAIL_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Remail 请求超时(秒)", "help": "单次 HTTP 请求超时，默认 20 秒",
    },
    {
        "key": "CLOUDMAIL_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "CloudMail API 地址", "help": "Cloud Mail Worker/API 地址，例如 https://mail.example.com",
    },
    {
        "key": "CLOUDMAIL_AUTH_TOKEN", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "CloudMail Token", "help": "CloudMail/Cloud Mail API Authorization Token；保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "ICLOUD_HME_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "iCloud HME 服务地址", "help": "本机 icloud-hme sidecar 地址，默认 http://127.0.0.1:8081",
        "storage": "env",
    },
    {
        "key": "ICLOUD_HME_ACCOUNT_ID", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "iCloud 固定账号 ID", "help": "sidecar 中的固定账号 ID；留空自动发现并同步全部 active 账号",
        "storage": "env",
        "editable": False,
    },
    {
        "key": "ICLOUD_HME_API_TOKEN", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "iCloud HME API Token", "help": "本地服务启用鉴权时填写；仅监听 127.0.0.1 时可留空",
        "storage": "env", "secret": True,
    },
    {
        "key": "ICLOUD_HME_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "iCloud 收件请求超时(秒)", "help": "历史邮箱通过固定收件连接拉信的单次请求超时，默认 35",
    },
    {
        "key": "ICLOUD_HME_SYNC_TTL", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "iCloud 同步缓存(秒)", "help": "别名池自动同步的缓存时长，默认 300；连接测试会强制同步",
        "editable": False,
    },
    {
        "key": "ICLOUD_HME_INBOX_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "隐藏邮箱收件模式", "help": "sidecar=iCloud IMAP；forward_imap=本机直接读取 Gmail；forward_butler=Oracle 接收 Gmail 并从 Email Butler PG 缓存取码",
    },
    {
        "key": "ICLOUD_HME_BUTLER_BRIDGE_ENABLED", "file": "email.py", "type": "bool", "group": "邮箱 / OTP",
        "label": "历史隐藏邮箱桥接 Butler", "help": "显式启用后，历史 icloud_hide 地址通过 Butler 严格取码和上报结果；保留原完整地址及归属，不申请新租约。启用前先导入历史身份并迁移收件 profile；回滚须同时恢复原 profile",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_SERVER", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "转发 IMAP 服务器", "help": "Gmail 填 imap.gmail.com",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_PORT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "转发 IMAP 端口", "help": "SSL IMAP 默认 993",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_EMAIL", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "隐藏邮箱最终收件箱", "help": "实际接收隐藏邮箱邮件的最终 Gmail；允许 Apple 先转发到中转邮箱，Butler 严格核对最终投递证据",
        "storage": "env",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_PASSWORD", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Gmail IMAP 应用密码", "help": "forward_imap 模式用于本机直接读取 Gmail；请填写 Gmail 应用专用密码",
        "storage": "env", "secret": True,
    },
    {
        "key": "ICLOUD_HME_AUTO_CREATE", "file": "email.py", "type": "bool", "group": "邮箱 / OTP",
        "label": "库存为空自动创建", "help": "关闭时仅使用已同步别名；开启后池为空会向 Apple 申请一个新隐藏邮箱",
        "editable": False,
    },
    {
        "key": "ICLOUD_HME_CREATE_LABEL_PREFIX", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "新别名标签前缀", "help": "自动创建新隐藏邮箱时使用的标签前缀，默认 turb",
        "editable": False,
    },
    # ---- 浏览器地区画像 ----
    {
        "key": "BROWSER_LOCALE_PROFILE", "file": "browser.py", "type": "str", "group": "浏览器画像",
        "label": "地区画像", "help": "GeoIP 自动画像关闭或检测失败时使用的兜底地区；可选 jp/cn/us/sg/vn，应尽量与代理出口地区一致",
    },

    {
        "key": "AUTO_BROWSER_LOCALE_FROM_IP", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "按出口IP自动画像", "help": "开启后每个 BrowserSession 会用当前代理出口 IP 自动选择语言/时区；失败时回退到地区画像",
    },
    {
        "key": "IP_GEO_TIMEOUT", "file": "browser.py", "type": "float", "group": "浏览器画像",
        "label": "IP定位超时(秒)", "help": "出口 IP 地理信息接口的单次请求超时；接口失败会自动回退，不影响注册",
    },
    {
        "key": "BROWSER_DATA_SAVER_MODE", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "Roxy 本地浏览器省流量模式", "help": "注册核验并保存会话后使用轻量页面，跳过完整首页；需要浏览器设置 2FA 时恢复页面资源。登录认证期间只拦截可选资源和遥测，保留脚本、认证接口及 WebSocket",
    },
    {
        "key": "BROWSER_DATA_SAVER_AUTH_FLOWS", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "认证流程省流量范围", "help": "每行一个流程；默认 token_refresh、live_check、codex_oauth、account_action。注册流程始终跟随总开关",
    },
    {
        "key": "BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "省流量拦截类型", "help": "每行一种，默认 image、media；font 需单独验证页面稳定性；登录所需 script、stylesheet 自动放行；填 [] 可关闭类型拦截",
    },
    {
        "key": "BROWSER_DATA_SAVER_BLOCKED_URL_PATTERNS", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "省流量 URL 规则", "help": "每行一个 URL glob；内置规则仅含遥测/广告，旧配置中的登录脚本/样式拦截自动忽略；不要加入 session、sentinel 或注册接口；填 [] 可关闭 URL 规则",
    },
    {
        "key": "BROWSER_PUBLIC_ASSET_CACHE_MODE", "file": "browser.py", "type": "str", "group": "浏览器画像",
        "label": "公共静态资源缓存", "help": "off=关闭；observe=仅统计候选、不下载或回放；enabled=跨环境复用公开 JS/CSS。AT 刷新允许符合公共缓存响应规则的版本资源携带 Cookie，其他流程保持严格准入；认证接口和账号状态不缓存",
    },
    {
        "key": "BROWSER_PUBLIC_ASSET_CACHE_MAX_MB", "file": "browser.py", "type": "int", "group": "浏览器画像",
        "label": "公共静态缓存上限(MiB)", "help": "注册及账号认证流程共享的公共 JS/CSS 磁盘缓存上限，默认 256 MiB；达到上限后淘汰较少使用的资源",
    },

    # ---- 代理与网络 ----
    {
        "key": "BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "省流量代理域名屏蔽", "help": "仅 Roxy 已领取线路的本机中继生效；连接供应商前拦截指定域名及子域名，默认 dl.google.com、gvt1.com；填 [] 关闭，不估算节省字节",
    },
    {
        "key": "BROWSER_TRAFFIC_DETAIL_LOG", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "资源流量明细日志", "help": "默认关闭；仅记录脱敏资源路径、类型和可观测字节，不保存请求头、正文或查询参数",
    },
    {
        "key": "BROWSER_TRAFFIC_DETAIL_MAX_ENTRIES", "file": "browser.py", "type": "int", "group": "浏览器画像",
        "label": "资源流量明细上限", "help": "每个浏览器任务保留并输出的资源明细上限，默认 2000",
    },
    {
        "key": "BROWSER_JS_COVERAGE_LOG", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "JS 执行覆盖率", "help": "默认关闭；通过现有 Roxy CDP 连接采集各 target 的函数计数及代码范围，不读取源码、参数或返回值；未观察到执行不能证明脚本可安全拦截",
    },
    {
        "key": "BROWSER_JS_COVERAGE_MAX_ENTRIES", "file": "browser.py", "type": "int", "group": "浏览器画像",
        "label": "JS 覆盖率明细上限", "help": "每个浏览器任务的函数诊断记录上限，默认 1000；不支持 Profiler 时继续业务",
    },
    {
        "key": "PROXY_POOL_SOURCE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "代理来源", "help": "注册和账号动作统一从代理池领取；在此选择 1024Proxy、711Proxy 或手动地址。切换只影响后续领取，已发放租约保持到本轮结束",
    },
    {
        "key": "PROXY_POOL_DEFAULT_COUNTRY", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "默认国家", "help": "未指定国家的代理池请求及缺少历史国家的账号动作使用此国家；有历史国家的账号优先沿用，多国套餐查询按查询国家领取。新注册使用注册主链路的注册国家，手动地址也必须通过实际出口国家检测",
    },
    {
        "key": "REGISTRATION_PROXY_MODE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "注册代理来源", "help": "仅在新来源字段缺席时迁移旧 pool/1024 配置；新任务统一向代理池领取，不支持直连。",
    },
    {
        "key": "PROXY_1024_API_URL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "1024Proxy 供给 API", "help": "粘贴白名单 API 完整 URL；代理池按固定 region、time、num 参数补货，任务只领取已检测租约；time 不保证每次领取都是新会话或新 IP；仅保存到 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "PROXY_1024_REGION", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "家宽国家 / 地区", "help": "仅在新国家字段缺席时迁移旧有效国家；新任务按各自业务国家向代理池申请，不再使用随机国家。",
    },
    {
        "key": "PROXY_1024_PROTOCOL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "返回代理协议", "help": "通常填 http；也支持 https、socks5、socks5h，必须与 1024Proxy 生成接口时选择的协议一致",
    },
    {
        "key": "PROXY_1024_SESSION_MINUTES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "粘性时长(分钟)", "help": "默认 30，允许 1~120；延长时间本身不增加按 GB 套餐流量，作为预估的粘性会话窗口，实际可用期仍由供应商决定",
    },
    {
        "key": "PROXY_1024_ROTATE_SESSION_TIME", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "兼容旧会话参数", "help": "仅保留旧配置兼容性；独立代理池使用固定供给参数，不能据此保证新会话或新 IP，线路复用由租约生命周期和供应商行为决定",
    },
    {
        "key": "PROXY_1024_API_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "API/检测超时(秒)", "help": "提取 API 和出口 IP 检测的单次超时，建议 10~20 秒",
    },
    {
        "key": "PROXY_1024_MAX_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "旧提取失败次数", "help": "仅用于供应商配置诊断的旧提取器；独立代理池每轮提取一次，由后台退避补货",
    },
    {
        "key": "PROXY_1024_ACQUIRE_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "后台补货预算(秒)", "help": "锁等待、节流、提取和出口检测共享的预算；在途网络请求受底层超时约束，任务领取等待另行设置",
    },
    {
        "key": "REGISTRATION_PROXY_RETRIES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "注册代理换线重试次数", "help": "注册与续跑关键请求的 HTTP 403 或明确传输故障共用这份换线额度，与供应商无关；保留原身份和已完成步骤，未知写入先恢复认证，不直接重发。",
    },
    {
        "key": "REGISTRATION_PROXY_RETRY_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "注册换线重试间隔(秒)", "help": "同一注册执行更换线路前的等待时间；新线路保持原国家并排除上一实际出口。",
    },
    {
        "key": "ACCOUNT_ACTION_PROXY_RETRIES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "查活/刷新 AT 换线次数", "help": "查活或刷新 AT 在申请代理阶段遇到重复租约时的额外换线次数；不重跑已提交的认证步骤",
    },
    {
        "key": "ACCOUNT_ACTION_PROXY_RETRY_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "查活/刷新 AT 换线间隔(秒)", "help": "查活或刷新 AT 申请新代理前等待的秒数，避免连续命中同一粘性代理窗口",
    },
    {
        "key": "PROXY_1024_VALIDATE", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "旧提取出口检测", "help": "旧供应商诊断入口的检测开关；独立代理池始终检测候选及出口地区，仅向任务发放合格库存",
    },
    {
        "key": "PROXY_1024_VALIDATE_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "同端点检测次数", "help": "出口检测遇到超时、连接或 SSL 瞬时错误时，先重试同一代理；建议 2",
    },
    {
        "key": "PROXY_1024_RECENT_TTL", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "最近 IP 隔离(秒)", "help": "任务释放后多久内拒绝重复分配同一 IP；默认 1800，与 30 分钟粘性时间一致",
    },
    {
        "key": "PROXY_1024_ACQUIRE_INTERVAL", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "提取最小间隔(秒)", "help": "单个进程后台调用提取 API 的最小间隔，默认 0.6 秒，避免瞬间突发",
    },
    {
        "key": "PROXY_711_API_URL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "711Proxy 供给 API", "help": "粘贴动态住宅按流量套餐的提取 API 完整 URL；代理池固定使用粘性会话并关闭提前换 IP，按目标国家提取并检测；仅保存到 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "PROXY_711_PROTOCOL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "返回代理协议", "help": "支持 http、socks5、socks5h；http 支持 HTTPS 目标访问，必须与 711Proxy 生成提取 API 时选择的协议一致",
    },
    {
        "key": "PROXY_711_SESSION_MINUTES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "粘性时长(分钟)", "help": "默认 30，允许 1~180；代理池固定使用粘性会话并关闭提前换 IP，实际可用期仍由供应商决定",
    },
    {
        "key": "PROXY_711_API_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "API/检测超时(秒)", "help": "提取 API 和出口 IP 检测的单次超时，建议 10~20 秒",
    },
    {
        "key": "PROXY_711_ACQUIRE_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "后台补货预算(秒)", "help": "锁等待、节流、提取和出口检测共享的预算；在途网络请求受底层超时约束，任务领取等待另行设置",
    },
    {
        "key": "PROXY_711_VALIDATE_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "同端点检测次数", "help": "出口检测遇到超时、连接或 SSL 瞬时错误时，先重试同一代理；建议 2",
    },
    {
        "key": "PROXY_711_RECENT_TTL", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "最近 IP 隔离(秒)", "help": "任务释放后多久内拒绝重复分配同一 IP；默认 1800，与 30 分钟粘性时间一致",
    },
    {
        "key": "PROXY_711_ACQUIRE_INTERVAL", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "提取最小间隔(秒)", "help": "单个进程后台调用提取 API 的最小间隔，默认 0.6 秒，避免瞬间突发",
    },
    {
        "key": "PROXY_POOL", "file": "proxy.py", "type": "list_str_multiline", "group": "代理与网络",
        "label": "手动代理地址", "help": "每行一个完整代理 URL，支持 http、https、socks5、socks5h；地址进入代理池后统一检测国家和健康状态，列表为空时不能发放租约",
        "storage": "env", "secret": True,
    },
    {
        "key": "PROXY_POOL_COUNTRIES", "file": "proxy.py", "type": "list_str_multiline", "group": "代理与网络",
        "label": "代理池预热国家", "help": "已启用代理来源按此列表额外备货；支持换行、逗号或空格分隔 ISO 两位国家代码。留空不额外预热，不改变注册国家或独立查套餐国家；各国共享全池容量",
    },
    {
        "key": "PROXY_POOL_ENGINE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "代理池引擎", "help": "v1=旧维护线程；v2=每国 producer + 有界队列 + 共享检测 worker（试验，建议先灰度）",
        "restart": True,
    },
    {
        "key": "PROXY_POOL_BATCH_SIZE", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "单次申请数量", "help": "producer 每次向供应商申请的候选数量；只入队当前缺口，多余丢弃",
    },
    {
        "key": "PROXY_POOL_LOW_WATERMARK", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "队列低水位", "help": "某国队列低于该数量且仍有缺口时，producer 才申请下一批",
    },
    {
        "key": "PROXY_POOL_PREFLIGHT_MODE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "目标预检模式", "help": "light=curl_cffi 轻量预检（默认）；rust=sentinel 原生预检（CPU 重）；off=只做 ipinfo",
    },
    {
        "key": "PROXY_POOL_REGISTRATION_PREFLIGHT_ENABLED", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "注册代理目标预检", "help": "默认关闭；开启后代理通过 ipinfo 检测还会用当前注册驱动访问 chatgpt.com 验证；sentinel_rs 走原生 preflight，失败线路直接退役，避免把被 Cloudflare 拦截的 IP 发放给注册任务",
    },
    {
        "key": "PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES", "file": "proxy.py", "type": "list_str_multiline", "group": "代理与网络",
        "label": "注册预检国家", "help": "仅在“注册代理目标预检”开启时生效；留空表示所有国家都预检，填写后只预检这些国家（如 VN,IN），JP 等稳定国家可跳过",
    },
    {
        "key": "PROXY_POOL_MIN_READY", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "代理池最小可用库存", "help": "每个活跃来源/地区预留的空闲线路底数；设为 5 时，后台补足等待任务所需线路后仍以 5 条可立即领取的线路为目标。占用、提取中和复检中不计入可用库存；受供应商可用性和全池容量限制",
    },
    {
        "key": "PROXY_POOL_MAX_SIZE", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "代理池最大容量", "help": "全池提取、检测、可用、使用中及等待轮换的总容量上限；容量不足时优先回收无任务占用的等待轮换线路，冷却和历史状态不占容量",
    },
    {
        "key": "PROXY_POOL_WAIT_TIMEOUT", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "领取最长等待(秒)", "help": "默认 0：代理不足时持续等待补货或线路释放，可手动停止任务；设为正数时才在到期后返回等待超时",
    },
    {
        "key": "PROXY_POOL_MIN_TTL", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "领取最低剩余寿命(秒)", "help": "只有剩余寿命达到该值的库存才允许分配给任务",
    },
    {
        "key": "PROXY_POOL_CHECK_INTERVAL", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "库存复检间隔(秒)", "help": "后台对空闲库存及等待轮换线路复检的间隔；新出口国家匹配后换代，连续失败三次或剩余寿命不足时退役",
    },
    {
        "key": "PROXY_POOL_MAX_IDLE", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "空闲库存回收时间(秒)", "help": "没有等待任务时，来源/地区 profile 长时间未使用后停止继续补充库存",
    },
    {
        "key": "PROXY_POOL_PENDING_MIN_REMAINING", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "队列最低剩余寿命(秒)", "help": "一次申请的线路在队列里等待时，剩余寿命低于该值就丢弃；下一次有缺口/worker 取用时再申请新一批",
    },
    {
        "key": "PROXY_POOL_WORKERS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "代理池后台 worker 数", "help": "单进程后台总预算；补货保留至少一半向上取整，复检最多一半向下取整。一个 worker 时交替处理；热加载后当前维护结束再调整",
        "restart": True,
    },
    {
        "key": "PLAN_CHECK_PROXY_MODE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "旧版套餐网络模式", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "PLAN_CHECK_PROXY", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "旧版套餐专用代理", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
        "storage": "env", "secret": True,
    },
    {
        "key": "ACCOUNT_ACTION_PROXY_MODE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "账号功能代理来源", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
    },
    {
        "key": "ACCOUNT_ACTION_PROXY", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "账号功能固定代理", "help": "仅保留旧配置兼容读取；新领取统一使用代理池当前来源，此值不再决定业务线路。",
        "storage": "env", "secret": True,
    },
    {
        "key": "PLAN_CHECK_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐查询超时(秒)", "help": "查套餐的单次请求超时，建议 10-20 秒；独立于注册请求超时",
    },
    {
        "key": "PLAN_CHECK_MAX_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "套餐查询最大尝试次数", "help": "查套餐遇到网络错误、429、5xx 等临时错误时的重试次数，建议 2 次",
    },
    {
        "key": "PLAN_CHECK_RETRY_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐查询重试间隔(秒)", "help": "查套餐的重试间隔，按尝试次数递增；服务端 Retry-After 优先",
    },
    {
        "key": "PLAN_CHECK_REGISTRATION_RECHECK_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "新账号资格复查延迟(秒)", "help": "新注册 free 账号未发现试用资格或首次查询失败时复查一次；0 表示关闭",
    },
    {
        "key": "PLAN_CHECK_MIN_INTERVAL", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐请求最小间隔(秒)", "help": "限制查套餐请求的启动频率，降低 429 风险",
    },
    {
        "key": "PLAN_CHECK_JITTER", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐请求随机抖动(秒)", "help": "在查套餐请求的最小间隔上增加随机延迟，避免请求过于规律",
    },
    # ---- 提链 ----
    {
        "key": "EXTRACT_LINK_API_BASE", "file": "extract_link.py", "type": "str", "group": "提链",
        "label": "虾扯蛋链 API 地址", "help": "填写虾扯蛋链服务的 API 地址",
    },
    {
        "key": "EXTRACT_LINK_CDK", "file": "extract_link.py", "type": "str", "group": "提链",
        "label": "提链 CDK", "help": "创建提链任务和监听任务事件使用；成功提链扣 1 次",
        "storage": "env", "secret": True,
    },
    {
        "key": "EXTRACT_LINK_TYPE", "file": "extract_link.py", "type": "str", "group": "提链",
        "label": "提链类型", "help": "从提链网站读取当前启用类型；接口不可用时保留备用选项，默认 PIX",
    },
    {
        "key": "EXTRACT_LINK_QUEUE_LIMIT", "file": "extract_link.py", "type": "int", "group": "提链",
        "label": "提链队列上限", "help": "提链并发队列容量；修改后需要重启进程，范围 1-5000",
    },
    {
        "key": "EXTRACT_LINK_POLL_ACTIVE_SECONDS", "file": "extract_link.py", "type": "int", "group": "提链",
        "label": "在动轮询间隔（秒）", "help": "有任务在跑时的刷新间隔，默认 3 秒，范围 1-60",
    },
    {
        "key": "EXTRACT_LINK_POLL_IDLE_SECONDS", "file": "extract_link.py", "type": "int", "group": "提链",
        "label": "静止轮询间隔（秒）", "help": "只剩待支付、没有任务在动时的刷新间隔，默认 15 秒，范围 2-300；待核对和已结束不自动刷",
    },
    {
        "key": "EXTRACT_LINK_POLL_BACKOFF_MAX_SECONDS", "file": "extract_link.py", "type": "int", "group": "提链",
        "label": "失败退避封顶（秒）", "help": "连续读取失败时按 5×2ⁿ 退避，封顶值默认 300 秒，范围 30-1800",
    },
    {
        "key": "EXTRACT_LINK_REQUEST_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链",
        "label": "提链请求超时（秒）", "help": "创建任务和查询余额等 HTTP 请求超时，范围 5-300",
    },
    {
        "key": "EXTRACT_LINK_EVENT_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链",
        "label": "提链事件等待超时（秒）", "help": "等待提链任务事件的最长时间，范围 30-900",
    },
    {"key": "EXTRACT_LINK_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "启用提链工作台", "help": "关闭后禁止新的提链与后续动作"},
    {"key": "EXTRACT_LINK_DEFAULT_PROVIDER", "file": "extract_link.py", "type": "str", "group": "提链", "label": "默认提链平台", "help": "未指定平台时使用的提链服务"},
    {"key": "EXTRACT_LINK_DEFAULT_MODE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "默认执行模式", "help": "默认只提取链接；支付及后续检查需分别显式开启"},
    {"key": "EXTRACT_LINK_BATCH_WORKERS", "file": "extract_link.py", "type": "int", "group": "提链", "label": "提链批次默认并发", "help": "新批次默认同时运行账号数，范围 1-50；每批可覆盖，实际并发还受平台并发限制"},
    {"key": "EXTRACT_LINK_EXTRACT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "允许提取链接", "help": "全局提取能力开关，与平台开关共同生效"},
    {"key": "EXTRACT_LINK_PREFLIGHT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "提链前预检", "help": "提链前检查账号与 AT 状态；默认开启，关闭后直接使用库中保存的 AT"},
    {"key": "EXTRACT_LINK_PREFLIGHT_REFRESH_AT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "预检失败时刷新 AT", "help": "需同时开启提链前预检；仅当预检确认 AT 失效时刷新，默认开启"},
    {"key": "EXTRACT_LINK_MANUAL_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "允许手动支付", "help": "全局手动支付能力开关，与平台开关共同生效"},
    {"key": "EXTRACT_LINK_AUTO_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "允许自动支付", "help": "高风险能力，默认关闭；与平台开关共同生效"},
    {"key": "EXTRACT_LINK_POST_PAYMENT_CHECK_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "支付后检查", "help": "支付后执行账号资格检查；默认关闭"},
    {"key": "EXTRACT_LINK_POST_PAYMENT_REFRESH_AT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "支付后刷新 AT", "help": "需同时开启支付后检查；仅当检查确认 AT 失效时刷新，默认关闭"},
    {"key": "EXTRACT_LINK_POST_PAYMENT_PLAN_CHECK_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "支付后查询套餐", "help": "支付后执行套餐查询；默认关闭"},
    {"key": "EXTRACT_LINK_LEGACY_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "启用虾扯蛋链", "help": "虾扯蛋链平台的启用开关"},
    {"key": "EXTRACT_LINK_LEGACY_EXTRACT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "虾扯蛋链提链", "help": "虾扯蛋链平台的提取开关"},
    {"key": "EXTRACT_LINK_LEGACY_MANUAL_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "虾扯蛋链手动支付", "help": "虾扯蛋链平台的手动支付开关"},
    {"key": "EXTRACT_LINK_LEGACY_AUTO_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "虾扯蛋链自动支付", "help": "高风险能力，默认关闭"},
    {"key": "EXTRACT_LINK_LEGACY_AUTO_PAYMENT_SOURCE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "自动支付来源", "help": "平台自带或独立 XXSYUN；与自动支付开关共同生效，新任务保存当前来源，历史任务来源保持不变"},
    {"key": "EXTRACT_LINK_LEGACY_PAYMENT_CDK", "file": "extract_link.py", "type": "str", "group": "提链", "label": "虾扯蛋链支付扫码 CDK", "help": "仅自动支付来源为平台自带时使用；独立 XXSYUN 不使用此 CDK；与 EXTRACT_LINK_CDK 提链 CDK 分开，加密保存", "secret": True},
    {"key": "EXTRACT_LINK_LEGACY_CONCURRENCY", "file": "extract_link.py", "type": "int", "group": "提链", "label": "虾扯蛋链并发", "help": "虾扯蛋链平台最大并发数，范围 1-50"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "启用 lumen_flow 平台", "help": "新平台默认关闭"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_EXTRACT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "lumen_flow 提链", "help": "lumen_flow 平台的提取开关"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_MANUAL_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "lumen_flow 手动支付", "help": "lumen_flow 平台的手动支付开关"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_AUTO_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "lumen_flow 自动支付", "help": "高风险能力，默认关闭"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_AUTO_PAYMENT_SOURCE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "自动支付来源", "help": "平台自带或独立 XXSYUN；与自动支付开关共同生效，新任务保存当前来源，历史任务来源保持不变"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_CONCURRENCY", "file": "extract_link.py", "type": "int", "group": "提链", "label": "lumen_flow 并发", "help": "lumen_flow 平台最大并发数，范围 1-50"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_DEFAULT_TYPE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "lumen_flow 提链类型", "help": "该平台默认提链类型"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_API_BASE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "lumen_flow API 地址", "help": "lumen_flow 服务 API 地址"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_CDK", "file": "extract_link.py", "type": "str", "group": "提链", "label": "lumen_flow CDK", "help": "提链和平台自带支付共用的 CDK；选择独立 XXSYUN 时仍需用于提链；加密保存", "secret": True},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_REQUEST_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "lumen_flow 请求超时（秒）", "help": "HTTP 请求超时，范围 5-300"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_POLL_INTERVAL", "file": "extract_link.py", "type": "int", "group": "提链", "label": "lumen_flow 轮询间隔（秒）", "help": "任务状态轮询间隔，范围 1-60"},
    {"key": "EXTRACT_LINK_LUMEN_FLOW_EVENT_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "lumen_flow 监控等待（秒）", "help": "本次持续查询的预算，范围 30-900；到期保留远端任务，可继续同步，不代表远端失败"},
    {"key": "EXTRACT_LINK_HUANGUANG_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "启用 huanguang 平台", "help": "新平台默认关闭"},
    {"key": "EXTRACT_LINK_HUANGUANG_EXTRACT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "huanguang 提链", "help": "huanguang 平台的提取开关"},
    {"key": "EXTRACT_LINK_HUANGUANG_MANUAL_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "huanguang 手动支付", "help": "huanguang 平台的手动支付开关"},
    {"key": "EXTRACT_LINK_HUANGUANG_AUTO_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "huanguang 自动支付", "help": "高风险能力，默认关闭"},
    {"key": "EXTRACT_LINK_HUANGUANG_AUTO_PAYMENT_SOURCE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "自动支付来源", "help": "平台自带或独立 XXSYUN；与自动支付开关共同生效，新任务保存当前来源，历史任务来源保持不变"},
    {"key": "EXTRACT_LINK_HUANGUANG_CONCURRENCY", "file": "extract_link.py", "type": "int", "group": "提链", "label": "huanguang 并发", "help": "huanguang 平台最大并发数，范围 1-50"},
    {"key": "EXTRACT_LINK_HUANGUANG_DEFAULT_TYPE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "huanguang 提链类型", "help": "当前平台仅开放 upi；每侧代理池留空时从统一代理池领取 IN 线路"},
    {"key": "EXTRACT_LINK_HUANGUANG_API_BASE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "huanguang API 地址", "help": "huanguang 服务 API 地址"},
    {"key": "EXTRACT_LINK_HUANGUANG_CDK", "file": "extract_link.py", "type": "str", "group": "提链", "label": "幻光提链 CDK", "help": "创建提链任务使用，与支付扫码 CDK 分开；仅保存到 .env", "secret": True},
    {"key": "EXTRACT_LINK_HUANGUANG_PAYMENT_CDK", "file": "extract_link.py", "type": "str", "group": "提链", "label": "幻光支付扫码 CDK", "help": "仅自动支付来源为平台自带时使用，对应平台 chongyun_cdk；独立 XXSYUN 不使用此 CDK；与提链 CDK 分开，加密保存", "secret": True},
    {"key": "EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY", "file": "extract_link.py", "type": "str", "group": "提链", "label": "XXSYUN API Key", "help": "仅平台自带支付路径的幻光后台超时转单使用；独立 XXSYUN 使用“独立支付”分类中的公共 Key；缺少此 Key 时不启用后台转单，不影响幻光扫码；加密保存", "secret": True},
    {"key": "EXTRACT_LINK_HUANGUANG_SCAN_FALLBACK_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "幻光超时后转 XXSYUN", "help": "仅对来源为平台自带的新建自动支付任务生效；独立 XXSYUN 不走此后台转单；提交时交由平台后台执行：90 秒未接单后取消并确认退次才转 XXSYUN；缺少后台转单 Key 时不启用转单，不影响幻光扫码"},
    {"key": "EXTRACT_LINK_HUANGUANG_ENTRY_PROXIES", "file": "extract_link.py", "type": "list_str_multiline", "group": "提链", "label": "幻光入口代理池", "help": "每行一条完整代理 URL，支持 http、https、socks5、socks5h 及认证信息，去重后最多 500 条；填写后发送完整候选列表，留空才从统一代理池领取 IN 线路；仅保存到 .env", "secret": True},
    {"key": "EXTRACT_LINK_HUANGUANG_EXIT_PROXIES", "file": "extract_link.py", "type": "list_str_multiline", "group": "提链", "label": "幻光出口代理池", "help": "每行一条完整代理 URL，支持 http、https、socks5、socks5h 及认证信息，去重后最多 500 条；填写后发送完整候选列表，留空才从统一代理池领取 IN 线路；仅保存到 .env", "secret": True},
    {"key": "EXTRACT_LINK_HUANGUANG_REQUEST_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "huanguang 请求超时（秒）", "help": "HTTP 请求超时，范围 5-300"},
    {"key": "EXTRACT_LINK_HUANGUANG_POLL_INTERVAL", "file": "extract_link.py", "type": "int", "group": "提链", "label": "huanguang 轮询间隔（秒）", "help": "任务状态轮询间隔，范围 1-60"},
    {"key": "EXTRACT_LINK_HUANGUANG_EVENT_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "huanguang 首轮监控等待（秒）", "help": "首次持续查询的预算，范围 30-900；到期后释放执行槽并定时续查原单，不重复提交提链或支付"},
    {"key": "EXTRACT_LINK_HUANGUANG_RECONCILE_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "幻光自动续查总时限（秒）", "help": "原单从首次监控起的自动查询总预算，含首轮监控，范围 60-86400；不含创建原单前等待 CDK 的时间。超时转待核验并保留原单与付款材料"},
    {"key": "EXTRACT_LINK_HUANGUANG_NO_PROGRESS_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "幻光无进展等待（秒）", "help": "连续没有有效状态变化时停止自动查询，范围 60-86400；重复旧进度或查询失败不会刷新进展时间，停止后可手动同步原单"},
    {"key": "EXTRACT_LINK_HUANGUANG_MAX_QUERY_FAILURES", "file": "extract_link.py", "type": "int", "group": "提链", "label": "幻光连续查询失败上限", "help": "连续查询失败达到上限后转待核验，范围 3-100；连续 3 次 HTTP 404 会提前停止。成功读取会清零失败次数，不影响手动同步或重跑"},
    {"key": "EXTRACT_LINK_ANGUANG_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "启用暗光（XXSYUN 一条龙）", "help": "默认关闭；仅支持 UPI 自动支付，平台必自动扫码，不能关闭"},
    {"key": "EXTRACT_LINK_ANGUANG_AUTO_PAYMENT_ENABLED", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "暗光自动支付", "help": "默认关闭；还需开启全局自动支付及暗光平台；平台自动扫码，不能用于纯提链或手动支付"},
    {"key": "EXTRACT_LINK_ANGUANG_API_BASE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "暗光一条龙 API 地址", "help": "一条龙专用入口 https://ytc.xxsyun.xyz/openapi/v1；与普通扫码 API 地址分开"},
    {"key": "EXTRACT_LINK_ANGUANG_API_KEY", "file": "extract_link.py", "type": "str", "group": "提链", "label": "暗光一条虫 Key", "help": "必须单独配置一条虫 Key；普通扫码 Key 不受理，不迁移或复制普通扫码配置；加密保存", "secret": True},
    {"key": "EXTRACT_LINK_ANGUANG_CONCURRENCY", "file": "extract_link.py", "type": "int", "group": "提链", "label": "暗光并发", "help": "暗光平台最大并发数，范围 1-50"},
    {"key": "EXTRACT_LINK_ANGUANG_REQUEST_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "暗光请求超时（秒）", "help": "HTTP 请求超时，范围 5-300"},
    {"key": "EXTRACT_LINK_ANGUANG_POLL_INTERVAL", "file": "extract_link.py", "type": "int", "group": "提链", "label": "暗光轮询间隔（秒）", "help": "原单查询间隔，范围 10-300，不低于 10 秒"},
    {"key": "EXTRACT_LINK_ANGUANG_PROCESSING_MODE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "暗光处理模式", "help": "STANDARD 使用流光，STRICT 使用 sea；任务创建时固定本次模式"},
    {"key": "EXTRACT_LINK_ANGUANG_PLAN_NAME", "file": "extract_link.py", "type": "str", "group": "提链", "label": "暗光目标套餐", "help": "首版仅接入 ChatGPT Plus（chatgptplusplan），由本地独立核验到账；价格及可用性以平台实际为准"},
    {"key": "EXTRACT_LINK_ANGUANG_AUTO_RETRY", "file": "extract_link.py", "type": "bool", "group": "提链", "label": "暗光平台自动重试", "help": "默认关闭；是否允许平台在同一任务内自动重试，任务创建时固定本次选择"},
    {"key": "EXTRACT_LINK_PAYMENT_XXSYUN_API_BASE", "file": "extract_link.py", "type": "str", "group": "提链", "label": "XXSYUN API 地址", "help": "独立支付平台的 API 根地址；与幻光平台后台备用转单分开配置"},
    {"key": "EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY", "file": "extract_link.py", "type": "str", "group": "提链", "label": "XXSYUN API Key", "help": "独立支付使用的 API Key；加密保存，查询积分可使用当前草稿且不会自动保存", "secret": True},
    {"key": "EXTRACT_LINK_PAYMENT_XXSYUN_REQUEST_TIMEOUT", "file": "extract_link.py", "type": "int", "group": "提链", "label": "XXSYUN 请求超时（秒）", "help": "HTTP 请求超时，范围 5-300"},
    {"key": "EXTRACT_LINK_PAYMENT_XXSYUN_POLL_INTERVAL", "file": "extract_link.py", "type": "int", "group": "提链", "label": "XXSYUN 轮询间隔（秒）", "help": "独立订单查询间隔，范围 10-300；不低于官方建议的 10 秒"},
    {"key": "EXTRACT_LINK_PAYMENT_XXSYUN_CONCURRENCY", "file": "extract_link.py", "type": "int", "group": "提链", "label": "XXSYUN 共享订单并发", "help": "三个提链平台共用的未结束独立支付订单上限，范围 1-50；等待查询仍占用名额"},
    # ---- Codex 配置 ----
    {
        "key": "CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "file": "codex.py", "type": "bool", "group": "Codex",
        "label": "授权后自动上传并启用 sub2api", "help": "新建 Codex OAuth 任务成功确认真实凭证后，自动上传并覆盖同账号、重置错误状态、开启调度；提交任务时固定开关，不主动扫描或发起重授权，不影响 Token 刷新后的同步设置",
    },
    {
        "key": "SUB2API_API_BASE", "file": "sub2api.py", "type": "str", "group": "Codex",
        "label": "sub2 API基址", "help": "sub2api 服务地址；用于 Codex OAuth 授权和凭证上传，例如 http://127.0.0.1:8080",
    },
    {
        "key": "SUB2API_API_KEY", "file": "sub2api.py", "type": "str", "group": "Codex",
        "label": "sub2 API Key", "help": "sub2api 管理接口 API Key；请求头使用 x-api-key；为空则不带鉴权头", "storage": "env", "secret": True,
    },
    {
        "key": "SUB2API_API_TIMEOUT", "file": "sub2api.py", "type": "int", "group": "Codex",
        "label": "sub2 超时", "help": "sub2api 请求超时秒数",
    },
    {
        "key": "C2A_API_BASE", "file": "c2a.py", "type": "str", "group": "C2A",
        "label": "C2A API 基址", "help": "ChatGPT2API/C2A 管理服务地址，例如 https://c2a.example.com。账号页同步按邮箱覆盖或新建账号，巡检按原管理 ID 更新既有账号。AT 更新前要求已关闭自动移除异常和限流账号。",
    },
    {
        "key": "C2A_API_KEY", "file": "c2a.py", "type": "str", "group": "C2A",
        "label": "C2A 管理员 Key", "help": "管理员 Key 保存在 .env（C2A_API_KEY）。首次配置、轮换或清除后，需重启该部署的 Worker 才会生效。", "storage": "env", "secret": True,
    },
    {
        "key": "C2A_API_TIMEOUT", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "C2A 超时", "help": "C2A 查询账号及更新 AT 的单次 HTTP 超时秒数。",
    },
    {
        "key": "C2A_MONITOR_ENABLED", "file": "c2a.py", "type": "bool", "group": "C2A",
        "label": "自动巡检 C2A 异常账号", "help": "发现 AT 已过期、失效或凭据异常的既有账号，修复后更新原账号。关闭时，已受理的修复继续处理。",
    },
    {
        "key": "C2A_MONITOR_INTERVAL_SECONDS", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "巡检间隔（秒）", "help": "两轮自动巡检的最短间隔，默认 300 秒。",
    },
    {
        "key": "C2A_MONITOR_COOLDOWN_SECONDS", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "失败重试冷却（秒）", "help": "同一修复失败后再次调度的最短间隔，默认 300 秒。",
    },
    {
        "key": "C2A_MONITOR_MAX_PER_CYCLE", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "每轮修复账号数上限", "help": "每轮最多调度 1–5000 个账号，默认 500。任务按已有并发限制执行。",
    },
    {"key": "SUB2API_UPLOAD_GROUP_IDS", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "目标分组 ID", "help": "多个分组用逗号分隔；留空保留远端分组。异常巡检范围在定时任务中单独配置"},
    {"key": "SUB2API_UPLOAD_PROXY_ID", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号代理 ID", "help": "填写 Sub2API 中的代理 ID；留空保留原代理"},
    {"key": "SUB2API_UPLOAD_CONCURRENCY", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "远端账号调度并发属性", "help": "这是上传到 Sub2API 账号的远端调度属性，不控制 Turb 本地上传 worker；本地上传上限在并发控制的 Sub2API 上传与同步中维护。正整数；留空保留已有账号配置，新账号采用后端默认值。"},
    {"key": "SUB2API_UPLOAD_PRIORITY", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号优先级", "help": "不小于 0 的整数；留空保留原配置"},
    {"key": "SUB2API_UPLOAD_LOAD_FACTOR", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号负载因子", "help": "大于 0 的整数；留空保留原配置"},
    {"key": "SUB2API_UPLOAD_MODELS", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号允许模型", "help": "每行一个或逗号分隔；填写后更新模型映射，留空保留原映射"},
    {"key": "SUB2API_SYNC_RETRY_ENABLED", "file": "sub2api.py", "type": "bool", "group": "定时任务", "label": "自动补传 sub2api 凭据", "help": "默认关闭；同步失败后仅重传已保存凭据、清错并恢复调度，不重复登录"},
    {"key": "SUB2API_MONITOR_ENABLED", "file": "sub2api.py", "type": "bool", "group": "定时任务", "label": "自动巡检 sub2api 异常账号", "help": "默认关闭；发现所选分组的异常账号后直接进行 Codex 重授权，成功后同步回原远端账号；不会创建注册任务"},
    {"key": "SUB2API_MONITOR_GROUP_IDS", "file": "sub2api.py", "type": "str", "group": "定时任务", "label": "sub2api 巡检分组", "help": "留空扫描全部账号；可查询分组后选择，或填写多个逗号分隔的分组 ID。只影响异常扫描范围"},
    {"key": "SUB2API_MONITOR_INTERVAL_SECONDS", "file": "sub2api.py", "type": "int", "group": "定时任务", "label": "sub2api 巡检间隔（秒）", "help": "两轮检查的最短间隔，默认 300 秒"},
    {"key": "SUB2API_MONITOR_COOLDOWN_SECONDS", "file": "sub2api.py", "type": "int", "group": "定时任务", "label": "sub2api 修复冷却（秒）", "help": "同账号两次自动修复之间的最短间隔，默认 300 秒"},
    {"key": "SUB2API_MONITOR_MAX_PER_CYCLE", "file": "sub2api.py", "type": "int", "group": "定时任务", "label": "sub2api 每轮修复账号数", "help": "每轮最多调度的账号数量，默认 20"},
    # ---- 接码平台 ----
    # ---- Codex：基础 / CPA / sub2api 配置 ----
    {
        "key": "CODEX_AUTH_URL_SOURCE", "file": "codex.py", "type": "str", "group": "Codex",
        "label": "授权地址来源", "help": "cpa=CPA生成并上传CPA；sub2=sub2生成并上传sub2；local=本地PKCE",
    },
    {
        "key": "CPA_MANAGEMENT_URL", "file": "codex.py", "type": "str", "group": "Codex",
        "label": "CPA 管理地址", "help": "例如 http://localhost:8317/admin/oauth；程序会取 origin 调用 /v0/management/*",
    },
    {
        "key": "CPA_MANAGEMENT_KEY", "file": "codex.py", "type": "str", "group": "Codex",
        "label": "管理密钥", "help": "保存在 .env（CPA_MANAGEMENT_KEY），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "CPA_REQUEST_TIMEOUT", "file": "codex.py", "type": "int", "group": "Codex",
        "label": "CPA 超时(秒)", "help": "请求 CPA 管理接口的超时时间",
    },
    {
        "key": "CPA_CREDENTIAL_CONFIRM_TIMEOUT", "file": "codex.py", "type": "int", "group": "Codex",
        "label": "CPA 凭证确认等待(秒)", "help": "Callback 接收后等待 CPA 生成真实 auth JSON 的最长时间；超时则标记待确认。",
    },
    {
        "key": "CPA_SAVE_CALLBACK_RECEIPT", "file": "codex.py", "type": "bool", "group": "Codex",
        "label": "保存CPA回执", "help": "CPA/sub2 未返回完整授权文件时，在数据库单独保存 callback 回执，不作为可用凭证",
    },

    {
        "key": "CODEX_PHONE_ENABLED", "file": "codex.py", "type": "bool", "group": "接码平台",
        "label": "启用手机接码", "help": "默认开启；关闭后仍可启动 Codex OAuth，遇到手机号或手机短信验证时明确报错退出，不取号、不等短信。接码配置只在开启且实际需要手机验证时检查",
    },
    {
        "key": "SMS_PROVIDER", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "接码通道", "help": "grizzly / l / h；l 的接口约定见 README“本地 L 接码服务”，h 使用 H_API.md 定义的本地取号服务",
    },
    {
        "key": "SMS_COUNTRY", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "国家代码", "help": "传给接码平台的 country；GrizzlySMS 可用逗号填写有序备用列表（如 117,2,148），无号/超价时自动切换；H/L 通道填写单个国家",
    },
    {
        "key": "SMS_SERVICE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "服务/项目代码", "help": "GrizzlySMS/L 作为 service；H 通道作为 H_API.md 的 projectId",
    },
    {
        "key": "SMS_MAX_PRICE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "最高价格上限", "help": "这是允许购买的单号价格上限，不是固定成交价；留空表示不限，实际价格以平台返回为准",
    },
    {
        "key": "SMS_AUTO_SELECT_COUNTRY", "file": "codex.py", "type": "bool", "group": "接码平台",
        "label": "按成功率选国家", "help": "GrizzlySMS 每批次首次接码前，在价格上限内按短信成功率自动选国；同批次后续任务优先沿用",
    },
    {
        "key": "SMS_AUTO_COUNTRY_MIN_RATIO", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "成功率最低统计量", "help": "过滤成功率看似很高但统计量太少的国家；建议保持 25 或更高",
    },
    {
        "key": "SMS_MAX_RETRIES", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "换号重试次数", "help": "一个号收不到短信/被OpenAI拒时换下一个号，最多重试几次",
    },
    {
        "key": "SMS_CODE_WAIT", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "单号等短信上限(秒)", "help": "单个号码等待短信的硬上限；超时后后台取消，不再阻塞注册线程",
    },
    {
        "key": "CODEX_PHONE_TOTAL_TIMEOUT", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "手机验证总预算(秒)", "help": "整段手机验证的硬上限，包含取号、页面操作、等待短信和换号；建议 300",
    },
    {
        "key": "SMS_API_KEY", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "GrizzlySMS API密钥", "help": "GrizzlySMS 平台 API Key，保存在 .env（SMS_API_KEY），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "H_API_BASE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H API 地址", "help": "H 取号服务基础地址，例如 http://localhost:8788",
    },
    {
        "key": "H_ADMIN_AUTH_CODE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H 授权码", "help": "保存在 .env（H_ADMIN_AUTH_CODE），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "H_PHONE_PREFIX", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H 号码前缀", "help": "H 返回号码不含国家码时填写，例如美国 10 位本地号填 1；留空则不补",
    },
    {
        "key": "H_PHONE_ACQUIRE_MODE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H 取号方式", "help": "reusable=优先复用历史可用号码；new=每次都取一个新号码",
    },
    {
        "key": "L_API_BASE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "L API 地址", "help": "L 取号服务基础地址，例如 http://localhost:8788",
    },
    {
        "key": "L_ADMIN_AUTH_CODE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "L 授权码", "help": "保存在 .env（L_ADMIN_AUTH_CODE），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "L_PHONE_PREFIX", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "L 号码前缀", "help": "L 返回号码不含国家码时填写，例如美国 10 位本地号填 1；留空则不补",
    },
]


_OPTIONS: dict[str, tuple[ConfigOption, ...]] = {
    "PROXY_POOL_SOURCE": _options(("1024proxy", "1024Proxy"), ("711proxy", "711Proxy"), ("manual", "手动地址")),
    "ROXY_RANDOM_OS_CHOICES": _options("Windows", "macOS", "Linux", "IOS", "Android"),
    "BROWSER_DATA_SAVER_AUTH_FLOWS": _options(
        ("token_refresh", "刷新 AT"), ("live_check", "账号查活"),
        ("codex_oauth", "Codex OAuth"), ("account_action", "其他账号动作"),
    ),
    "BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES": _options(
        ("image", "图片"), ("media", "音视频"), ("font", "字体"),
    ),
    "BROWSER_PUBLIC_ASSET_CACHE_MODE": _options(
        ("off", "关闭"), ("observe", "仅观察"), ("enabled", "启用本地复用"),
    ),
    "OPENAI_PROTOCOL_VERSION": _options(*PROTOCOL_VERSION_OPTIONS),
    "REGISTRATION_DRIVER": _options(*operation_driver_options("registration")),
    "SENTINEL_RS_LOG_LEVEL": _options(
        ("trace", "trace"), ("debug", "debug"), ("info", "info"),
        ("warn", "warn"), ("error", "error"), ("off", "off"),
    ),
    "REGISTRATION_AUTH_MODE": _options(
        ("password", "优先使用页面密码入口"),
    ),
    "ACCOUNT_PASSWORD_DRIVER": _options(*operation_driver_options("password_setup")),
    "ACCOUNT_PLAN_CHECK_DRIVER": _options(*operation_driver_options("plan_check")),
    "ACCOUNT_LIVE_CHECK_DRIVER": _options(*operation_driver_options("live_check")),
    "ACCOUNT_AT_REFRESH_DRIVER": _options(*operation_driver_options("refresh_at")),
    "ACCOUNT_AUTH_PROFILE_MODE": _options(
        ("current", "当前会话画像（保持现状）"),
        ("account_stable", "账号稳定 Protocol 画像（懒创建）"),
    ),
    "ACCOUNT_EMAIL_CHANGE_PROXY_MODE": _options(
        ("registration", "跟随注册线路"),
        ("direct", "直连"),
        ("pool", "静态代理池"),
        ("provider:1024proxy", "1024Proxy 独立租约"),
    ),
    "ACCOUNT_PASSWORD_PROXY_MODE": _options(
        ("registration", "跟随注册线路"), ("direct", "直连"),
        ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
    ),
    "ACCOUNT_2FA_PROXY_MODE": _options(
        ("registration", "跟随注册线路"), ("direct", "直连"),
        ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
    ),
    "ACCOUNT_PLAN_CHECK_PROXY_MODE": _options(
        ("registration", "跟随注册线路"), ("direct", "直连"),
        ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
    ),
    "ACCOUNT_LIVE_CHECK_PROXY_MODE": _options(
        ("registration", "跟随注册线路"), ("direct", "直连"),
        ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
    ),
    "ACCOUNT_REFRESH_AT_PROXY_MODE": _options(
        ("registration", "跟随注册线路"), ("direct", "直连"),
        ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
    ),
    "ACCOUNT_CODEX_PROXY_MODE": _options(
        ("registration", "跟随注册线路"), ("direct", "直连"),
        ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
    ),
    "TWOFA_DRIVER": _options(*operation_driver_options("twofa")),
    "ACCOUNT_2FA_DRIVER": _options(*operation_driver_options("twofa")),
    "ACCOUNT_CODEX_DRIVER": _options(*operation_driver_options("codex_oauth")),
    "CODEX_OAUTH_DRIVER": _options(*operation_driver_options("codex_oauth")),
    "CLOUDFLARE_AUTH_MODE": _options(
        "none", "bearer", "x-api-key", "x-admin-auth", "query-key"
    ),
    "OUTLOOK_FETCH_MODE": _options(
        ("auto", "远端优先，失败切 Graph"),
        ("remote", "只用远端服务"),
        ("direct", "只用 Microsoft Graph"),
    ),
    "ICLOUD_HME_INBOX_MODE": _options(
        ("sidecar", "sidecar 读取 iCloud IMAP"),
        ("forward_imap", "本机读取 Gmail"),
        ("forward_butler", "Email Butler PG 收件"),
    ),
    "REGISTRATION_PROXY_MODE": _options(
        ("pool", "静态代理池"), ("1024", "1024Proxy 平台 API"), ("none", "直连")
    ),
    "PROXY_1024_PROTOCOL": _options("http", "https", "socks5", "socks5h"),
    "PROXY_711_PROTOCOL": _options("http", "socks5", "socks5h"),
    "PROXY_POOL_ENGINE": _options(("v1", "v1 旧引擎"), ("v2", "v2 每国 producer")),
    "PROXY_POOL_PREFLIGHT_MODE": _options(("light", "轻量预检"), ("rust", "Rust 原生预检"), ("off", "关闭目标预检")),
    "PLAN_CHECK_PROXY_MODE": _options("auto", "proxy", "direct"),
    "ACCOUNT_ACTION_PROXY_MODE": _options(
        ("registration", "跟随注册线路"),
        ("1024", "1024Proxy 独立租约"),
        ("pool", "静态代理池"),
        ("direct", "直连"),
    ),
    "CODEX_AUTH_URL_SOURCE": _options(
        ("cpa", "CPA"), ("sub2", "sub2api"), ("local", "本地 PKCE")
    ),
    "SMS_PROVIDER": _options("grizzly", "l", "h"),
    "H_PHONE_ACQUIRE_MODE": _options(
        ("reusable", "优先复用历史号码"), ("new", "每次取新号码")
    ),
    "BROWSER_LOCALE_PROFILE": _options(
        ("jp", "日本"), ("cn", "中国"), ("us", "美国"), ("sg", "新加坡"), ("vn", "越南")
    ),
    "PROXY_1024_REGION": _options(
        ("", "沿用 API URL"),
        ("US", "美国"), ("JP", "日本"), ("GB", "英国"), ("CA", "加拿大"),
        ("AU", "澳大利亚"), ("DE", "德国"), ("FR", "法国"), ("NL", "荷兰"),
        ("SG", "新加坡"), ("KR", "韩国"), ("HK", "中国香港"), ("TW", "中国台湾"),
        ("ES", "西班牙"), ("IT", "意大利"), ("CH", "瑞士"), ("SE", "瑞典"),
        ("NO", "挪威"), ("PL", "波兰"), ("BR", "巴西"), ("MX", "墨西哥"),
        ("IN", "印度"), ("ID", "印度尼西亚"), ("TH", "泰国"), ("VN", "越南"),
        ("PH", "菲律宾"), ("MY", "马来西亚"), ("AE", "阿联酋"), ("TR", "土耳其"),
        ("Rand", "随机地区"),
    ),
    "EXTRACT_LINK_TYPE": _options(
        ("pix", "PIX"), ("gopay", "GoPay"), ("upi", "UPI"),
        ("ideal", "iDEAL"), ("ideal_short", "iDEAL Short"),
        ("kakao_pay", "Kakao Pay"), ("momo", "MoMo"), ("gcash", "GCash"),
        ("paypal", "PayPal"), ("ph_short", "菲律宾短链"),
    ),
    "EMAIL_SOURCE": _options(
        ("outlook", "Outlook"), ("generic_api", "通用 API"),
        ("cloudflare_domain", "Cloudflare 域名邮箱"), ("cloudflare", "Cloudflare Worker"),
        ("email_butler", "Email Butler"), ("gptmail", "GPTMail"),
        ("mailnest", "MailNest"), ("remail", "Remail"), ("cloudmail", "CloudMail"),
        ("mailcode", "域名邮箱 MailCode"), ("xigua", "西瓜邮箱"),
        ("icloud_hide", "iCloud Hide My Email"),
    ),
    "EMAIL_DERIVATION_SOURCES": _options(("icloud_hide", "iCloud 隐藏邮箱"), ("outlook", "Outlook")),
    "REMAIL_SERVICE_MODE": _options(("purchase", "长效购买"), ("code", "短效接码")),
    "REMAIL_SUPPLY_POLICY": _options(("public_only", "只使用公开库存"), ("private_first", "优先自己的库存")),
    "EXTRACT_LINK_DEFAULT_PROVIDER": _options(("legacy", "虾扯蛋链"), ("lumen_flow", "lumen_flow"), ("huanguang", "huanguang"), ("anguang", "暗光（XXSYUN 一条龙）")),
    "EXTRACT_LINK_ANGUANG_PROCESSING_MODE": _options(("STANDARD", "流光（STANDARD）"), ("STRICT", "sea（STRICT）")),
    "EXTRACT_LINK_ANGUANG_PLAN_NAME": _options(("chatgptplusplan", "ChatGPT Plus")),
    "EXTRACT_LINK_DEFAULT_MODE": _options(("extract_only", "仅提取"), ("manual_payment", "手动支付"), ("auto_payment", "自动支付")),
    "EXTRACT_LINK_LEGACY_AUTO_PAYMENT_SOURCE": _options(("native", "平台自带"), ("xxsyun", "XXSYUN")),
    "EXTRACT_LINK_LUMEN_FLOW_AUTO_PAYMENT_SOURCE": _options(("native", "平台自带"), ("xxsyun", "XXSYUN")),
    "EXTRACT_LINK_HUANGUANG_AUTO_PAYMENT_SOURCE": _options(("native", "平台自带"), ("xxsyun", "XXSYUN")),

}


_ALIASES: dict[str, Mapping[str, str]] = {
    # 旧配置名仍可读取/运行，但公共 API 展示统一为 auto。
    "ACCOUNT_2FA_DRIVER": {"protocol_direct": "auto"},
    "TWOFA_DRIVER": {"protocol_direct": "auto"},
}


_RANGES: dict[str, tuple[int | float | None, int | float | None]] = {
    "TWOFA_REAUTH_MAX_ATTEMPTS": (1, 8),
    "SENTINEL_RS_TIMEOUT_SECONDS": (60, 7200),
    "TWOFA_REAUTH_RETRY_DELAY": (0, 60),
    "BROWSER_PUBLIC_ASSET_CACHE_MAX_MB": (16, 4096),
    "BROWSER_TRAFFIC_DETAIL_MAX_ENTRIES": (1, 10000),
    "BROWSER_JS_COVERAGE_MAX_ENTRIES": (1, 10000),
    "ACCOUNT_BATCH_WORKERS": (1, None),
    **{key: (1, None) for key in CONCURRENCY_WORKER_DEFAULTS},
    "CONCURRENCY_POLICY_REVISION": (1, 1),
    "EXTRACT_LINK_BATCH_WORKERS": (1, 50),
    "EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS": (900, 604800),
    "EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS": (5, 3600),
    "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS": (1, 365),
    "AT_REFRESH_SCAN_INTERVAL_SECONDS": (300, 86400),
    "AT_REFRESH_BEFORE_HOURS": (1, 168),
    "AT_REFRESH_INITIAL_DELAY_SECONDS": (10, 3600),
    "AT_REFRESH_MAX_PER_CYCLE": (1, 200),
    "CODEX_TOKEN_REFRESH_BEFORE_HOURS": (1, 720),
    "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS": (300, 86400),
    "CODEX_TOKEN_REFRESH_INITIAL_DELAY_SECONDS": (10, 3600),
    "CODEX_TOKEN_REFRESH_MAX_PER_CYCLE": (1, 200),
    "REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS": (1, 3600),
    "REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS": (0, 86400),
    "REGISTRATION_FAILURE_DIAGNOSTICS_RESOURCE_LIMIT": (0, 100000),
    "REGISTRATION_FAILURE_DIAGNOSTICS_TEXT_MAX_KB": (1, 10240),
    "REGISTRATION_DEBUG_MAX_HELD_SESSIONS": (0, 10000),
    "REGISTRATION_DEBUG_BODY_MAX_KB": (0, 102400),
    "REGISTRATION_DEBUG_BODY_BUDGET_MB": (0, 102400),
    "REGISTRATION_DEBUG_GLOBAL_BUDGET_MB": (0, 1048576),
    "REGISTRATION_DEBUG_RETENTION_DAYS": (0, 3650),
    "TASK_CENTER_RETENTION_DAYS": (0, 3650),
    "TASK_CENTER_ARCHIVE_RETENTION_DAYS": (0, 3650),
    "REGISTRATION_DEBUG_QUEUE_SIZE": (1, 1000000),
    "ROXY_WINDOW_WAIT_TIMEOUT": (0, 86400),
    "ROXY_WINDOW_WAIT_INTERVAL": (1, 3600),
    "ROXY_CREATE_INTERVAL": (0, 3600),
    "ROXY_CODEX_CALLBACK_TIMEOUT": (1, 86400),
    "OTP_MAX_WAIT": (1, 86400),
    "OTP_RESEND_COUNT": (0, 10),
    "REGISTRATION_AUTO_RETRY_MAX_ATTEMPTS": (0, 10),
    "REGISTRATION_AUTO_RETRY_DELAY_SECONDS": (30, 3600),
    "OTP_POLL_INTERVAL": (1, 3600),
    "EMAIL_DERIVATION_MAX_CHILDREN": (1, 10000),
    "EMAIL_DERIVATION_TAG_LENGTH": (4, 24),
    "EMAIL_BUTLER_REQUEST_TIMEOUT": (1, 3600),
    "REMAIL_PROJECT_ID": (1, None),
    "REMAIL_ORDER_WAIT_SECONDS": (0, 180),
    "REMAIL_REQUEST_TIMEOUT": (1, 120),
    "MAILCODE_REQUEST_TIMEOUT": (1, 120),
    "XIGUA_REQUEST_TIMEOUT": (1, 120),
    "XIGUA_POLL_ATTEMPTS": (2, 300),
    "XIGUA_POLL_INTERVAL": (1, 120),
    "CLOUDFLARE_REQUEST_TIMEOUT": (1, 3600),
    "ICLOUD_HME_REQUEST_TIMEOUT": (1, 3600),
    "ICLOUD_HME_SYNC_TTL": (0, 604800),
    "ICLOUD_HME_FORWARD_IMAP_PORT": (1, 65535),
    "IP_GEO_TIMEOUT": (0.1, 300.0),
    "PROXY_1024_SESSION_MINUTES": (1, 120),
    "PROXY_1024_API_TIMEOUT": (0.1, 300.0),
    "PROXY_1024_MAX_ATTEMPTS": (1, 100),
    "PROXY_1024_ACQUIRE_TIMEOUT": (0.1, 3600.0),
    "EXTRACT_LINK_QUEUE_LIMIT": (1, 5000),
    "EXTRACT_LINK_POLL_ACTIVE_SECONDS": (1, 60),
    "EXTRACT_LINK_POLL_IDLE_SECONDS": (2, 300),
    "EXTRACT_LINK_POLL_BACKOFF_MAX_SECONDS": (30, 1800),
    "EXTRACT_LINK_REQUEST_TIMEOUT": (5, 300),
    "EXTRACT_LINK_EVENT_TIMEOUT": (30, 900),
    "EXTRACT_LINK_LEGACY_CONCURRENCY": (1, 50),
    "EXTRACT_LINK_LUMEN_FLOW_CONCURRENCY": (1, 50),
    "EXTRACT_LINK_LUMEN_FLOW_REQUEST_TIMEOUT": (5, 300),
    "EXTRACT_LINK_LUMEN_FLOW_POLL_INTERVAL": (1, 60),
    "EXTRACT_LINK_LUMEN_FLOW_EVENT_TIMEOUT": (30, 900),
    "EXTRACT_LINK_HUANGUANG_CONCURRENCY": (1, 50),
    "EXTRACT_LINK_HUANGUANG_REQUEST_TIMEOUT": (5, 300),
    "EXTRACT_LINK_HUANGUANG_POLL_INTERVAL": (1, 60),
    "EXTRACT_LINK_HUANGUANG_EVENT_TIMEOUT": (30, 900),
    "EXTRACT_LINK_HUANGUANG_RECONCILE_TIMEOUT": (60, 86400),
    "EXTRACT_LINK_HUANGUANG_NO_PROGRESS_TIMEOUT": (60, 86400),
    "EXTRACT_LINK_HUANGUANG_MAX_QUERY_FAILURES": (3, 100),
    "EXTRACT_LINK_ANGUANG_CONCURRENCY": (1, 50),
    "EXTRACT_LINK_ANGUANG_REQUEST_TIMEOUT": (5, 300),
    "EXTRACT_LINK_ANGUANG_POLL_INTERVAL": (10, 300),
    "EXTRACT_LINK_PAYMENT_XXSYUN_REQUEST_TIMEOUT": (5, 300),
    "EXTRACT_LINK_PAYMENT_XXSYUN_POLL_INTERVAL": (10, 300),
    "EXTRACT_LINK_PAYMENT_XXSYUN_CONCURRENCY": (1, 50),
    "REGISTRATION_PROXY_RETRIES": (0, 3),
    "REGISTRATION_PROXY_RETRY_DELAY": (0, 10.0),
    "ACCOUNT_ACTION_PROXY_RETRIES": (0, 3),
    "ACCOUNT_ACTION_PROXY_RETRY_DELAY": (0, 10.0),
    "ACCOUNT_AT_REFRESH_NETWORK_RETRIES": (0, 5),
    "ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS": (60, 3600),
    "PROXY_1024_VALIDATE_ATTEMPTS": (1, 100),
    "PROXY_1024_RECENT_TTL": (0, 604800),
    "PROXY_1024_ACQUIRE_INTERVAL": (0, 300.0),
    "PROXY_711_SESSION_MINUTES": (1, 180),
    "PROXY_711_API_TIMEOUT": (0.1, 300.0),
    "PROXY_711_ACQUIRE_TIMEOUT": (0.1, 3600.0),
    "PROXY_711_VALIDATE_ATTEMPTS": (1, 100),
    "PROXY_711_RECENT_TTL": (0, 604800),
    "PROXY_711_ACQUIRE_INTERVAL": (0, 300.0),
    "PROXY_POOL_MIN_READY": (0, 1000),
    "PROXY_POOL_MAX_SIZE": (1, 1000),
    "PROXY_POOL_BATCH_SIZE": (1, 900),
    "PROXY_POOL_LOW_WATERMARK": (1, 900),
    "PROXY_POOL_PENDING_MIN_REMAINING": (0, 604800),
    "PROXY_POOL_WAIT_TIMEOUT": (0, 86400),
    "PROXY_POOL_MIN_TTL": (0, 604800),
    "PROXY_POOL_CHECK_INTERVAL": (1, 86400),
    "PROXY_POOL_MAX_IDLE": (0, 604800),
    "PROXY_POOL_WORKERS": (1, 32),
    "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT": (5, 300),
    "PLAN_CHECK_TIMEOUT": (1.0, 60.0),
    "PLAN_CHECK_MAX_ATTEMPTS": (1, 4),
    "PLAN_CHECK_PROXY_REUSE_LIMIT": (1, 100),
    "PLAN_CHECK_RETRY_DELAY": (0, 30.0),
    "PLAN_CHECK_REGISTRATION_RECHECK_DELAY": (0, 30.0),
    "PLAN_CHECK_MIN_INTERVAL": (0, 30.0),
    "PLAN_CHECK_JITTER": (0, 30.0),
    "SUB2API_API_TIMEOUT": (1, 3600),
    "C2A_API_TIMEOUT": (1, 3600),
    "C2A_MONITOR_INTERVAL_SECONDS": (30, 86400),
    "C2A_MONITOR_COOLDOWN_SECONDS": (30, 86400),
    "C2A_MONITOR_MAX_PER_CYCLE": (1, 5000),
    "SUB2API_MONITOR_INTERVAL_SECONDS": (30, 86400),
    "SUB2API_MONITOR_COOLDOWN_SECONDS": (30, 86400),
    "SUB2API_MONITOR_MAX_PER_CYCLE": (1, 200),
    "CPA_REQUEST_TIMEOUT": (1, 3600),
    "CPA_CREDENTIAL_CONFIRM_TIMEOUT": (0, 86400),
    "CPA_CALLBACK_SUBMIT_RETRIES": (0, 100),
    "CPA_CALLBACK_SUBMIT_RETRY_DELAY": (0, 300),
    "SMS_AUTO_COUNTRY_MIN_RATIO": (0, 100),
    "SMS_MAX_RETRIES": (0, 100),
    "SMS_CODE_WAIT": (1, 86400),
    "CODEX_PHONE_TOTAL_TIMEOUT": (1, 86400),
    "H_PHONE_ACQUIRE_MODE": (None, None),
}


# 当前仍需兼容的、但不是 WebUI editable 的环境覆盖。默认值取模块当前
# namespace，避免把运行配置再次复制到这里。
LEGACY_ENV_OVERRIDE_TYPES: Mapping[str, str] = MappingProxyType({
    # 旧套餐队列已退出调度，仅保留模块属性和历史 .env 的类型兼容。
    "PLAN_CHECK_WORKERS": "int",
    "PLAN_CHECK_QUEUE_LIMIT": "int",
    "REJECT_CLOUD_PROXY": "bool",
    "BROWSER_USE_API_KEY": "str",
    "BROWSER_USE_PROXY_COUNTRY_CODE": "str",
    "BROWSER_USE_USE_PROXY": "bool",
    "BROWSER_USE_PROFILE_ID": "str",
    "BROWSER_USE_CDP_BASE": "str",
    "BROWSER_USE_TIMEOUT": "int",
    "BROWSER_USE_SESSION_TIMEOUT": "int",
    "BROWSER_USE_FAST_MODE": "bool",
    "BROWSER_USE_LOG_TIMING": "bool",
    "BROWSER_USE_KEEP_BROWSER_OPEN": "bool",
    "BROWSER_USE_START_URL": "str",
    "CLOAK_HEADLESS": "bool",
    "CLOAK_HUMANIZE": "bool",
    "CLOAK_HUMAN_PRESET": "str",
    "CLOAK_GEOIP": "bool",
    "CLOAK_LOCALE": "str",
    "CLOAK_TIMEZONE": "str",
    "CLOAK_USE_PROXY": "bool",
    "CLOAK_LICENSE_KEY": "str",
    "CLOAK_FINGERPRINT_SEED": "str",
    "CLOAK_USER_DATA_DIR": "str",
    "CLOAK_SELENIUM_TIMEOUT": "int",
    "CLOAK_KEEP_BROWSER_OPEN": "bool",
    "SKYVERN_API_KEY": "str",
    "SKYVERN_API_BASE": "str",
    "SKYVERN_BROWSER_SESSION_TIMEOUT": "int",
    "SKYVERN_BROWSER_PROFILE_ID": "str",
    "SKYVERN_PROXY_LOCATION": "str",
    "SKYVERN_GENERATE_BROWSER_PROFILE": "bool",
    "SKYVERN_AD_BLOCKER": "bool",
    "SKYVERN_BROWSER_TYPE": "str",
    "SKYVERN_KEEP_BROWSER_OPEN": "bool",
    "SKYVERN_START_URL": "str",
    "CPA_CALLBACK_SUBMIT_RETRIES": "int",
    "CPA_CALLBACK_SUBMIT_RETRY_DELAY": "int",
    "QQ_IMAP_SERVER": "str",
    "QQ_IMAP_PORT": "int",
    "OUTLOOK_API_BASE": "str",
    "EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS": "int",
    "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS": "int",
    "EXTRACT_LINK_QUEUE_LIMIT": "int",
    "EXTRACT_LINK_POLL_ACTIVE_SECONDS": "int",
    "EXTRACT_LINK_POLL_IDLE_SECONDS": "int",
    "EXTRACT_LINK_POLL_BACKOFF_MAX_SECONDS": "int",
    "EXTRACT_LINK_REQUEST_TIMEOUT": "int",
    "EXTRACT_LINK_EVENT_TIMEOUT": "int",
    "PROXY_1024_PERSIST_LEASES": "bool",
    "ACCOUNT_TOKEN_REFRESH_DRIVER": "str",
    "ACCOUNT_AUTH_V2_ENABLED": "bool",
    "SUB2API_API_URL": "str",
    "SUB2API_API_AUTH_HEADER": "str",
    "SUB2API_API_AUTH_PREFIX": "str",
    "SUB2_CODEX_API_BASE": "str",
    "SUB2_CODEX_AUTH_URL_PATH": "str",
    "SUB2_CODEX_CALLBACK_PATH": "str",
    "SUB2_CODEX_API_TOKEN": "str",
    "SUB2_CODEX_AUTH_HEADER": "str",
    "SUB2_CODEX_AUTH_PREFIX": "str",
    "SUB2_CODEX_CALLBACK_PAYLOAD_MODE": "str",
})


_RESTART_KEYS = frozenset({
    "SALES_EXECUTOR_ID",
    "WEBUI_AUTH_CODE",
    "WEBUI_SESSION_SECRET",
    "C2A_API_KEY",
    "AT_REFRESH_BEFORE_HOURS",
    "AT_REFRESH_INITIAL_DELAY_SECONDS",
    "AT_REFRESH_MAX_PER_CYCLE",
    "EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS",
    "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS",
    "EXTRACT_LINK_QUEUE_LIMIT",
})

_SECRET_KEYS = frozenset({
    "WEBUI_AUTH_CODE", "WEBUI_SESSION_SECRET", "ROXY_API_TOKEN",
    "EMAIL_BUTLER_API_KEY", "GPTMAIL_API_KEY", "CLOUDFLARE_API_KEY",
    "CLOUDFLARE_SIGNAL_API_KEY", "CLOUDFLARE_CUSTOM_AUTH", "QQ_IMAP_PASSWORD",
    "MAIL_NEST_API_KEY", "REMAIL_API_KEY", "MAILCODE_API_KEY", "XIGUA_API_KEY", "CLOUDMAIL_AUTH_TOKEN",
    "ICLOUD_HME_API_TOKEN", "ICLOUD_HME_FORWARD_IMAP_PASSWORD",
    "PROXY_1024_API_URL", "PROXY_711_API_URL", "PLAN_CHECK_PROXY", "ACCOUNT_ACTION_PROXY",
    "EXTRACT_LINK_CDK", "EXTRACT_LINK_LEGACY_PAYMENT_CDK", "EXTRACT_LINK_LUMEN_FLOW_CDK", "EXTRACT_LINK_HUANGUANG_CDK",
    "EXTRACT_LINK_HUANGUANG_PAYMENT_CDK",
    "EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY",
    "EXTRACT_LINK_ANGUANG_API_KEY",
    "EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY",
    "EXTRACT_LINK_HUANGUANG_ENTRY_PROXIES", "EXTRACT_LINK_HUANGUANG_EXIT_PROXIES",
    "SUB2API_API_KEY", "C2A_API_KEY", "CPA_MANAGEMENT_KEY", "SMS_API_KEY",
    "H_ADMIN_AUTH_CODE", "L_ADMIN_AUTH_CODE", "PROXY_POOL",
})

_HUANGUANG_PROXY_LIST_KEYS = frozenset({
    "EXTRACT_LINK_HUANGUANG_ENTRY_PROXIES", "EXTRACT_LINK_HUANGUANG_EXIT_PROXIES",
})

_PROVIDER_PROXY_KEYS = {
    "ACCOUNT_PASSWORD_PROXY_MODE", "ACCOUNT_2FA_PROXY_MODE",
    "ACCOUNT_PLAN_CHECK_PROXY_MODE", "ACCOUNT_LIVE_CHECK_PROXY_MODE",
    "ACCOUNT_REFRESH_AT_PROXY_MODE", "ACCOUNT_CODEX_PROXY_MODE",
    "ACCOUNT_EMAIL_CHANGE_PROXY_MODE",
}

_DYNAMIC_PATTERNS = {
    "PROXY_1024_REGION": re.compile(r"^(?:[A-Za-z]{2}|Rand)?$"),
    "ROXY_RANDOM_OS_CHOICES": re.compile(r"^[^\r\n]+(?:,[^\r\n]+)*$"),
}

_PLACEHOLDER_EMPTY = {
    "", "-", "—", "无", "空", "none", "null", "n/a", "na", "未设置", "未配置",
}


def _legacy_fields() -> list[dict[str, Any]]:
    """返回兼容旧字段表形状的 schema-owned 定义副本。

    函数名保留是为了减少内部/外部旧调用方的迁移成本；它不再导入
    ``webui.config_editor``。
    """
    return [copy.deepcopy(field) for field in _FIELD_DEFINITIONS]


_LOCAL_EMAIL_SOURCE_VALUES = frozenset({"outlook", "generic_api", "cloudflare_domain", "icloud_hide", "email_butler"})


def _build_fields(legacy_fields: Iterable[Mapping[str, Any]]) -> tuple[ConfigField, ...]:
    from config.runtime import is_bootstrap_key
    fields: list[ConfigField] = []
    seen: set[str] = set()
    for legacy in legacy_fields:
        key = str(legacy.get("key") or "").strip()
        if not key or key in seen:
            continue
        seen.add(key)
        if key not in _DEFAULTS:
            raise RuntimeError(f"schema 缺少默认值: {key}")
        min_value, max_value = _RANGES.get(key, (None, None))
        options = _OPTIONS.get(key, ())
        aliases = MappingProxyType(dict(_ALIASES.get(key, {})))
        hot_edit = "restart" if key in _RESTART_KEYS else "safe"
        fields.append(ConfigField(
            key=key,
            file=legacy.get("file"),
            type=str(legacy.get("type") or "str"),
            default=copy.deepcopy(_DEFAULTS[key]),
            group=str(legacy.get("group") or "其他"),
            label=str(legacy.get("label") or key),
            help=(str(legacy.get("help") or "") if is_bootstrap_key(key) else
                  str(legacy.get("help") or "").replace(".env", "数据库")),
            storage="env" if is_bootstrap_key(key) else "database",
            editable=bool(legacy.get("editable", True)),
            options=options,
            min_value=min_value,
            max_value=max_value,
            secret=key in _SECRET_KEYS or bool(legacy.get("secret")),
            aliases=aliases,
            restart=key in _RESTART_KEYS,
            hot_edit=hot_edit,
            allow_prefix="provider:" if key in _PROVIDER_PROXY_KEYS else None,
            csv_options=tuple(option.value for option in _OPTIONS.get(key, ()) if key in {"EMAIL_SOURCE", "EMAIL_DERIVATION_SOURCES", "ROXY_RANDOM_OS_CHOICES"}),
        ))
    return tuple(fields)


class ConfigSchema:
    """延迟构建、映射兼容的配置 schema registry。"""

    def __init__(self) -> None:
        self._fields: tuple[ConfigField, ...] | None = None
        self._by_key: dict[str, ConfigField] = {}
        self._lock = threading.RLock()

    def _ensure_loaded(self) -> None:
        if self._fields is not None:
            return
        with self._lock:
            if self._fields is None:
                fields = _build_fields(_legacy_fields())
                self._fields = fields
                self._by_key = {field.key: field for field in fields}

    @property
    def fields(self) -> tuple[ConfigField, ...]:
        self._ensure_loaded()
        assert self._fields is not None
        return self._fields

    @property
    def editable_fields(self) -> tuple[ConfigField, ...]:
        return tuple(field for field in self.fields if field.editable)

    def get(self, key: str, default: ConfigField | None = None) -> ConfigField | None:
        self._ensure_loaded()
        return self._by_key.get(key, default)

    def __getitem__(self, key: str) -> ConfigField:
        self._ensure_loaded()
        return self._by_key[key]

    def __contains__(self, key: object) -> bool:
        self._ensure_loaded()
        return key in self._by_key

    def __iter__(self):
        return iter(self.fields)

    def __len__(self) -> int:
        return len(self.fields)

    def keys(self):
        self._ensure_loaded()
        return self._by_key.keys()

    def values(self):
        self._ensure_loaded()
        return self._by_key.values()

    def items(self):
        self._ensure_loaded()
        return self._by_key.items()

    def metadata(self) -> list[dict[str, Any]]:
        return [field.metadata() for field in self.editable_fields]

    def restart_keys(self) -> frozenset[str]:
        return frozenset(field.key for field in self.editable_fields if field.restart)

    def fields_for_module(self, module: str | None, namespace: Mapping[str, Any]) -> list[ConfigField]:
        """返回当前模块应处理的 schema 字段和兼容 env 字段。"""
        fields = [
            field for field in self.fields
            if field.module == module and field.key in namespace
        ]
        known = {field.key for field in fields}
        for key in LEGACY_ENV_OVERRIDE_TYPES:
            if key in namespace and key not in known:
                fields.append(ConfigField(
                    key=key,
                    file=None,
                    type=LEGACY_ENV_OVERRIDE_TYPES[key],
                    default=copy.deepcopy(namespace[key]),
                    group="其他",
                    label=key,
                    help="兼容环境变量",
                    editable=False,
                ))
        return fields

    def editor_metadata(self, legacy_fields: Iterable[Mapping[str, Any]] | None = None) -> list[dict[str, Any]]:
        # 参数只为兼容旧调用方保留；展示、解析和快照都按 key 唯一，
        # 同一定时任务的全部参数只在“定时任务”中维护。
        if legacy_fields is None:
            return self.metadata()
        return [field.metadata() for field in _build_fields(legacy_fields) if field.editable]


CONFIG_SCHEMA = ConfigSchema()
SCHEMA = CONFIG_SCHEMA
CONFIG_FIELDS = CONFIG_SCHEMA
DEFAULTS = MappingProxyType(_DEFAULTS)


def schema_default(key: str) -> Any:
    """取得字段默认值的深拷贝，供 config 子模块声明兼容常量。"""
    try:
        return copy.deepcopy(_DEFAULTS[key])
    except KeyError as exc:
        raise KeyError(f"schema 未定义字段: {key}") from exc


def _normalize_string(value: Any) -> str:
    text = "" if value is None else str(value).strip()
    if text.lower() in {item.lower() for item in _PLACEHOLDER_EMPTY}:
        return ""
    return text


def _coerce(value: Any, field: ConfigField, *, strict: bool) -> Any:
    if field.type == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"true", "1", "yes", "on", "y"}:
                return True
            if normalized in {"false", "0", "no", "off", "n"}:
                return False
        if strict:
            raise ValueError("必须是布尔值")
        raise ValueError("布尔值无法解析")

    if field.type == "int":
        if isinstance(value, bool):
            raise ValueError("必须是整数")
        if isinstance(value, int):
            return value
        text = str(value).strip()
        if not re.fullmatch(r"[+-]?\d+", text):
            raise ValueError("必须是整数")
        return int(text)

    if field.type == "float":
        if isinstance(value, bool):
            raise ValueError("必须是数字")
        try:
            result = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("必须是数字") from exc
        if not math.isfinite(result):
            raise ValueError("必须是有限数字")
        return result

    if field.type == "list_str_multiline":
        if isinstance(value, str):
            try:
                import ast
                parsed = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                parsed = None
            if isinstance(parsed, (list, tuple)):
                values = parsed
            else:
                values = value.splitlines()
        elif isinstance(value, (list, tuple)):
            values = value
        else:
            raise ValueError("必须是字符串列表")
        if field.key in {"PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES"}:
            # NA 是纳米比亚的合法代码，不能按通用空占位过滤。
            return [str(item).strip() for item in values if item is not None and str(item).strip()]
        return [item for item in (_normalize_string(item) for item in values) if item]

    if field.type != "str":
        raise ValueError(f"不支持的类型: {field.type}")
    if isinstance(value, (dict, list, tuple, set)):
        raise ValueError("必须是字符串")
    text = "" if value is None else str(value).strip()
    if field.key in {"PROXY_POOL_DEFAULT_COUNTRY", "REGISTRATION_COUNTRY", "ACCOUNT_AT_REFRESH_COUNTRY"}:
        # NA 是纳米比亚，不是通用空占位。
        return text
    # ``none`` 是通用空占位，但也是 CLOUDFLARE_AUTH_MODE 的合法
    # canonical option；选项值必须先于通用空值语义保留。
    option_values = {option.value.casefold() for option in field.options}
    if text.casefold() in {item.casefold() for item in _PLACEHOLDER_EMPTY}:
        if text.casefold() not in option_values:
            return ""
    return text


def _validate_value(field: ConfigField, value: Any, *, strict: bool) -> Any:
    result = _coerce(value, field, strict=strict)
    if (field.key.startswith("SUB2API_UPLOAD_") or field.key == "SUB2API_MONITOR_GROUP_IDS") and result:
        if field.key in {"SUB2API_UPLOAD_GROUP_IDS", "SUB2API_MONITOR_GROUP_IDS"}:
            parts = re.split(r"[,，\s]+", result)
            if any(not re.fullmatch(r"[1-9]\d*", item) for item in parts if item):
                raise ValueError("分组 ID 必须是逗号分隔的正整数")
            result = ",".join(dict.fromkeys(str(int(item)) for item in parts if item))
        elif field.key in {"SUB2API_UPLOAD_PROXY_ID", "SUB2API_UPLOAD_CONCURRENCY", "SUB2API_UPLOAD_PRIORITY"}:
            if not re.fullmatch(r"\d+", result):
                raise ValueError("必须填写非负整数或留空")
            if int(result) < (0 if field.key == "SUB2API_UPLOAD_PRIORITY" else 1):
                raise ValueError("代理 ID 与并发数必须大于 0，优先级不能小于 0")
            if int(result) > 10000:
                raise ValueError("不能大于 10000")
            result = str(int(result))
        elif field.key == "SUB2API_UPLOAD_LOAD_FACTOR":
            if not re.fullmatch(r"[1-9]\d*", result) or int(result) > 10000:
                raise ValueError("负载因子必须是 1-10000 的整数")
    if field.key == "BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS":
        normalized = []
        for host in result:
            host = str(host).lower().rstrip(".").removeprefix("*.")
            if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,62}\.)+[a-z0-9-]{2,63}", host):
                raise ValueError("仅填写域名，每行一个；不要包含 URL、端口或路径")
            if host not in normalized:
                normalized.append(host)
        result = normalized
    if field.key in {"PROXY_POOL", *_HUANGUANG_PROXY_LIST_KEYS} and strict:
        from urllib.parse import urlsplit

        for index, address in enumerate(result, 1):
            try:
                parsed = urlsplit(address)
                valid = parsed.scheme in {"http", "https", "socks5", "socks5h"} and bool(parsed.hostname) and bool(parsed.port)
            except ValueError:
                valid = False
            if not valid:
                raise ValueError(f"第 {index} 条代理地址需要完整的协议、主机和有效端口")
        result = list(dict.fromkeys(result))
        if field.key in _HUANGUANG_PROXY_LIST_KEYS and len(result) > 500:
            raise ValueError("去重后最多填写 500 条代理地址")
        return result
    if field.key == "REGISTRATION_COUNTRY":
        from config.countries import ISO_3166_ALPHA2

        parts = [part.strip().upper() for part in re.split(r"[,，\s]+", result) if part.strip()]
        countries = list(dict.fromkeys(parts))
        if not countries or any(country not in ISO_3166_ALPHA2 for country in countries):
            raise ValueError("请选择有效的 ISO 两位国家代码")
        return ",".join(countries)
    if field.key in {"PROXY_POOL_DEFAULT_COUNTRY", "ACCOUNT_AT_REFRESH_COUNTRY"}:
        from config.countries import ISO_3166_ALPHA2

        result = result.upper()
        if field.key == "ACCOUNT_AT_REFRESH_COUNTRY" and not result:
            return ""
        if result not in ISO_3166_ALPHA2:
            raise ValueError("请选择有效的 ISO 两位国家代码")
        return result
    if field.key == "PLAN_CHECK_COUNTRIES":
        from config.countries import normalize_plan_check_countries

        return normalize_plan_check_countries(result)
    if field.key in {"PROXY_POOL_COUNTRIES", "PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES"}:
        from config.countries import normalize_proxy_pool_countries

        return normalize_proxy_pool_countries(result)
    if field.type == "list_str_multiline" and field.options:
        allowed = {option.value.casefold(): option.value for option in field.options}
        normalized = []
        for item in result:
            canonical = allowed.get(item.casefold())
            if canonical is None:
                if strict:
                    raise ValueError("包含未支持的选项")
                canonical = item
            if canonical not in normalized:
                normalized.append(canonical)
        return normalized
    if field.type in {"int", "float"}:
        if field.min_value is not None and result < field.min_value:
            raise ValueError(f"不得小于 {field.min_value}")
        if field.max_value is not None and result > field.max_value:
            raise ValueError(f"不得大于 {field.max_value}")

    if field.type == "str":
        if field.csv_options:
            allowed = {option.value.casefold(): option.value for option in field.options}
            values = list(dict.fromkeys(allowed.get(part.strip().casefold(), part.strip()) for part in result.split(",") if part.strip()))
            invalid = [part for part in values if part not in allowed.values()]
            if invalid and strict:
                raise ValueError("包含未支持的选项")
            result = ",".join(values)
        elif field.options:
            option_values = {option.value.casefold(): option.value for option in field.options}
            lowered = result.casefold()
            if lowered in option_values:
                result = option_values[lowered]
            elif result in field.aliases:
                # 保存 API 采用 canonical 值；运行时覆盖会保留旧 alias。
                result = result
            elif field.allow_prefix and result.startswith(field.allow_prefix) and result[len(field.allow_prefix):].strip():
                result = result
            elif field.key == "PROXY_1024_REGION" and _DYNAMIC_PATTERNS[field.key].fullmatch(result):
                result = result.upper() if result not in {"", "Rand"} else result
            elif strict:
                raise ValueError("不在允许选项中")
        elif field.key in _DYNAMIC_PATTERNS and result and not _DYNAMIC_PATTERNS[field.key].fullmatch(result):
            if strict:
                raise ValueError("格式不合法")

    if field.key == "PROXY_1024_REGION" and result and not _DYNAMIC_PATTERNS[field.key].fullmatch(result):
        if strict:
            raise ValueError("必须是两位地区代码或 Rand")
    return result


def validate_value(key: str, value: Any) -> Any:
    """按 schema 校验并返回用于保存的规范化值。"""
    field = CONFIG_SCHEMA.get(key)
    if field is None:
        raise ConfigValidationError({key: "未定义配置字段"})
    try:
        return _validate_value(field, value, strict=True)
    except ValueError as exc:
        raise ConfigValidationError({key: str(exc)}) from exc


def _cross_field_errors(
    values: Mapping[str, Any],
    *,
    updated_keys: Iterable[str] | None = None,
) -> dict[str, str]:
    """返回依赖多个字段的候选配置错误。"""
    errors: dict[str, str] = {}
    if values.get("USE_EMAIL_SERVICE") and not str(values.get("EMAIL_SOURCE", "")).strip():
        errors["EMAIL_SOURCE"] = "自动取邮箱模式至少启用一个邮箱来源"
    if (
        values.get("ACCOUNT_LIVE_CHECK_DRIVER") == "browser_roxy"
        and not values.get("ACCOUNT_LIVE_CHECK_BROWSER_ENABLED")
    ):
        errors["ACCOUNT_LIVE_CHECK_DRIVER"] = (
            "选择 browser_roxy 前必须开启 ACCOUNT_LIVE_CHECK_BROWSER_ENABLED"
        )
    try:
        pool_min = int(values.get("PROXY_POOL_MIN_READY"))
        pool_max = int(values.get("PROXY_POOL_MAX_SIZE"))
        if pool_min > pool_max:
            errors["PROXY_POOL_MIN_READY"] = "代理池最小可用库存不能超过最大容量"
            errors["PROXY_POOL_MAX_SIZE"] = "代理池最大容量不能小于最小可用库存"
    except (TypeError, ValueError):
        # 各字段自身的类型/范围错误已由 _validate_value 报告。
        pass
    proxy_api_sources = {
        "1024proxy": ("PROXY_1024", "1024Proxy"),
        "711proxy": ("PROXY_711", "711Proxy"),
    }
    source = values.get("PROXY_POOL_SOURCE")
    source_config = proxy_api_sources.get(source)
    try:
        if source_config:
            prefix, label = source_config
            if int(values.get(f"{prefix}_SESSION_MINUTES")) * 60 <= int(values.get("PROXY_POOL_MIN_TTL")):
                errors["PROXY_POOL_MIN_TTL"] = f"最短剩余寿命必须小于 {label} 会话时长，并为出口检测预留时间"
    except (TypeError, ValueError):
        pass
    proxy_supply_keys = {"PROXY_POOL_SOURCE", "PROXY_POOL", *(f"{prefix}_API_URL" for prefix, _ in proxy_api_sources.values())}
    if updated_keys is not None and proxy_supply_keys.intersection(updated_keys):
        if source == "manual" and not values.get("PROXY_POOL"):
            errors["PROXY_POOL"] = "手动来源至少需要一条完整代理地址"
        elif source_config:
            prefix, label = source_config
            api_key = f"{prefix}_API_URL"
            if not str(values.get(api_key) or "").strip():
                errors[api_key] = f"{label} 来源需要配置提取 API"
    return errors


def validate_config_updates(updates: Mapping[str, Any]) -> dict[str, Any]:
    """一次性校验候选配置；任何字段失败都不返回部分结果。"""
    if not isinstance(updates, Mapping) or not updates:
        raise ConfigValidationError("无更新内容")
    if "ACCOUNT_BATCH_WORKERS" in updates:
        raise ConfigValidationError({
            "ACCOUNT_BATCH_WORKERS": "旧账号公共并发已迁移为全局与独立任务类型上限；请在「系统与维护 → 并发控制」预览并保存新策略。",
        }, code="concurrency_config_migrated")
    errors: dict[str, str] = {}
    normalized: dict[str, Any] = {}
    for raw_key, value in updates.items():
        key = str(raw_key)
        field = CONFIG_SCHEMA.get(key)
        if field is None or not field.editable:
            errors[key] = "未定义或不可编辑的配置字段"
            continue
        try:
            normalized[key] = _validate_value(field, value, strict=True)
            if key == "EMAIL_SOURCE" and any(item not in _LOCAL_EMAIL_SOURCE_VALUES for item in normalized[key].split(",") if item):
                raise ValueError("CLI 默认来源仅支持本地邮箱池")
        except ValueError as exc:
            errors[key] = str(exc)

    # 跨字段约束必须针对合并后的候选值判断，支持同一请求同时打开 gate。
    if not errors:
        current = {key: resolution.value for key, resolution in resolve_config().items()}
        current.update(normalized)
        errors.update(_cross_field_errors(current, updated_keys=normalized))

    if errors:
        raise ConfigValidationError(errors)
    return normalized


def _environment_values() -> dict[str, str]:
    from config.env_loader import dotenv_loading_disabled, read_env_file
    from config import runtime

    values = {str(key): str(value) for key, value in os.environ.items()}
    database = runtime.load_values()
    if database is not None:
        # load_values 已清理旧运行环境，重新取值，不能把清理前的副本合回去。
        return {str(key): str(value) for key, value in os.environ.items()}
    # 尚未迁移的只读兼容；正式写入必须先显式迁移。
    if not dotenv_loading_disabled():
        values.update({str(key): str(value) for key, value in read_env_file().items()})
    return values


def _raw_for_field(field: ConfigField, values: Mapping[str, str]) -> tuple[str | None, str | None]:
    if field.key in values:
        return values[field.key], field.key
    # 只在新字段缺席时读取旧配置；显式保存新字段后不再受旧来源影响。
    legacy_source = str(values.get("REGISTRATION_PROXY_MODE", "")).strip().casefold()
    if field.key == "PROXY_POOL_SOURCE" and legacy_source in {"pool", "1024"}:
        return ("manual" if legacy_source == "pool" else "1024proxy"), "REGISTRATION_PROXY_MODE"
    if field.key == "REGISTRATION_COUNTRY":
        # 复用旧池默认国家的完整解析语义，坏旧配置仍沿用当时实际生效的 JP。
        # 显式设置新字段后已由上方直接返回，不再受旧字段影响。
        legacy_country = resolve_field(CONFIG_SCHEMA["PROXY_POOL_DEFAULT_COUNTRY"], values)
        if legacy_country.source == "env":
            return legacy_country.value, legacy_country.source_key
    if field.key == "PROXY_POOL_DEFAULT_COUNTRY":
        from config.countries import ISO_3166_ALPHA2
        from urllib.parse import parse_qs, urlsplit

        country = str(values.get("PROXY_1024_REGION", "")).strip().upper()
        source = "PROXY_1024_REGION"
        if not country:
            try:
                country = parse_qs(urlsplit(values.get("PROXY_1024_API_URL", "")).query).get("region", [""])[0].upper()
                source = "PROXY_1024_API_URL"
            except ValueError:
                country = ""
        if country in ISO_3166_ALPHA2:
            return country, source
    for alias in field.aliases:
        if alias in values:
            return values[alias], alias
    return None, None


def resolve_field(field: ConfigField, values: Mapping[str, str], *, strict: bool = False) -> ConfigResolution:
    raw, source_key = _raw_for_field(field, values)
    if field.key == "REGISTRATION_DRIVER" and raw is not None:
        from config.registration_drivers import normalize_registration_driver

        raw = normalize_registration_driver(raw)
    if field.key == "REGISTRATION_AUTH_MODE" and str(raw or "").strip().lower() == "otp":
        raw = "password"
    if raw is None:
        return ConfigResolution(field.clone_default(), "default", configured=False)
    text = str(raw).strip()
    explicit_empty_list = text == "" and field.key in {"PROXY_POOL", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_COUNTRIES", "EMAIL_SOURCE", "EMAIL_DERIVATION_SOURCES", *_HUANGUANG_PROXY_LIST_KEYS}
    if not text and not explicit_empty_list:
        return ConfigResolution(field.clone_default(), "default", source_key=source_key, configured=False)
    try:
        value = _validate_value(field, raw, strict=True)
    except (TypeError, ValueError):
        if strict:
            raise
        return ConfigResolution(
            field.clone_default(), "default", source_key=source_key, configured=False, invalid=True
        )
    configured = bool(value) if field.secret and field.type == "list_str_multiline" else bool(text)
    return ConfigResolution(value, "env", source_key=source_key, configured=configured)


def resolve_config(
    env_values: Mapping[str, str] | None = None,
    *,
    strict: bool = False,
) -> dict[str, ConfigResolution]:
    """解析运行字段（含只读历史策略）；``strict`` 用于 reload 前的离线候选校验。"""
    values = dict(env_values) if env_values is not None else _environment_values()
    from config import runtime
    database = env_values is None and runtime.database_enabled()

    def resolve(field, *, strict=False):
        resolution = resolve_field(field, values, strict=strict)
        if database and resolution.source == "env" and not runtime.is_bootstrap_key(field.key):
            return ConfigResolution(resolution.value, "database", resolution.source_key,
                                    resolution.configured, resolution.invalid)
        return resolution
    if not strict:
        return {
            field.key: resolve(field)
            for field in CONFIG_SCHEMA.fields
        }

    resolutions: dict[str, ConfigResolution] = {}
    errors: dict[str, str] = {}
    for field in CONFIG_SCHEMA.fields:
        try:
            resolutions[field.key] = resolve(field, strict=True)
        except (TypeError, ValueError) as exc:
            errors[field.key] = str(exc)
    if not errors:
        errors.update(
            _cross_field_errors({key: resolution.value for key, resolution in resolutions.items()})
        )
    if errors:
        raise ConfigValidationError(errors)
    return resolutions


def effective_config() -> dict[str, Any]:
    return {key: resolution.value for key, resolution in resolve_config().items()}


get_effective_config = effective_config


def effective_config_metadata() -> list[dict[str, Any]]:
    """返回 API 字段列表并区分已发布值与尚未 reload 的当前配置。"""
    resolutions = resolve_config()
    published = non_sensitive_snapshot()
    # ``value/source/config_revision`` 是已发布快照；当前环境只放到
    # ``configured_*``。这样外部环境在未 reload 时会显式显示 pending，不能把
    # 尚未生效的值伪装成当前 effective value。
    revision = published.revision
    out: list[dict[str, Any]] = []
    # 每个配置只生成一个展示项，分组与 canonical 定义保持一致。
    for item in CONFIG_SCHEMA.editor_metadata():
        field = CONFIG_SCHEMA.get(item["key"])
        if field is None:
            continue
        resolution = resolutions[field.key]
        configured_value = "" if field.secret else field.public_value(resolution.value)
        published_value = "" if field.secret else published.get(
            field.key,
            field.public_value(field.clone_default()),
        )
        published_source = published.sources.get(field.key, "default")
        published_source_key = field.key if published_source in {"env", "database"} else None
        pending_reload = (
            resolution.invalid
            or resolution.source != published_source
            or (not field.secret and configured_value != published_value)
        )
        item.update({
            # Backward-compatible names now have an explicit published meaning.
            "value": published_value,
            "source": published_source,
            "published_effective_value": published_value,
            "published_effective_source": published_source,
            "published_source_key": published_source_key,
            "published_revision": revision,
            "configured_value": configured_value,
            "configured_source": resolution.source,
            "configured_source_key": resolution.source_key,
            "pending_reload": pending_reload,
            "pending": pending_reload,
            "source_key": published_source_key,
            "configured": bool(resolution.configured),
            "invalid_env": bool(resolution.invalid),
            "config_revision": revision,
        })
        # 不让 secret 的默认/别名/错误信息意外进入响应。
        if field.secret:
            item.pop("default", None)
        out.append(item)
    return out


class ConfigSnapshot:
    """不可变、无敏感字段的任务配置快照。"""

    __slots__ = ("revision", "values", "sources")

    def __init__(self, values: Mapping[str, Any], sources: Mapping[str, str], revision: int):
        object.__setattr__(self, "revision", int(revision))
        object.__setattr__(self, "values", MappingProxyType({
            key: _freeze(value) for key, value in values.items()
        }))
        object.__setattr__(self, "sources", MappingProxyType(dict(sources)))

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError("ConfigSnapshot 是不可变对象")

    def get(self, key: str, default: Any = None) -> Any:
        return self.values.get(key, default)

    def as_dict(self) -> dict[str, Any]:
        return {key: _thaw(value) for key, value in self.values.items()}

    def __getitem__(self, key: str) -> Any:
        return self.values[key]

    def __iter__(self):
        return iter(self.values)

    def __len__(self) -> int:
        return len(self.values)


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, set):
        return frozenset(_freeze(item) for item in value)
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    if isinstance(value, frozenset):
        return {_thaw(item) for item in value}
    return copy.deepcopy(value)


_SNAPSHOT_LOCK = threading.Lock()
_PUBLISHED_SNAPSHOT: ConfigSnapshot | None = None


def build_non_sensitive_snapshot(
    env_values: Mapping[str, str] | None = None,
    *,
    strict: bool = True,
) -> ConfigSnapshot:
    """离线构建含历史策略的候选快照，不发布到全局引用。"""
    resolutions = resolve_config(env_values, strict=strict)
    values = {
        field.key: field.public_value(resolutions[field.key].value)
        for field in CONFIG_SCHEMA.fields
        if not field.secret
    }
    sources = {
        field.key: resolutions[field.key].source
        for field in CONFIG_SCHEMA.fields
    }
    return ConfigSnapshot(values, sources, revision=0)


def publish_config_snapshot(candidate: ConfigSnapshot, *, before_publish=None) -> ConfigSnapshot:
    """将已构建候选以一次 reference swap 发布，并绑定 revision。"""
    if not isinstance(candidate, ConfigSnapshot):
        raise TypeError("candidate 必须是 ConfigSnapshot")
    global _PUBLISHED_SNAPSHOT
    with _SNAPSHOT_LOCK:
        previous = _PUBLISHED_SNAPSHOT
        revision = previous.revision + 1 if previous is not None else 0
        # 构建完整不可变对象后只执行一次全局引用替换；读者拿到的对象中
        # values/sources/revision 永远属于同一版本。
        published = ConfigSnapshot(candidate.values, candidate.sources, revision)
        # Fencing after allocation and under the publication lock prevents a
        # late observer from briefly exposing a candidate it must roll back.
        if before_publish is not None:
            before_publish()
        _PUBLISHED_SNAPSHOT = published
        return published


def _published_snapshot() -> ConfigSnapshot:
    global _PUBLISHED_SNAPSHOT
    snapshot = _PUBLISHED_SNAPSHOT
    if snapshot is not None:
        return snapshot
    # 首次读取兼容坏环境变量的历史回退语义；严格校验留给 reload/save。
    candidate = build_non_sensitive_snapshot(strict=False)
    with _SNAPSHOT_LOCK:
        if _PUBLISHED_SNAPSHOT is None:
            _PUBLISHED_SNAPSHOT = ConfigSnapshot(candidate.values, candidate.sources, 0)
        return _PUBLISHED_SNAPSHOT


def config_revision() -> int:
    return _published_snapshot().revision


def mark_config_revision(candidate: ConfigSnapshot | None = None) -> int:
    """兼容旧调用方；新 reload 应显式传入已预构建候选。"""
    prepared = candidate if candidate is not None else build_non_sensitive_snapshot(strict=True)
    return publish_config_snapshot(prepared).revision


def non_sensitive_snapshot() -> ConfigSnapshot:
    """返回当前已发布的稳定快照；不重新读取环境或逐项拼装。"""
    return _published_snapshot()


get_non_sensitive_snapshot = non_sensitive_snapshot
snapshot_non_sensitive = non_sensitive_snapshot
get_config_snapshot = non_sensitive_snapshot


def render_env_example_section() -> str:
    """仅生成可编辑启动配置，运行配置由数据库拥有。"""
    lines = [
        "# ---- WebUI editable config (generated from config.schema) ----",
        "# 仅保留启动配置；运行配置请在 WebUI 中保存到 PostgreSQL。",
    ]
    current_group = None
    for field in CONFIG_SCHEMA.editable_fields:
        if field.storage != "env":
            continue
        if field.group != current_group:
            current_group = field.group
            lines.extend(["", f"# [{current_group}]"])
        if field.help:
            lines.append(f"# {field.help}")
        if field.options:
            labels = ", ".join(option.value for option in field.options if option.value)
            if labels:
                lines.append(f"# options: {labels}")
        if field.secret or field.default in (None, ""):
            rendered = ""
        elif field.type == "bool":
            rendered = "True" if field.default else "False"
        elif field.type == "list_str_multiline":
            rendered = "\n".join(str(item) for item in field.default)
        else:
            rendered = str(field.default)
        lines.append(f"{field.key}={rendered}")
    lines.extend(["", "# ---- end generated config ----"])
    return "\n".join(lines) + "\n"


def render_env_example() -> str:
    """稳定的 `.env.example` 可编辑配置段生成入口。"""
    return render_env_example_section()


def apply_env_namespace(namespace: dict[str, Any], explicit_schema: Mapping[str, str] | None = None) -> None:
    """供 env_loader 调用的中央环境覆盖实现。"""
    from config.env_loader import ensure_loaded

    ensure_loaded()
    module = namespace.get("__name__")
    if explicit_schema is not None:
        fields = [
            ConfigField(
                key=key,
                file=None,
                type=value_type,
                default=copy.deepcopy(namespace.get(key)),
                group="其他",
                label=key,
                help="兼容环境变量",
                editable=False,
            )
            for key, value_type in explicit_schema.items()
            if key in namespace
        ]
    else:
        fields = CONFIG_SCHEMA.fields_for_module(module, namespace)

    for field in fields:
        raw, _ = _raw_for_field(field, os.environ)
        if raw is None:
            continue
        if not str(raw).strip() and field.key not in {"PROXY_POOL", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_COUNTRIES", "ACCOUNT_AT_REFRESH_COUNTRY", "EMAIL_SOURCE", *_HUANGUANG_PROXY_LIST_KEYS}:
            continue
        try:
            # 兼容旧模块的 protocol_direct 等别名：模块常量保留旧值，API 再公共化。
            namespace[field.key] = _validate_value(field, raw, strict=True)
            if field.type == "str" and raw.strip() in field.aliases:
                namespace[field.key] = raw.strip()
        except (TypeError, ValueError):
            # 与历史 env_value 行为一致：坏环境变量不让进程启动时被单字段击穿，
            # 但 WebUI 保存路径会严格拒绝同样的候选值。
            namespace[field.key] = copy.deepcopy(field.default)


__all__ = [
    "CONFIG_SCHEMA", "SCHEMA", "CONFIG_FIELDS", "DEFAULTS", "ConfigField",
    "ConfigOption", "ConfigResolution", "ConfigSnapshot", "ConfigSchema",
    "ConfigValidationError", "LEGACY_ENV_OVERRIDE_TYPES", "schema_default",
    "validate_value", "validate_config_updates", "resolve_config", "resolve_field",
    "effective_config", "get_effective_config", "effective_config_metadata",
    "non_sensitive_snapshot", "get_non_sensitive_snapshot", "snapshot_non_sensitive",
    "get_config_snapshot", "config_revision", "mark_config_revision",
    "build_non_sensitive_snapshot", "publish_config_snapshot",
    "render_env_example_section", "render_env_example", "apply_env_namespace",
]
