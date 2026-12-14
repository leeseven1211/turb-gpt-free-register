"""优惠基准的独立合成真值。"""
from __future__ import annotations

from typing import Iterable, Mapping, Sequence

from core.storage.benchmarks.promotion_payload import OfferDefinition


def _offer_key(definition: OfferDefinition) -> str:
    from core.storage.accounts.promotion_offers import offer_key

    return str(
        offer_key(
            definition.plan,
            definition.kind,
            definition.percentage,
            definition.periods,
            definition.period,
        )
    )


def synthetic_offer_truth(
    accounts: int,
    definitions: Sequence[OfferDefinition] | None = None,
) -> dict[str, set[int]]:
    """从合成输入本身计算每个动态优惠应命中的账号序号。"""
    from core.storage.benchmarks.promotion_payload import legacy_offer_columns as _legacy_columns, synthetic_offer_records as _offer_records, synthetic_offer_definitions
    if accounts < 1:
        raise ValueError("合成账号数必须为正整数")
    definitions = tuple(definitions or synthetic_offer_definitions())
    truth = {_offer_key(definition): set() for definition in definitions}
    by_record = {
        (
            definition.plan,
            definition.kind,
            definition.percentage,
            definition.periods,
            definition.period,
        ): _offer_key(definition)
        for definition in definitions
    }
    for index in range(1, accounts + 1):
        records = _offer_records(index, definitions)
        for record in records or ():
            key = by_record.get(
                (
                    str(record.get("plan") or ""),
                    str(record.get("kind") or ""),
                    int(record.get("discount_percentage") or 0),
                    int(record.get("duration_num_periods") or 0),
                    str(record.get("duration_period") or ""),
                )
            )
            if key:
                truth[key].add(index)
        if records is None:
            legacy = _legacy_columns(index, records)
            legacy_key = by_record.get(
                (
                    "plus",
                    str(legacy.get("plus_promo_kind") or ""),
                    int(legacy.get("plus_promo_discount_percentage") or 0),
                    int(legacy.get("plus_promo_duration_num_periods") or 0),
                    str(legacy.get("plus_promo_duration_period") or ""),
                )
            )
            if legacy_key:
                truth[legacy_key].add(index)
    return truth


def map_account_ids_to_ordinals(
    account_ids: Iterable[int],
    id_to_ordinal: Mapping[int, int],
) -> set[int]:
    """把数据库 ID 映射为合成序号，不假设 ID 连续或从 1 开始。"""
    return {
        int(id_to_ordinal[account_id])
        for account_id in account_ids
        if account_id in id_to_ordinal
    }


def validate_dynamic_facet_truth(
    promotion_counts: Mapping[str, int],
    expected_truth: Mapping[str, set[int]],
) -> bool:
    """严格校验动态 facet 的完整 key 集合和每个 key 的精确账号数。"""
    expected_keys = set(expected_truth)
    actual_counts = {
        key: int(value)
        for key, value in promotion_counts.items()
        if str(key).startswith("offer_v1_")
    }
    if set(actual_counts) != expected_keys:
        raise AssertionError(
            f"动态 facet key 集合不等价: missing={sorted(expected_keys - set(actual_counts))}, "
            f"extra={sorted(set(actual_counts) - expected_keys)}"
        )
    wrong = {
        key: (actual_counts[key], len(expected_truth[key]))
        for key in expected_keys
        if actual_counts[key] != len(expected_truth[key])
    }
    if wrong:
        raise AssertionError(f"动态 facet count 不等价: {wrong}")
    return True


def _expected_codes(definitions: Sequence[OfferDefinition]) -> tuple[str, ...]:
    """从 Task 1 的规范化 key 反查动态 facet，避免复制摘要算法。"""
    keys = [_offer_key(item) for item in definitions]
    return tuple(dict.fromkeys(keys))
