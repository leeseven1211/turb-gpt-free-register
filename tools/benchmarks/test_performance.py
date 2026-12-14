#!/usr/bin/env python3
"""Measure the real isolated account-list and durable-dispatch paths.

This is an opt-in check, never a deployment action.  It creates one generated
``test_`` schema in the explicitly supplied optimization database, seeds at
least one thousand synthetic accounts and two thousand terminal operation
task/run history rows, then measures the real Flask HTTP routes, repository
SQL, shared account executor, and durable task dispatcher. The dispatcher
handler performs no network I/O; its queue
wait, throughput, and concurrency values are measured from monotonic clocks at
actual enqueue, helper-dispatched handler entry (after the durable claim), and
terminal completion points.
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import time
import uuid
from math import ceil
from typing import Any, Callable

from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core.storage.benchmarks.performance_seed import _seed_accounts, _seed_terminal_operation_history
from core.storage.benchmarks.instrumentation import _query_counter, _restore_query_counter
from tools.benchmarks.performance_reads import percentile, _measure_account_list, _measure_operation_list
from tools.benchmarks.performance_wait import _wait_until, _restore_environment_value, _create_native_runs, _durable_statuses, _wait_for_success
from tools.benchmarks.performance_dispatch import _run_dispatch_benchmark
from tools.benchmarks.performance_runner import run_benchmark


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="千级合成账号、真实 HTTP 列表与 durable dispatcher 性能检查"
    )
    parser.add_argument("--rows", type=int, default=1000)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--queue-tasks", type=int, default=32)
    parser.add_argument("--history-rows", type=int, default=2000)
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        report = run_benchmark(
            rows=args.rows,
            samples=args.samples,
            workers=args.workers,
            queue_tasks=args.queue_tasks,
            history_rows=args.history_rows,
        )
    except Exception as exc:
        print(f"performance check failed: {type(exc).__name__}: {exc}")
        return 1
    if args.json:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["passes_thresholds"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
