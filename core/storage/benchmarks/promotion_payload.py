"""优惠活动的合成输入模型。"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Sequence


@dataclass(frozen=True)
class OfferDefinition:
    """一个合成活动；同一活动可在多个国家重复出现。"""

    name: str
    plan: str
    kind: str
    percentage: int
    periods: int
    period: str = "month"

    def as_record(self, country: str) -> dict[str, Any]:
        return {
            "plan": self.plan,
            "kind": self.kind,
            "eligible": True,
            "country": country,
            "campaign_id": f"synthetic-{self.name}",
            "title": f"合成 {self.name}",
            "discount_percentage": self.percentage,
            "duration_num_periods": self.periods,
            "duration_period": self.period,
        }


def synthetic_offer_definitions() -> tuple[OfferDefinition, ...]:
    """返回九个真实优惠记录，不把动态 facet 数量硬编码成九。"""
    return (
        OfferDefinition("team_free_1m", "team", "free_trial", 100, 1),
        OfferDefinition("go_free_1m", "go", "free_trial", 100, 1),
        OfferDefinition("go_half_1m", "go", "discount", 50, 1),
        OfferDefinition("go_half_2m", "go", "discount", 50, 2),
        OfferDefinition("go_half_3m", "go", "discount", 50, 3),
        OfferDefinition("plus_free_1m", "plus", "free_trial", 100, 1),
        OfferDefinition("plus_half_1m", "plus", "discount", 50, 1),
        OfferDefinition("plus_half_2m", "plus", "discount", 50, 2),
        OfferDefinition("plus_half_3m", "plus", "discount", 50, 3),
    )


def synthetic_expected_offer_names(
    definitions: Sequence[OfferDefinition] | None = None,
) -> tuple[str, ...]:
    """返回合成输入名，便于纯函数测试和报告记录。"""
    return tuple(item.name for item in definitions or synthetic_offer_definitions())


def _numeric(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _percentage_code(value: Any) -> str:
    percentage = _numeric(value)
    if percentage == 100:
        return "100"
    if percentage == 50:
        return "50"
    return "other"


def _periods_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if str(parsed) == str(value).strip() else None


def legacy_offer_codes(
    json_offers: Sequence[dict[str, Any]] | None,
    *,
    legacy_kind: str | None = None,
    legacy_percentage: Any = None,
    legacy_periods: Any = None,
    legacy_period: str | None = None,
) -> list[str]:
    """按旧 JSON/Plus 列语义返回筛选代码。

    ``None`` 表示 ``account_promotions`` 字段缺失，才允许落到旧 Plus 列；
    显式空数组仍表示已确认没有优惠。
    """
    if json_offers is not None:
        result: list[str] = []
        for offer in json_offers:
            if not isinstance(offer, dict) or offer.get("eligible") is not True:
                continue
            plan = str(offer.get("plan") or "").strip().lower()
            kind = str(offer.get("kind") or "").strip().lower()
            if plan == "team":
                if kind in {"free_trial", "discount", "other_promo"}:
                    result.append("team_eligible")
                continue
            if plan not in {"plus", "go"}:
                continue
            percentage = _numeric(offer.get("discount_percentage"))
            if percentage is None or not 0 < percentage <= 100:
                continue
            result.append(f"{plan}_{_percentage_code(percentage)}")
            periods = _periods_int(offer.get("duration_num_periods"))
            period = str(offer.get("duration_period") or "").strip().lower()
            if (
                plan == "plus"
                and percentage == 50
                and periods in {1, 2, 3}
                and period in {"month", "months", "月"}
            ):
                result.append(f"plus_50_{periods}m")
        return list(dict.fromkeys(result))

    kind = str(legacy_kind or "").strip().lower()
    if kind not in {"free_trial", "discount", "other_promo"}:
        return []
    percentage = _numeric(legacy_percentage)
    if percentage is None or not 0 < percentage <= 100:
        return []
    result = [f"plus_{_percentage_code(percentage)}"]
    periods = _periods_int(legacy_periods)
    period = str(legacy_period or "").strip().lower()
    if percentage == 50 and periods in {1, 2, 3} and period in {"month", "months", "月"}:
        result.append(f"plus_50_{periods}m")
    return result


def _random_payload(seed: int, size: int) -> str:
    """生成可复现、低重复度的 ASCII 伪随机字符串，避免压缩造成假提速。"""
    chunks: list[str] = []
    counter = 0
    while sum(len(item) for item in chunks) < size:
        chunks.append(hashlib.sha256(f"promotion-benchmark:{seed}:{counter}".encode()).hexdigest())
        counter += 1
    return "".join(chunks)[:size]


def _offer_records(index: int, definitions: Sequence[OfferDefinition]) -> list[dict[str, Any]] | None:
    """分布式构造单国、多选、多国重复和无优惠账号。"""
    if index % 19 == 0:
        return None
    if index % 23 == 0:
        return []
    records: list[dict[str, Any]] = []
    primary = definitions[index % len(definitions)]
    records.append(primary.as_record("JP" if index % 2 else "US"))
    if index % 7 == 0:
        records.append(primary.as_record("VN"))
    if index % 11 == 0:
        secondary = definitions[(index + 3) % len(definitions)]
        records.append(secondary.as_record("US"))
    if index % 17 == 0:
        secondary = definitions[(index + 5) % len(definitions)]
        records.append(secondary.as_record("JP"))
    return records


def _legacy_columns(
    index: int,
    records_for_account: Sequence[dict[str, Any]] | None,
) -> dict[str, Any]:
    plus = next(
        (
            item
            for item in records_for_account or ()
            if str(item.get("plan") or "").strip().lower() == "plus"
        ),
        None,
    )
    if plus is None and index % 19 != 0:
        return {
            "plus_promo_kind": "none",
            "plus_promo_eligible": False,
            "plus_discount_eligible": False,
        }
    if plus is not None:
        return {
            "plus_promo_kind": str(plus.get("kind") or "unknown"),
            "plus_promo_eligible": True,
            "plus_discount_eligible": str(plus.get("kind") or "").lower()
            in {"discount", "other_discount"},
            "plus_promo_discount_percentage": plus.get("discount_percentage"),
            "plus_promo_duration_num_periods": plus.get("duration_num_periods"),
            "plus_promo_duration_period": plus.get("duration_period"),
        }
    return {
        "plus_promo_kind": "discount",
        "plus_promo_eligible": True,
        "plus_discount_eligible": True,
        "plus_promo_discount_percentage": 50,
        "plus_promo_duration_num_periods": 2,
        "plus_promo_duration_period": "month",
    }


def synthetic_offer_records(index: int, definitions: Sequence[OfferDefinition]):
    return _offer_records(index, definitions)


def legacy_offer_columns(index: int, records_for_account: Sequence[dict[str, Any]] | None):
    return _legacy_columns(index, records_for_account)


def percentage_code(value: Any):
    return _percentage_code(value)
