"""隔离性能检查编排。"""
from __future__ import annotations

import os
import uuid
from typing import Any


def run_benchmark(
    *,
    rows: int = 1000,
    samples: int = 20,
    workers: int = 3,
    queue_tasks: int = 32,
    history_rows: int = 2000,
) -> dict[str, Any]:
    """Seed and measure isolated list and durable dispatcher workloads."""
    from core.storage.benchmarks.performance_seed import _seed_accounts, _seed_terminal_operation_history
    from tools.benchmarks.performance_dispatch import _run_dispatch_benchmark
    from tools.benchmarks.performance_reads import _measure_account_list, _measure_operation_list
    from tools.benchmarks.performance_wait import _restore_environment_value
    if rows < 1000:
        raise ValueError("性能门槛要求至少 1000 条合成账号数据")
    if history_rows < 2000:
        raise ValueError("性能门槛要求至少 2000 条终态任务/运行历史")
    if samples < 5:
        raise ValueError("性能样本至少需要 5 次")
    if not 1 <= workers <= 16:
        raise ValueError("workers 必须在 1 到 16 之间")
    if queue_tasks < max(16, workers * 4):
        raise ValueError("queue_tasks 至少为 16 且需达到 workers 的 4 倍以形成拥堵")

    database_url = str(os.getenv("DATABASE_URL") or "").strip()
    if not database_url:
        raise RuntimeError("DATABASE_URL 未配置；性能验证不得回退到文件或生产库")
    from tools.test_isolated import TestEnvironmentError, validate_test_database_url

    try:
        validate_test_database_url(database_url)
    except TestEnvironmentError as exc:
        raise RuntimeError(f"性能验证拒绝不安全的测试数据库: {exc}") from exc

    previous_schema = os.environ.get("TURB_DB_SCHEMA")
    previous_workers = os.environ.get("ACCOUNT_BATCH_WORKERS")
    previous_operation_schema = os.environ.get("OPERATION_TASK_DB_SCHEMA")
    previous_account_task_schema = os.environ.get("ACCOUNT_TASK_DB_SCHEMA")
    schema = f"test_perf_{uuid.uuid4().hex[:12]}"
    os.environ["TURB_DB_SCHEMA"] = schema
    os.environ["ACCOUNT_BATCH_WORKERS"] = str(workers)
    # operation.py has a dedicated override; force it to the same generated
    # schema so both list and dispatcher rows are cleaned up together even if
    # the caller inherited a different operation schema.
    os.environ["OPERATION_TASK_DB_SCHEMA"] = schema
    # The compatibility task store reads this value at module import time;
    # keep its tables beside the operation tables rather than public or an
    # inherited caller schema.
    os.environ["ACCOUNT_TASK_DB_SCHEMA"] = schema

    postgres_store = None
    task_gateway = None
    executor = None
    try:
        # These imports intentionally happen after the generated schema and
        # worker setting are installed; config/database modules cache both.
        from core.operations import task_gateway as imported_task_gateway
        from core.operations.executor import executor as imported_executor
        from core.storage import postgres as imported_postgres_store
        from core.storage import records as record_store
        from core.storage.operations import store as operation

        postgres_store = imported_postgres_store
        task_gateway = imported_task_gateway
        executor = imported_executor
        account_ids = _seed_accounts(
            rows=rows,
            record_store=record_store,
            postgres_store=postgres_store,
        )
        operation.init()
        effective_workers = int(executor.status().get("budget") or workers)
        if effective_workers != workers:
            raise RuntimeError(
                f"shared executor worker 配置未生效: requested={workers} effective={effective_workers}"
            )
        history_report = _seed_terminal_operation_history(
            rows=history_rows,
            operation=operation,
            postgres_store=postgres_store,
            account_ids=account_ids,
        )
        account_list_report = _measure_account_list(rows=rows, samples=samples)
        operation_list_report = _measure_operation_list(rows=history_rows, samples=samples)
        dispatcher_report = _run_dispatch_benchmark(
            operation=operation,
            task_gateway=task_gateway,
            executor=executor,
            account_ids=account_ids,
            workers=effective_workers,
            queue_tasks=queue_tasks,
        )

        thresholds = {
            "account_list_max_query_count": 3,
            "account_list_latency_p95_ms": 250.0,
            "operation_list_max_query_count": 10,
            "operation_list_latency_p95_ms": 250.0,
            "dispatcher_concurrency_must_not_exceed_workers": True,
            "dispatcher_congestion_must_be_observed": True,
            "restart_recovery_must_complete": True,
        }
        passes_thresholds = bool(
            account_list_report["query_count"]["max"]
            <= thresholds["account_list_max_query_count"]
            and account_list_report["latency_ms"]["p95"]
            <= thresholds["account_list_latency_p95_ms"]
            and operation_list_report["query_count"]["max"]
            <= thresholds["operation_list_max_query_count"]
            and operation_list_report["latency_ms"]["p95"]
            <= thresholds["operation_list_latency_p95_ms"]
            and dispatcher_report["concurrency"]["within_limit"]
            and dispatcher_report["congestion"].get("observed") is True
            and dispatcher_report["restart_recovery"].get("all_completed") is True
            and not dispatcher_report["errors"]
        )
        return {
            "ok": True,
            "rows": rows,
            "samples": samples,
            "task_rows": queue_tasks,
            "history_rows": history_report,
            "database_scope": "generated test_ schema in explicit optimization database",
            "list_benchmark": {
                "history_seeded_before_measurement": True,
                "accounts": account_list_report,
                "operations": operation_list_report,
            },
            "dispatcher_benchmark": dispatcher_report,
            "thresholds": thresholds,
            "passes_thresholds": passes_thresholds,
            "comparison_note": (
                "queue wait and throughput are measured observations from this synthetic "
                "no-network load; no generated baseline is used"
            ),
        }
    finally:
        # Cleanup can fail independently (for example a worker shutdown or a
        # lost DB connection). Environment restoration must still happen on
        # every path, including those cleanup failures.
        try:
            try:
                if executor is not None:
                    executor.shutdown(wait=True)
            finally:
                if postgres_store is not None:
                    try:
                        from core.storage.benchmarks.isolation import cleanup_schema
                        cleanup_schema(schema)
                    finally:
                        postgres_store.close_pools()
        finally:
            try:
                _restore_environment_value("TURB_DB_SCHEMA", previous_schema)
            finally:
                try:
                    _restore_environment_value("ACCOUNT_BATCH_WORKERS", previous_workers)
                finally:
                    try:
                        _restore_environment_value(
                            "OPERATION_TASK_DB_SCHEMA", previous_operation_schema
                        )
                    finally:
                        _restore_environment_value(
                            "ACCOUNT_TASK_DB_SCHEMA", previous_account_task_schema
                        )
