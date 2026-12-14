# -*- coding: utf-8 -*-
"""优惠投影共用的字段约定及筛选键、标签。"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation

from core.accounts.plans.promotion import PROMO_KINDS, sanitize_promotion_text

TABLE_NAME = "account_promotion_offers"
LEGACY_OFFER_CHECKED_FIELD = "plus_offer_last_checked_at"
LEGACY_OFFER_DURATION_FIELD = "plus_offer_duration_num_periods_exact"
_KEY_PREFIX = "offer_v1_"
_DECIMAL_SYNTAX = r"^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$"
_ASCII_WHITESPACE = " \t\n\r\f\v"
_ASCII_LOWERCASE = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
_PERIOD_ALIASES = {
    "days": "day", "日": "day", "天": "day",
    "weeks": "week", "周": "week", "星期": "week",
    "months": "month", "月": "month", "个月": "month",
    "years": "year", "年": "year",
}
_PERIOD_LABELS = {"day": "天", "week": "周", "month": "个月", "year": "年"}
_PLAN_LABELS = {"team": "Team", "plus": "Plus", "go": "Go"}
_LEGACY_OFFER_COLUMNS = (
    "plus_promo_kind", "plus_discount_eligible", "plus_promo_eligible", "plus_trial_eligible",
    "plus_promo_discount_percentage", "plus_promo_duration_num_periods", "plus_promo_duration_period",
    "plus_promo_campaign_id", "plus_promo_title", "plus_promo_promotion_type", "plus_promo_promotion_type_label",
)
_LEGACY_JSON_FIELDS = (
    "plus_trial_discount_percentage", "plus_trial_duration_num_periods", "plus_trial_duration_period",
    "plus_trial_campaign_id", "plus_trial_title", "plus_trial_promotion_type_label",
)
_OFFER_COLUMNS = (
    "country, offer_key, plan, kind, eligible, discount_percentage, "
    "duration_num_periods, duration_period, stale, legacy_filter_values"
)
_OFFER_UPSERT = """ON CONFLICT (account_id, country, offer_key) DO UPDATE
       SET eligible = excluded.eligible, stale = excluded.stale, legacy_filter_values = excluded.legacy_filter_values
     WHERE (current_offer.eligible, current_offer.stale, current_offer.legacy_filter_values)
        IS DISTINCT FROM (excluded.eligible, excluded.stale, excluded.legacy_filter_values)"""


def _normalized_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip(_ASCII_WHITESPACE).translate(_ASCII_LOWERCASE)


def _normalized_period(value: object) -> str:
    period = _normalized_text(value)
    return _PERIOD_ALIASES.get(period, period)


def _number_text(value: object, *, is_percentage: bool = False) -> str:
    if isinstance(value, str):
        value = value.strip(_ASCII_WHITESPACE)
        if re.fullmatch(_DECIMAL_SYNTAX, value) is None:
            return ""
    elif isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return ""
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return ""
    if not number.is_finite():
        return ""
    if is_percentage:
        if not 0 <= number <= 100:
            return ""
    elif number <= 0:
        return ""
    if number == 0:
        return "0"
    text = format(number, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def offer_key(plan, kind, percentage, periods, period) -> str:
    """生成跨国家和活动标识通用的优惠组合键。"""
    normalized_kind = _normalized_text(kind)
    values = (
        _normalized_text(plan),
        normalized_kind if normalized_kind in PROMO_KINDS else "unknown",
        _number_text(percentage, is_percentage=True),
        _number_text(periods),
        _normalized_period(period),
    )
    # SQL 使用相同的字段顺序、空值表示及 UTF-8 编码。
    digest = hashlib.md5("|".join(values).encode("utf-8"), usedforsecurity=False)
    return _KEY_PREFIX + digest.hexdigest()


def _duration_label(periods: str, period: str) -> str:
    unit = _PERIOD_LABELS.get(period)
    if unit is None:
        unit = " ".join((sanitize_promotion_text(period) or "").split())
    if periods and unit:
        return f" {periods}{unit}"
    if periods:
        return f" {periods}（期限单位未返回）"
    if unit:
        return f"（期限数量未返回，单位为{unit}）"
    return "（期限未返回）"


def offer_label(row: Mapping[str, object]) -> str:
    """用投影字段生成可读筛选标签。"""
    plan = _PLAN_LABELS.get(_normalized_text(row.get("plan")), "")
    kind = _normalized_text(row.get("kind"))
    status = {"none": "无优惠", "unknown": "历史优惠待复查"}.get(kind)
    if status:
        return f"{plan} {status}".strip()
    percentage = _number_text(row.get("discount_percentage"), is_percentage=True)
    details = "（折扣比例未返回）" if not percentage else ""
    if kind == "free_trial":
        description = "免费"
        if percentage and percentage != "100":
            details = f"（记录折扣 {percentage}%）"
    elif kind == "discount":
        if percentage == "50":
            description = "半价"
        else:
            description = f"减 {percentage}%" if percentage else "折扣比例未返回"
        details = ""
    else:
        description = "其他优惠"
        if percentage:
            details = f"（减 {percentage}%）"
    duration = _duration_label(
        _number_text(row.get("duration_num_periods")), _normalized_period(row.get("duration_period")),
    )
    return f"{plan} {description}{duration}{details}".strip()
