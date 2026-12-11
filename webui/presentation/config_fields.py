"""将生效配置投影为编辑器字段，标出部署能力与并发迁移限制。"""

_HIDDEN_MAIL_ADAPTER_PREFIXES = (
    "GPTMAIL_", "MAIL_NEST_", "MAILCODE_", "XIGUA_", "CLOUDMAIL_", "OUTLOOK_", "CLOUDFLARE_", "QQ_IMAP_",
)


_HIDDEN_MAIL_ADAPTER_KEYS = frozenset({"EMAIL_DOMAIN", "QQ_EMAIL"})


def project_config_fields(fields: list[dict]) -> list[dict]:
    """筛选兼容字段并补充当前部署下的可编辑状态。"""
    # 旧邮箱适配器继续解析持久配置和任务快照，工作台只显示保留的邮箱设置。
    fields = _deployment_metadata([
        field for field in fields
        if not (
            field["group"] == "邮箱 / OTP"
            and (field["key"] in _HIDDEN_MAIL_ADAPTER_KEYS or field["key"].startswith(_HIDDEN_MAIL_ADAPTER_PREFIXES))
        )
    ])
    for field in fields:
        if field["key"] == "ACCOUNT_BATCH_WORKERS":
            field.update(readonly=True, reason="仅供并发策略迁移预览，不再接受旧键写入。")
        if field["key"] == "CONCURRENCY_POLICY_REVISION":
            field["hidden"] = True
    return fields


def _deployment_metadata(fields: list[dict]) -> list[dict]:
    """保留所有字段与选项，用不可用原因解释部署能力差异。"""
    from config.deployment import (
        BROWSER_DRIVER_KEYS,
        browser_config_update_errors, browser_unavailable_reason,
    )

    reason = browser_unavailable_reason()
    if not reason:
        return fields
    current = {field["key"]: field.get("value") for field in fields}
    browser_only_prefixes = (
        "ROXY_", "BROWSER_DATA_SAVER_", "BROWSER_PUBLIC_ASSET_CACHE_",
        "BROWSER_TRAFFIC_DETAIL_", "BROWSER_JS_COVERAGE_",
    )
    for field in fields:
        key = field["key"]
        if key in BROWSER_DRIVER_KEYS:
            for option in field.get("options", []):
                if browser_config_update_errors({key: option["value"]}, current):
                    option.update(disabled=True, reason=reason)
            if field.get("options") and all(option.get("disabled") for option in field["options"]):
                field.update(readonly=True, reason=reason)
        elif field.get("type") == "bool" and browser_config_update_errors({key: True}, current):
            # 历史 true 值仍允许关闭，关闭后不能重新启用。
            field.update(disable_enable=True, reason=reason)
        elif key.startswith(browser_only_prefixes) or key in {
            "ENABLE_HUMANIZE_BROWSER_ACTIONS", "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED",
        }:
            field.update(readonly=True, reason=reason)
    return fields
