"""优惠基准运行与回执编排。"""
from __future__ import annotations

import argparse
import importlib.metadata
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DATABASE = "turb_test"


def _git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _host_metadata(database_label: str, schema: str, args: argparse.Namespace) -> dict[str, Any]:
    from core.storage import postgres
    from core.storage.benchmarks.isolation import metadata
    database, postgres_version = metadata()
    configured_schema = postgres.schema_name()
    if database != _DEFAULT_DATABASE or configured_schema != schema:
        raise RuntimeError(
            f"实际连接目标不符: database={database!r}, schema={configured_schema!r}"
        )
    return {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "database": database,
        "database_label": database_label,
        "schema": schema,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "postgres_version": postgres_version,
        "psycopg": importlib.metadata.version("psycopg"),
        "current_head": _git("rev-parse", "HEAD"),
        "worktree_dirty": bool(_git("status", "--porcelain")),
        "command": list(sys.argv),
        "arguments": {
            key: str(value) if isinstance(value, Path) else value
            for key, value in vars(args).items()
        },
    }


def _run_isolated(args: argparse.Namespace) -> dict[str, Any]:
    from core.storage.benchmarks.promotion_explain import _explain_plans
    from core.storage.benchmarks.promotion_payload import synthetic_expected_offer_names, synthetic_offer_definitions
    from core.storage.benchmarks.promotion_reads import (
        _account_ordinal_ids,
        _actual_offer_truth,
        _new_count,
        _new_facets,
        _new_ids,
    )
    from core.storage.benchmarks.promotion_seed import _assert_fresh_schema, _relation_sizes, _seed_accounts
    from tools.benchmarks.benchmark_account_promotions import _parser, _require_isolated_environment
    from tools.benchmarks.promotion_measure import _compare_scenario, _json_digest
    from tools.benchmarks.promotion_scenarios import _make_scenarios
    from tools.benchmarks.promotion_truth import (
        _expected_codes,
        map_account_ids_to_ordinals,
        synthetic_offer_truth,
        validate_dynamic_facet_truth,
    )
    database_label, schema = _require_isolated_environment()
    from core.storage import postgres
    from tests.support_pg import drop_schema
    _assert_fresh_schema(schema)

    definitions = synthetic_offer_definitions()
    expected_keys = _expected_codes(definitions)
    try:
        scenarios = _make_scenarios(expected_keys, names=args.scenario)
    except ValueError as exc:
        _parser().error(str(exc))
    result: dict[str, Any] = {
        "metadata": _host_metadata(database_label, schema, args),
        "method": {
            "old": "f298c9c8 等价 JSON account_promotions/legacy Plus 细分类",
            "new": "Task 1 account_promotion_offers 投影 + Task 2 compile_query/account_query_count/account_query_facets",
            "transport": "同一 turb_test schema 的本地 PostgreSQL，零远端请求",
            "alternation": "每个操作每个场景按样本奇偶交替 old_json/new_projection",
            "p95_rule": "样本不足 30 时不输出 p95_ms，尤其是 300000 账号旧路径诊断样本",
            "facet_rule": "promotion facet 自排除当前 promotion 条件，并按账号去重",
            "list_metric": "list 是完整命中账号 ID 集合查询，独立于真实页面分页；EXPLAIN 同时输出 LIMIT 100 页计划",
            "dynamic_facet_metric": "new_dynamic_facets_cost 单独记录投影动态选项聚合，不伪报为旧 account_query_facets 等价路径",
        },
        "synthetic_data": {
            "accounts": args.accounts,
            "json_bytes_target": args.json_bytes,
            "offer_rows": list(synthetic_expected_offer_names(definitions)),
            "expected_projection_offer_keys": list(expected_keys),
            "scenarios": [
                {
                    "name": item.name,
                    "values": list(item.values),
                    "old_values": list(item.old_values if item.old_values is not None else item.values),
                    "compatibility_required": item.compatibility_required,
                }
                for item in scenarios
            ],
        },
        "schema_cleaned": False,
    }
    try:
        result["seed"] = _seed_accounts(args.accounts, args.json_bytes, definitions)
        from core.storage.benchmarks.promotion_reads import projection_summary, relation_targets
        actual_accounts, actual_offers = relation_targets(schema)
        if not actual_accounts or not actual_offers:
            raise RuntimeError(
                f"建表后实际 schema 不符: accounts={actual_accounts!r}, offers={actual_offers!r}"
            )
        result["sizes_after_seed"] = {
            "registered_accounts": _relation_sizes(postgres, "registered_accounts"),
            "account_promotion_offers": _relation_sizes(postgres, "account_promotion_offers"),
        }
        logical_total = int(result["seed"]["json_logical_bytes"]["total"])
        stored_total = int(result["sizes_after_seed"]["registered_accounts"]["total_bytes"])
        result["sizes_after_seed"]["registered_accounts"]["json_to_relation_ratio"] = (
            round(stored_total / logical_total, 4) if logical_total else None
        )
        projection_rows = projection_summary()
        actual_keys = {row["offer_key"] for row in projection_rows}
        expected_key_set = set(expected_keys)
        if actual_keys != expected_key_set:
            raise AssertionError(
                "投影优惠 key 集合不等于合成预期: "
                f"missing={sorted(expected_key_set - actual_keys)}, "
                f"extra={sorted(actual_keys - expected_key_set)}"
            )
        ordinal_ids = _account_ordinal_ids()
        id_to_ordinal = {
            account_id: ordinal for ordinal, account_id in ordinal_ids.items()
        }
        expected_truth = synthetic_offer_truth(args.accounts, definitions)
        actual_truth = _actual_offer_truth()
        for key in expected_keys:
            if actual_truth.get(key, set()) != expected_truth[key]:
                raise AssertionError(
                    f"投影账号集合不等于合成真值: {key}, "
                    f"missing={sorted(expected_truth[key] - actual_truth.get(key, set()))}, "
                    f"extra={sorted(actual_truth.get(key, set()) - expected_truth[key])}"
                )
            new_ids_for_key = _new_ids((key,))
            new_ordinals_for_key = map_account_ids_to_ordinals(
                new_ids_for_key,
                id_to_ordinal,
            )
            if new_ordinals_for_key != expected_truth[key] or _new_count((key,)) != len(expected_truth[key]):
                raise AssertionError(
                    f"新查询动态优惠真值不等价: {key}, "
                    f"expected={len(expected_truth[key])}, "
                    f"actual_ids={len(new_ordinals_for_key)}, "
                    f"actual_count={_new_count((key,))}"
                )
        result["projection"] = {
            "rows": projection_rows,
            "actual_offer_keys": sorted(actual_keys),
            "truth": {
                key: {
                    "expected_count": len(expected_truth[key]),
                    "actual_count": len(actual_truth.get(key, set())),
                    "ids_digest": _json_digest(sorted(expected_truth[key])),
                }
                for key in expected_keys
            },
        }
        no_filter_facets = _new_facets(())
        no_filter_promotion = no_filter_facets.get("promotion", {})
        validate_dynamic_facet_truth(
            {
                key: value
                for key, value in no_filter_promotion.items()
                if key.startswith("offer_v1_")
            },
            expected_truth,
        )
        result["projection"]["dynamic_facets_unfiltered"] = {
            key: int(value)
            for key, value in no_filter_promotion.items()
            if key.startswith("offer_v1_")
        }
        result["execution_plans"] = _explain_plans(scenarios)
        result["scenarios"] = [
            _compare_scenario(
                scenario,
                samples=args.samples,
                old_samples=args.old_samples if args.old_samples is not None else args.samples,
                expected_keys=expected_keys,
                expected_truth=expected_truth,
                facet_samples=args.facet_samples,
            )
            for scenario in scenarios
        ]
        return result
    finally:
        try:
            drop_schema(schema)
            result["schema_cleaned"] = True
        except Exception as exc:
            result["schema_cleanup_error"] = f"{type(exc).__name__}: {exc}"
            raise
