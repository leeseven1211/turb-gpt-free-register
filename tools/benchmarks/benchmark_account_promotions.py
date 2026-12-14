#!/usr/bin/env python3
"""在隔离 PostgreSQL 中比较优惠 JSON 谓词与独立投影查询。

脚本默认启动一个经过 ``build_isolated_environment`` 清洗的子进程。正式采样
只应在没有其他测试或构建运行时执行；脚本本身不访问远端服务，也不会读取
项目 ``.env``。
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import uuid
from typing import Any, Iterable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.storage.benchmarks.promotion_payload import OfferDefinition, synthetic_offer_definitions, synthetic_expected_offer_names, _numeric, _percentage_code, _periods_int, legacy_offer_codes, _random_payload, _offer_records, _legacy_columns
from core.storage.benchmarks.promotion_predicates import _qualified, _old_offer_sql, _expanded_promotion_values, _old_offer_filter_values, _promotion_filter_sql, _spec, _new_query_sql, _old_facets_query
from core.storage.benchmarks.promotion_seed import _assert_fresh_schema, _seed_accounts, _relation_sizes
from core.storage.benchmarks.promotion_reads import _old_ids, _new_ids, _old_count, _new_count, _old_facets, _new_facets, _actual_offer_truth, _account_ordinal_ids, _explain
from core.storage.benchmarks.promotion_values import _normalize_facets, _normalize_all_facets
from tools.benchmarks.promotion_truth import _offer_key, synthetic_offer_truth, map_account_ids_to_ordinals, validate_dynamic_facet_truth, _expected_codes
from tools.benchmarks.promotion_scenarios import Scenario, _make_scenarios
from tools.benchmarks.promotion_measure import percentile, summarize_samples, _json_digest, _measure, _compare_scenario
from core.storage.benchmarks.promotion_explain import _explain_plans
from tools.benchmarks.promotion_run import _git, _host_metadata, _run_isolated

_BENCHMARK_SCHEMA_PREFIX = "test_promotion_bench_"
_DEFAULT_DATABASE = "turb_test"
_DEFAULT_JSON_BYTES = 8192
_MIN_JSON_BYTES = 1024






def _require_isolated_environment() -> tuple[str, str]:
    from tools.test_isolated import parse_conninfo, validate_test_database_url

    database_url = str(os.environ.get("DATABASE_URL") or "")
    label = validate_test_database_url(database_url)
    conninfo = parse_conninfo(database_url)
    if os.environ.get("PGSERVICE") or os.environ.get("PGSERVICEFILE"):
        raise RuntimeError("基准拒绝通过 PGSERVICE/PGSERVICEFILE 选择连接")
    if conninfo.get("service") or conninfo.get("servicefile"):
        raise RuntimeError("基准拒绝通过 DSN service/servicefile 选择连接")
    database = str(conninfo.get("dbname") or "")
    if database != _DEFAULT_DATABASE:
        raise RuntimeError("本基准仅允许 turb_test 数据库")
    for hostaddr in (
        str(conninfo.get("hostaddr") or "").strip(),
        str(os.environ.get("PGHOSTADDR") or "").strip(),
    ):
        if hostaddr and hostaddr not in {"127.0.0.1", "::1", "localhost"}:
            raise RuntimeError("本基准拒绝非 loopback hostaddr")
    schema = str(os.environ.get("TURB_DB_SCHEMA") or "")
    if not schema.startswith(_BENCHMARK_SCHEMA_PREFIX):
        raise RuntimeError("基准必须使用自行生成的 test_promotion_bench_ schema")
    if os.environ.get("TURB_ALLOW_PRODUCTION_DB") != "0":
        raise RuntimeError("基准禁止生产库放行")
    if os.environ.get("PYTHON_DOTENV_DISABLED") != "1":
        raise RuntimeError("基准必须禁用 dotenv")
    return label, schema


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accounts", type=int, default=8000)
    parser.add_argument("--json-bytes", type=int, default=_DEFAULT_JSON_BYTES)
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument(
        "--old-samples",
        type=int,
        default=None,
        help="旧 JSON 路径样本数；300000 账号建议 1-3，少于 30 不输出旧 P95",
    )
    parser.add_argument(
        "--scenario",
        action="append",
        metavar="名称",
        help="只采样指定场景，可多次传入，例如 --scenario 无筛选 --scenario Team。默认采样全部场景",
    )
    parser.add_argument(
        "--facet-samples",
        type=int,
        default=None,
        help="单独指定每个场景的新 facets 样本数，旧 facets 样本数也不超过此值。默认沿用 --samples",
    )
    parser.add_argument("--output", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.accounts < 1:
        parser.error("--accounts 必须为正整数")
    if args.json_bytes < _MIN_JSON_BYTES:
        parser.error(f"--json-bytes 至少为 {_MIN_JSON_BYTES}")
    if args.samples < 1:
        parser.error("--samples 必须为正整数")
    if args.old_samples is not None and args.old_samples < 1:
        parser.error("--old-samples 必须为正整数")
    if args.facet_samples is not None and args.facet_samples < 1:
        parser.error("--facet-samples 必须为正整数")
    try:
        from tools.test_isolated import build_isolated_environment

        schema = _BENCHMARK_SCHEMA_PREFIX + uuid.uuid4().hex[:12]
        environment = build_isolated_environment(project_root=ROOT, schema=schema)
        worker_code = (
            "import sys; "
            f"sys.path.insert(0, {str(ROOT)!r}); "
            "from tools.benchmarks.benchmark_account_promotions import _parser, _worker_main; "
            "raise SystemExit(_worker_main(_parser().parse_args()))"
        )
        command = [sys.executable, "-c", worker_code, *sys.argv[1:]]
        return subprocess.call(command, cwd=ROOT, env=environment)
    except RuntimeError:
        raise
    except Exception as exc:
        print(f"优惠性能基准隔离环境失败：{type(exc).__name__}。", file=sys.stderr)
        return 1


def _worker_main(args: argparse.Namespace) -> int:
    try:
        result = _run_isolated(args)
        output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
        print(output)
        return 0
    except Exception as exc:
        print(f"优惠性能基准失败：{type(exc).__name__}；隔离 schema 已尝试清理。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
