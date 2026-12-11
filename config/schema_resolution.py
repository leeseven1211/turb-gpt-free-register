"""解析配置来源、历史值和环境覆盖。"""
from __future__ import annotations

import copy
import os
from typing import Any, Mapping

from config.schema_fields import CONFIG_SCHEMA
from config.schema_types import ConfigField, ConfigResolution
from config.schema_validation import _validate_value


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
    explicit_empty_list = text == "" and field.key in {"PROXY_POOL", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_COUNTRIES", "EMAIL_SOURCE", "EMAIL_DERIVATION_SOURCES"}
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
        if not str(raw).strip() and field.key not in {"PROXY_POOL", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_COUNTRIES", "ACCOUNT_AT_REFRESH_COUNTRY", "EMAIL_SOURCE"}:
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
