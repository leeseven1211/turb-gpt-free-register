#!/usr/bin/env python3
"""在 turb_test 的隔离 schema 内交替测量统一任务中心列表和详情 GET。

先设置本机 turb_test 的 DATABASE_URL。脚本不读取 .env 或输出连接参数。
在仓库根目录执行以下命令，默认对比 HEAD 和工作区的路由代码。
    python tools/benchmarks/benchmark_task_center_api.py --samples 30 --output /绝对路径/task-center-api-benchmark.json

可用 --compare-ref 指定同仓储版本的 Git 提交。基线路由由 git show 加载，
两版共用当前查询服务及其他依赖。该测量仅反映路由差异，无法还原完整历史进程。
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import logging
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time
import types
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def _source_hashes() -> dict[str, str]:
    paths = ("webui/routes/operations.py", "webui/runtime.py", "core/operations/query_service.py",
             "core/operations/contracts.py", "core/storage/operations/store.py",
             "core/account_task_store.py", "core/storage/operations/legacy_task_store.py",
             "core/operations/presentation.py", "core/operations/errors.py",
             "core/accounts/operation_settings.py", "core/accounts/operation_coordinator.py",
             "tools/benchmarks/benchmark_task_center_api.py")
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}


def _client(module, name: str):
    from flask import Flask
    from webui.runtime import WebUIContext

    app = Flask(name)
    app.config.update(TESTING=True)
    context = WebUIContext(app, logging.getLogger(name))
    app.register_blueprint(module.create_operations_blueprint(context))
    return app.test_client()


def _summary(samples: list[dict]) -> dict:
    from tools.benchmarks.test_performance import percentile

    milliseconds = [row["milliseconds"] for row in samples]
    return {
        "samples": len(samples),
        "p50_ms": round(percentile(milliseconds, 50), 3),
        "p95_ms": round(percentile(milliseconds, 95), 3),
        "max_ms": round(max(milliseconds), 3),
        "sql_min": min(row["sql"] for row in samples),
        "sql_max": max(row["sql"] for row in samples),
        "response_bytes_min": min(row["response_bytes"] for row in samples),
        "response_bytes_max": max(row["response_bytes"] for row in samples),
    }


def _measure(client, path: str, query: dict) -> tuple[dict, dict]:
    from core.storage.benchmarks.instrumentation import query_counter

    with query_counter() as counter:
        started = time.perf_counter_ns()
        response = client.get(path, query_string=query)
        content = response.get_data()
        elapsed = (time.perf_counter_ns() - started) / 1_000_000
    if response.status_code != 200:
        raise RuntimeError(f"基准 GET 返回 HTTP {response.status_code}")
    payload = response.get_json()
    return {"milliseconds": round(elapsed, 6), "sql": counter["count"],
            "response_bytes": len(content), "http_status": response.status_code,
            "response_sha256": hashlib.sha256(content).hexdigest()}, payload


def _run(args) -> dict:
    from tools.test_isolated import parse_conninfo, validate_test_database_url

    database_url = str(os.environ.get("DATABASE_URL") or "")
    validate_test_database_url(database_url)
    if parse_conninfo(database_url).get("dbname") != "turb_test":
        raise RuntimeError("本基准仅允许 turb_test 数据库")
    schema = str(os.environ.get("TURB_DB_SCHEMA") or "")
    if not schema.startswith("test_task_api_"):
        raise RuntimeError("基准必须使用自行生成的 test_task_api_ schema")
    if os.environ.get("TURB_ALLOW_PRODUCTION_DB") != "0" or os.environ.get("PYTHON_DOTENV_DISABLED") != "1":
        raise RuntimeError("基准必须使用隔离环境")

    from core.storage.lifecycle import close
    from tests.support_pg import drop_schema
    from core.storage.benchmarks.performance import seed_accounts, seed_history, initialize_legacy, initialize_operations
    from core.storage.benchmarks.task_center_api import seed_events
    from webui.routes import operations

    baseline_sha = _git("rev-parse", args.compare_ref)
    baseline_source = _git("show", f"{baseline_sha}:webui/routes/operations.py")
    store_path = "core/storage/operations/store.py"
    if _git("show", f"{baseline_sha}:{store_path}") != (ROOT / store_path).read_text().strip():
        raise RuntimeError("任务仓储与指定基线不同，无法单独比较路由")
    source_hashes = _source_hashes()
    baseline = types.ModuleType("benchmark_baseline_operations")
    baseline.__file__ = str(ROOT / "webui/routes/operations.py")
    sys.modules[baseline.__name__] = baseline
    exec(compile(baseline_source, baseline.__file__, "exec"), baseline.__dict__)
    clients = {"before": _client(baseline, "task_api_before"),
               "after": _client(operations, "task_api_after")}
    from core.storage.benchmarks.isolation import metadata, schema_exists
    database, server_version = metadata()
    if database != "turb_test":
        raise RuntimeError("实际连接数据库不是 turb_test")
    if schema_exists(schema):
        raise RuntimeError("随机 schema 已存在，拒绝复用或删除")
    result = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_sha": baseline_sha,
        "current_head": _git("rev-parse", "HEAD"),
        "current_worktree_dirty": bool(_git("status", "--porcelain")),
        "source_sha256": source_hashes,
        "baseline_route_sha256": hashlib.sha256(baseline_source.encode()).hexdigest(),
        "scope": "基线路由与工作区路由共用当前查询服务、仓储和隔离数据库，结果仅用于对比路由差异",
        "transport": "Flask test_client GET，包含路由、真实 SQL、JSON 序列化；不含鉴权、TCP、TLS、浏览器或外部请求",
        "host": {"system": platform.system(), "release": platform.release(), "machine": platform.machine(),
                 "cpu_count": os.cpu_count(), "python": platform.python_version(), "postgres": server_version,
                 "flask": importlib.metadata.version("flask"), "psycopg": importlib.metadata.version("psycopg")},
        "database": "turb_test", "schema": schema, "schema_cleaned": False,
        "suite": args.suite, "unchanged_store_paths": [store_path],
        "accounts": args.accounts, "history_tasks": args.rows,
        "history_runs": args.rows,
        "detail_events": args.events, "samples_per_variant": args.samples,
        "warmups_per_variant": args.warmups, "external_requests": 0, "dispatcher_started": False,
        "order": "每个场景逐样本交替 before/after；奇数样本反转顺序",
        "measurements": {}, "raw_samples": {},
    }
    try:
        initialize_legacy()
        account_ids = seed_accounts(args.accounts)
        initialize_operations()
        result["seeded_counts"] = seed_history(rows=args.rows, account_ids=account_ids)
        task_id = seed_events(args.events)
        cases = {
            "list_compact": ("/api/operations", {"page": 1, "page_size": 50, "include_facets": 0, "include_batches": 0}),
            "list_with_metadata": ("/api/operations", {"page": 1, "page_size": 50, "include_facets": 1, "include_batches": 1}),
            "list_combined_filter": ("/api/operations", {"page": 1, "page_size": 50, "include_facets": 1,
                "include_batches": 0, "type": "performance.history", "status": "success",
                "target": "performance-history-1", "stage": "complete", "run_count": "1"}),
            "detail_without_events": (f"/api/operations/{task_id}", {"include_events": 0}),
            "detail_with_events": (f"/api/operations/{task_id}", {"include_events": 1}),
        }
        result["detail_task_id"] = task_id
        for mode, (path, query) in cases.items():
            expected = None
            for _ in range(args.warmups):
                for variant in ("before", "after"):
                    _, payload = _measure(clients[variant], path, query)
                    if expected is None:
                        expected = payload
                    elif payload != expected:
                        raise RuntimeError(f"{mode} 两版完整 JSON 响应不等价")
            samples = {"before": [], "after": []}
            for sample in range(args.samples):
                order = ("before", "after") if sample % 2 == 0 else ("after", "before")
                for variant in order:
                    measured, payload = _measure(clients[variant], path, query)
                    if payload != expected:
                        raise RuntimeError(f"{mode} 第 {sample + 1} 个样本响应发生变化")
                    samples[variant].append({"sample": sample + 1, **measured})
            summary = {variant: _summary(values) for variant, values in samples.items()}
            summary.update(path=path, query=query, complete_json_equal=True,
                           matched_total=expected.get("total"),
                           returned_items=len(expected.get("items", [])),
                           p50_change_percent=round((summary["after"]["p50_ms"] / summary["before"]["p50_ms"] - 1) * 100, 2),
                           p95_change_percent=round((summary["after"]["p95_ms"] / summary["before"]["p95_ms"] - 1) * 100, 2))
            result["measurements"][mode] = summary
            result["raw_samples"][mode] = samples
            print(json.dumps({"mode": mode, **summary}, ensure_ascii=False), flush=True)
        if _source_hashes() != source_hashes:
            raise RuntimeError("测量期间相关源码发生变化，结果不可验收")
        result["source_unchanged_during_measurement"] = True
    finally:
        drop_schema(schema)
        result["schema_cleaned"] = not schema_exists(schema)
        close()
        print(json.dumps({"schema_cleaned": result["schema_cleaned"]}), flush=True)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rows", type=int, default=2000)
    parser.add_argument("--accounts", type=int, default=1000)
    parser.add_argument("--events", type=int, default=200)
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--warmups", type=int, default=3)
    parser.add_argument("--compare-ref", default="HEAD", help="比较基线，默认用 HEAD 的路由与工作区路由对比")
    parser.add_argument("--suite", choices=("operations",), default="operations")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--isolated", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.rows < 2000 or args.accounts < 1000 or args.samples < 20 or args.warmups < 1 or args.events < 0:
        parser.error("至少 2000 条任务、1000 个账号、20 个样本、1 次预热，事件数不得为负")
    if not args.isolated:
        from tools.test_isolated import build_isolated_environment
        env = build_isolated_environment(project_root=ROOT, schema="test_task_api_" + uuid.uuid4().hex[:12])
        return subprocess.call([sys.executable, __file__, *sys.argv[1:], "--isolated"], cwd=ROOT, env=env)

    def stop(_signum, _frame):
        raise KeyboardInterrupt("停止测量并清理隔离 schema")
    signal.signal(signal.SIGTERM, stop)
    result = _run(args)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"任务中心 API 基准失败：{type(exc).__name__}；未输出连接参数。", file=sys.stderr)
        raise SystemExit(1) from None
