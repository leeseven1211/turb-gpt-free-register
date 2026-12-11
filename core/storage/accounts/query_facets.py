"""从同一投影编译列表与分面的带列名筛选条件。"""
from __future__ import annotations

from typing import Any

from core.storage.accounts.query_fields import _filter_values, _plus_plan_predicate
from core.storage.accounts.query_promotions import (
    _offer_filter_values,
    _promotion_filter_values,
    _promotion_offer_predicate,
)


def _account_facet_predicates(
    plan: str, filters: dict[str, str], expressions: dict[str, str], *,
    account_ref: str = "a.id",
    snapshot_presence_ref: str = "a.account_snapshot_presence",
    password_facts: bool = False,
) -> list[tuple[str, str, list[Any]]]:
    """生成带列名的筛选条件，方便统计时仅跳过当前列。"""
    predicates: list[tuple[str, str, list[Any]]] = []
    plans = _filter_values(plan)
    if plans:
        expression = expressions["plan"]
        predicate = f"({expression}) = ANY(%s)"
        params: list[Any] = [plans]
        if "plus" in plans:
            predicate = f"({predicate} OR {_plus_plan_predicate(expression)})"
        predicates.append(("plan", predicate, params))
    for key, expression in expressions.items():
        if key in {"plan", "promotion"}:
            continue
        values = _filter_values(filters.get(key))
        if values:
            if key == "password" and password_facts:
                # 本地有无密码与远端需改密是正交事实，不为 has/none 计算额外状态。
                if {"has", "none"}.issubset(values):
                    predicate = "TRUE"
                else:
                    choices = []
                    if "has" in values:
                        choices.append("a.account_has_password IS TRUE")
                    if "none" in values:
                        choices.append("a.account_has_password IS NOT TRUE")
                    if "change_required" in values:
                        choices.append("a.account_password_change_required IS TRUE")
                    predicate = "(" + " OR ".join(choices) + ")" if choices else "FALSE"
                predicates.append((key, predicate, []))
            else:
                predicate = f"string_to_array(({expression}), ',') && %s::text[]" if key == "password" else f"({expression}) = ANY(%s)"
                predicates.append((key, predicate, [values]))
    promotions = _filter_values(filters.get("promotion") or filters.get("trial"))
    if promotions:
        values = _promotion_filter_values(filters)
        offers = _offer_filter_values(filters)
        categories = [value for value in values if value not in offers and value != "all_none"]
        parts = []
        params = []
        if categories:
            parts.append(f"({expressions['promotion']}) = ANY(%s)")
            params.append(categories)
        if "all_none" in values:
            parts.append(f"{snapshot_presence_ref} = 'none'")
        if offers:
            predicate, predicate_params = _promotion_offer_predicate(offers, account_ref)
            parts.append(predicate)
            params.extend(predicate_params)
        predicates.append(("promotion", f"({' OR '.join(parts)})", params))
    return predicates


def _selected_promotion_match(
    filters: dict[str, str], expressions: dict[str, str], account_ref: str,
) -> tuple[str, list[Any]]:
    """把已选优惠谓词提早投影，避免 VALUES fanout 重复执行 EXISTS。"""
    for key, predicate, params in _account_facet_predicates(
        "", filters, expressions, account_ref=account_ref,
    ):
        if key == "promotion":
            return predicate, params
    return "TRUE", []
