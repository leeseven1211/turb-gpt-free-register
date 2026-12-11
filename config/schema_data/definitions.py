"""按原顺序汇总配置默认值、字段、选项和数值范围。"""
from __future__ import annotations

from typing import Any

from config.operation_drivers import PROTOCOL_VERSION_OPTIONS, operation_driver_options
from config.schema_data.constraints import build_ranges
from config.schema_data.defaults_email import EMAIL_DEFAULTS
from config.schema_data.defaults_integrations import INTEGRATION_DEFAULTS
from config.schema_data.defaults_network import NETWORK_DEFAULTS
from config.schema_data.defaults_registration import REGISTRATION_DEFAULTS
from config.schema_data.fields_browser import BROWSER_FIELDS
from config.schema_data.fields_email import EMAIL_FIELDS
from config.schema_data.fields_integrations import INTEGRATION_FIELDS
from config.schema_data.fields_network import NETWORK_FIELDS
from config.schema_data.fields_registration import REGISTRATION_FIELDS
from config.schema_data.fields_runtime import RUNTIME_FIELDS
from config.schema_data.options import build_options
from config.schema_types import ConfigOption, _options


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
    "CODEX_OAUTH_WORKERS": 3,
    "CODEX_TOKEN_REFRESH_WORKERS": 3,
    "SUB2API_SYNC_WORKERS": 3,
    "C2A_SYNC_WORKERS": 3,
    "EMAIL_IMPORT_WORKERS": 1,
    "SUB2API_SCAN_WORKERS": 1,
    "MAINTENANCE_CHECK_WORKERS": 1,
    "SALES_SYNC_WORKERS": 1,
}
_DEFAULTS: dict[str, Any] = {
    **CONCURRENCY_WORKER_DEFAULTS,
    **REGISTRATION_DEFAULTS,
    **EMAIL_DEFAULTS,
    **NETWORK_DEFAULTS,
    **INTEGRATION_DEFAULTS,
}


_FIELD_DEFINITIONS = [
    *RUNTIME_FIELDS,
    *REGISTRATION_FIELDS,
    *BROWSER_FIELDS,
    *EMAIL_FIELDS,
    *NETWORK_FIELDS,
    *INTEGRATION_FIELDS,
]


_OPTIONS: dict[str, tuple[ConfigOption, ...]] = build_options(_options, PROTOCOL_VERSION_OPTIONS, operation_driver_options)
_RANGES: dict[str, tuple[int | float | None, int | float | None]] = build_ranges(CONCURRENCY_WORKER_DEFAULTS)
