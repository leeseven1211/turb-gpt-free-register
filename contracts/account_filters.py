"""账号筛选字段、允许值和展示元数据。"""
from __future__ import annotations

from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class AccountFilter:
    key: str
    label: str
    type: str = "multi"
    enum_source: str = "facets"
    labels: dict[str, str] = field(default_factory=dict)
    order: tuple[str, ...] | bool = False
    group: str = ""
    value_pattern: str = ""

    @property
    def values(self) -> tuple[str, ...]:
        # 动态分面通常接受未知值，优惠分面仅接受已知条件或指定格式的组合键。
        return tuple(self.labels) if self.enum_source == "static" or self.value_pattern else ()

    def schema(self) -> dict:
        return {
            "key": self.key,
            "label": self.label,
            "type": self.type,
            "values": list(self.values),
            "enum_source": self.enum_source,
        }


PROMOTION_OFFER_LABELS = {
    "plus_100": "Plus 免费试用", "plus_50": "Plus 半价优惠", "plus_other": "Plus 其他折扣",
    "go_100": "Go 免费试用", "go_50": "Go 半价优惠", "go_other": "Go 其他折扣",
    "plus_50_1m": "Plus 一个月半价", "plus_50_2m": "Plus 二个月半价", "plus_50_3m": "Plus 三个月半价",
    "team_eligible": "Team 优惠",
}
PROMOTION_OFFER_VALUES = tuple(PROMOTION_OFFER_LABELS)
PROMOTION_STATUS_LABELS = {
    "all_none": "无优惠", "none": "Plus 无优惠", "unknown": "历史 Plus 待复查",
    "pending": "待查询 / 查询中", "failed": "查询失败", "not_applicable": "不适用",
}
PROMOTION_OFFER_PATTERN = r"^offer_v1_[0-9a-f]{32}$"
_PROMOTION_OFFER_KEY_RE = re.compile(PROMOTION_OFFER_PATTERN)
PROMOTION_ALIASES = {
    "eligible": ("free_trial",), "ineligible": ("none",), "discount": ("half_price", "other_discount"),
}
PLUS_SCOPES = ("all", "plus", "non_plus")


def is_promotion_offer_key(value: str) -> bool:
    """判断优惠分面使用的动态组合键。"""
    return bool(_PROMOTION_OFFER_KEY_RE.fullmatch(str(value or "")))


ACCOUNT_FILTER_FIELDS = {item.key: item for item in (
    AccountFilter("id", "账号 ID", type="text"),
    AccountFilter("email", "邮箱 / 姓名", type="text"),
    AccountFilter("source", "来源", labels={
        "outlook": "Outlook", "generic_api": "通用 API", "cloudflare_domain": "域名邮箱",
        "cloudflare_temp": "Cloudflare 临时邮箱", "icloud_hide": "iCloud 隐藏邮箱",
        "email_butler": "Email Butler", "manual_import": "手动导入", "gptmail": "GPTMail",
        "mailnest": "MailNest", "remail": "Remail", "cloudmail": "CloudMail",
        "mailcode": "域名邮箱 MailCode", "xigua": "西瓜邮箱",
    }),
    AccountFilter("registration_driver", "注册驱动", enum_source="static", order=True, labels={
        "roxy": "roxy", "roxy_oss": "roxy-public", "protocol": "proto-local", "protocol_oss": "proto-public",
        "protocol_oss_2": "proto-sso", "sentinel_rs": "Rust sentinel-rs", "cloakbrowser": "CloakBrowser（历史）",
        "unknown": "未记录",
    }),
    AccountFilter("token", "Token", enum_source="static", group="account_token",
                  order=("has", "unverified", "expired", "invalid_401", "invalid_403", "invalid_other", "none"), labels={
        "has": "正常", "unverified": "待验证", "none": "无 Token", "expired": "过期", "invalid_401": "失效 · 401",
        "invalid_403": "失效 · 403", "invalid_other": "失效 · 其他",
    }),
    AccountFilter("password", "密码", enum_source="static", order=("change_required", "has", "none"), labels={
        "has": "本地已保存", "none": "本地未保存", "change_required": "需要修改密码",
    }),
    AccountFilter("promotion", "套餐优惠", value_pattern=PROMOTION_OFFER_PATTERN, labels={
        "free_trial": "免费试用", "half_price": "半价优惠", "other_discount": "其他折扣", "other_promo": "其他优惠",
        **PROMOTION_STATUS_LABELS, **PROMOTION_OFFER_LABELS,
    }),
    AccountFilter("totp", "2FA", enum_source="static", labels={"enabled": "已启用", "disabled": "未启用"}),
    AccountFilter("risk", "封号邮件", enum_source="static", labels={"detected": "已收到", "clear": "未发现", "pending": "待处理"}),
    AccountFilter("codex", "Codex", labels={
        "success": "已通过", "retrying": "进行中", "failed": "失败", "stopped": "已停止",
        "deactivated": "已停用", "skipped": "已跳过", "missing": "缺失",
    }),
    AccountFilter("account_status", "账号状态", order=("active", "deactivated"), labels={
        "active": "未废号", "deactivated": "已废号", "unknown": "未查活",
    }),
    AccountFilter("email_status", "邮箱状态", enum_source="static", order=True, labels={
        "invalid": "邮箱失效", "unmarked": "未标记失效",
    }),
    AccountFilter("quota", "额度", labels={
        "five_hour": "5H", "daily": "DAY", "weekly": "WEEKLY", "monthly": "MONTH", "custom": "CUSTOM",
        "other": "其他额度窗口", "pending": "查询中", "failed": "查询失败", "empty": "未返回窗口", "unqueried": "未查询",
    }),
)}


def browser_metadata() -> dict:
    fields = {}
    for key, item in ACCOUNT_FILTER_FIELDS.items():
        schema = item.schema()
        del schema["key"]
        fields[key] = {
            **schema,
            "group": item.group or key,
            "order": list(item.labels if item.order is True else item.order or ()),
            "labels": item.labels,
        }
    promotion_labels = {**fields["promotion"]["labels"], "discount": "折扣优惠"}
    fields["promotion"]["labels"] = promotion_labels
    return {
        "fields": fields,
        "promotion": {
            "pattern": PROMOTION_OFFER_PATTERN,
            "status_order": list(PROMOTION_STATUS_LABELS),
            "legacy_values": [value for value in promotion_labels if value not in PROMOTION_STATUS_LABELS],
        },
    }
