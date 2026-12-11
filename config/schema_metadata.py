"""渲染有效配置元数据和环境示例文本。"""
from __future__ import annotations

from typing import Any, Mapping

from config.schema_fields import CONFIG_SCHEMA
from config.schema_types import ConfigResolution


def project_config_metadata(
    resolutions: Mapping[str, ConfigResolution], published,
) -> list[dict[str, Any]]:
    """从已经解析的配置值和发布快照生成 API 字段。"""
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
