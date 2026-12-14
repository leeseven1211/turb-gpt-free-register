"""优惠基准的查询计划读取。"""
from __future__ import annotations

from typing import Any, Sequence


def _explain_plans(scenarios: Sequence[Any]) -> dict[str, Any]:
    from core.storage import postgres, records
    from core.storage.benchmarks.promotion_predicates import (
        _new_query_sql,
        _old_facets_query,
        _promotion_filter_sql,
        _qualified,
    )
    from core.storage.benchmarks.promotion_reads import _explain

    table = _qualified(postgres, records.ACCOUNTS.name)
    plans: dict[str, Any] = {}
    for scenario in scenarios:
        key = scenario.name
        old_predicate, old_params = _promotion_filter_sql(
            scenario.old_values if scenario.old_values is not None else scenario.values
        )
        new_where, new_params = _new_query_sql(scenario.values)
        old_facet_sql, old_facet_params = _old_facets_query(
            scenario.old_values if scenario.old_values is not None else scenario.values
        )
        offers_table = postgres.qualified("account_promotion_offers")
        plans[key] = {
            "old_count": _explain(
                f"SELECT COUNT(*) FROM {table} a WHERE a.archived IS FALSE AND {old_predicate}",
                old_params,
            ),
            "new_count": _explain(
                f"SELECT COUNT(*) FROM {table} a WHERE {new_where}",
                new_params,
            ),
            "old_complete_id_list": _explain(
                f"SELECT a.id FROM {table} a WHERE a.archived IS FALSE AND {old_predicate} "
                "ORDER BY a.id LIMIT 100 OFFSET 0",
                old_params,
            ),
            "new_complete_id_list": _explain(
                f"SELECT a.id FROM {table} a WHERE {new_where} "
                "ORDER BY a.id LIMIT 100 OFFSET 0",
                new_params,
            ),
            "old_facets_real_semantics": _explain(old_facet_sql, old_facet_params),
            "new_dynamic_facets_cost": _explain(
                f"""SELECT p.offer_key, COUNT(DISTINCT p.account_id)
                      FROM {offers_table} p
                     GROUP BY p.offer_key
                     ORDER BY p.offer_key""",
                [],
            ),
        }
    return plans


def explain_plans(scenarios: Sequence[Any]):
    return _explain_plans(scenarios)
