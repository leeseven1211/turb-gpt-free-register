"""配置字段、选项与解析结果的定义。"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field as dataclass_field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping


_LOCAL_EMAIL_SOURCE_VALUES = frozenset({"outlook", "generic_api", "cloudflare_domain", "icloud_hide", "email_butler"})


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
        if self.key in {"PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_DEFAULT_COUNTRY", "REGISTRATION_COUNTRY", "ACCOUNT_AT_REFRESH_COUNTRY"}:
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
