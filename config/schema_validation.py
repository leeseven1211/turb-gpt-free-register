"""字段类型转换、单项校验及跨字段限制。"""
from __future__ import annotations

import math
import re
from typing import Any, Iterable, Mapping

from config.schema_data.constraints import _DYNAMIC_PATTERNS, _PLACEHOLDER_EMPTY
from config.schema_types import ConfigField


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
        if field.key in {"PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES"}:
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
    if field.key == "PROXY_POOL" and strict:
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
    if field.key in {"PROXY_POOL_COUNTRIES"}:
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
