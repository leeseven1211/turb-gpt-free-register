"""优惠查询交替计时与结果比较。"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Mapping, Sequence

from tools.benchmarks.promotion_scenarios import Scenario


def percentile(values: Sequence[float], fraction: float) -> float:
    if not values:
        raise ValueError("没有可统计的样本")
    ordered = sorted(float(value) for value in values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * weight


def summarize_samples(samples: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """汇总有效样本；少于 30 个时明确不生成 P95 字段。"""
    if not samples:
        return {"samples": 0}
    values = [float(item["milliseconds"]) for item in samples]
    summary: dict[str, Any] = {
        "samples": len(values),
        "p50_ms": round(percentile(values, 50), 3),
        "max_ms": round(max(values), 3),
    }
    if len(values) >= 30:
        summary["p95_ms"] = round(percentile(values, 95), 3)
    return summary


def _json_digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _measure(
    operation: str,
    values: Sequence[str],
    *,
    variant: str,
    old_values: Sequence[str] | None = None,
) -> dict[str, Any]:
    from core.storage.benchmarks.promotion_reads import new_count as _new_count, new_facets as _new_facets, new_ids as _new_ids, old_count as _old_count, old_facets as _old_facets, old_ids as _old_ids
    started = time.perf_counter_ns()
    if operation == "list":
        result = (
            _old_ids(old_values if old_values is not None else values)
            if variant == "old_json"
            else _new_ids(values)
        )
        output = {"rows": len(result), "digest": _json_digest(result)}
    elif operation == "count":
        result = (
            _old_count(old_values if old_values is not None else values)
            if variant == "old_json"
            else _new_count(values)
        )
        output = {"rows": int(result), "digest": _json_digest(result)}
    elif operation == "facets":
        result = (
            _old_facets(old_values if old_values is not None else values)
            if variant == "old_json"
            else _new_facets(values)
        )
        output = {"rows": len(result), "facets": result, "digest": _json_digest(result)}
    else:
        raise ValueError(f"未知基准操作 {operation}")
    output.update(
        {
            "milliseconds": round((time.perf_counter_ns() - started) / 1_000_000, 6),
            "variant": variant,
            "operation": operation,
        }
    )
    return output


def _compare_scenario(
    scenario: Scenario,
    *,
    samples: int,
    old_samples: int,
    expected_keys: Sequence[str],
    expected_truth: Mapping[str, set[int]],
    facet_samples: int | None = None,
) -> dict[str, Any]:
    from core.storage.benchmarks.promotion_reads import new_count as _new_count, new_facets as _new_facets, new_ids as _new_ids, old_count as _old_count, old_facets as _old_facets, old_ids as _old_ids
    from tools.benchmarks.promotion_truth import validate_dynamic_facet_truth
    old_values = scenario.old_values if scenario.old_values is not None else scenario.values
    old_ids = _old_ids(old_values)
    new_ids = _new_ids(scenario.values)
    if scenario.compatibility_required and old_ids != new_ids:
        raise AssertionError(
            f"新旧账号集合不等价: {scenario.name}, old={len(old_ids)}, new={len(new_ids)}"
        )
    old_count = _old_count(old_values)
    new_count = _new_count(scenario.values)
    if scenario.compatibility_required and (old_count != new_count or old_count != len(old_ids)):
        raise AssertionError(
            f"新旧总数不等价: {scenario.name}, old={old_count}, new={new_count}, ids={len(old_ids)}"
        )

    measurements: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for operation in ("list", "count", "facets"):
        measurements[operation] = {"old_json": [], "new_projection": []}
        new_limit = facet_samples if operation == "facets" and facet_samples is not None else samples
        old_limit = min(old_samples, new_limit)
        for index in range(new_limit):
            order = ("old_json", "new_projection") if index % 2 == 0 else ("new_projection", "old_json")
            for variant in order:
                if variant == "old_json" and index >= old_limit:
                    continue
                measurements[operation][
                    "old_json" if variant == "old_json" else "new_projection"
                ].append(
                    _measure(
                        operation,
                        scenario.values,
                        variant=variant,
                        old_values=old_values,
                    )
                )
    old_facets = _old_facets(scenario.old_values or scenario.values)
    new_facets = _new_facets(scenario.values)
    old_promotion = old_facets.get("promotion", {})
    new_promotion = new_facets.get("promotion", {})
    new_category_facets = {
        key: value for key, value in new_promotion.items() if key in old_promotion
    }
    old_non_promotion = {
        key: value for key, value in old_facets.items() if key != "promotion"
    }
    new_non_promotion = {
        key: value for key, value in new_facets.items() if key != "promotion"
    }
    if scenario.compatibility_required and (
        old_non_promotion != new_non_promotion or old_promotion != new_category_facets
    ):
        raise AssertionError(
            f"旧 facets 分类不等价: {scenario.name}, "
            f"old={old_facets}, new={new_facets}"
        )
    expected_key_set = set(expected_keys)
    dynamic_facets = {
        key: value for key, value in new_promotion.items()
        if key.startswith("offer_v1_")
    }
    validate_dynamic_facet_truth(dynamic_facets, expected_truth)
    return {
        "name": scenario.name,
        "values": list(scenario.values),
        "matched_accounts": {
            "old_json": len(old_ids),
            "new_projection": len(new_ids),
        },
        "ids_digest": {
            "old_json": _json_digest(old_ids),
            "new_projection": _json_digest(new_ids),
        },
        "compatibility": {
            "ids_equal": old_ids == new_ids,
            "count_equal": old_count == new_count,
            "required": scenario.compatibility_required,
            "old_count": old_count,
            "new_count": new_count,
            "old_values": list(old_values),
        },
        "facet_counts": {"old_json": old_facets, "new_projection": new_facets},
        "facet_compatibility": {
            "old_json_codes": sorted(old_promotion),
            "new_legacy_category_counts": new_category_facets,
            "new_dynamic_keys": sorted(dynamic_facets),
            "dynamic_keys_equal_expected": set(dynamic_facets) == expected_key_set,
            "dynamic_counts_equal_expected": True,
        },
        "measurements": {
            operation: {
                variant: {
                    "summary": summarize_samples(rows),
                    "samples": rows,
                }
                for variant, rows in variants.items()
            }
            for operation, variants in measurements.items()
        },
    }
