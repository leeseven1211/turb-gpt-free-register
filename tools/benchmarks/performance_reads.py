"""账号与任务列表采样。"""
from __future__ import annotations

import time
from math import ceil
from typing import Any


def percentile(values: list[float], percentage: float) -> float:
    """Return a nearest-rank percentile without requiring numpy."""
    if not values:
        raise ValueError("percentile 需要至少一个样本")
    if not 0 < percentage <= 100:
        raise ValueError("percentage 必须在 (0, 100] 范围")
    ordered = sorted(float(value) for value in values)
    rank = max(1, ceil((percentage / 100.0) * len(ordered)))
    return ordered[rank - 1]


def _measure_account_list(*, rows: int, samples: int) -> dict[str, Any]:
    """Measure the actual authenticated HTTP route backed by admin_repository."""
    from core.storage.benchmarks.instrumentation import _query_counter, _restore_query_counter
    from webui.app import create_app

    path = "/api/accounts?paged=1&page_size=50"
    headers = {"X-Auth-Code": "performance-check"}
    app = create_app(auth_code="performance-check")
    client = app.test_client()

    # Warm schema/pool/configuration work is deliberately outside the measured
    # window. Every measured sample still traverses the same HTTP route.
    warmup = client.get(path, headers=headers)
    if warmup.status_code != 200:
        raise RuntimeError(f"账号列表 HTTP warmup 失败: status={warmup.status_code}")
    warmup_payload = warmup.get_json()
    if not isinstance(warmup_payload, dict) or int(warmup_payload.get("total") or 0) != rows:
        raise RuntimeError("账号列表 HTTP warmup 未返回完整合成账号总数")

    latencies: list[float] = []
    query_counts: list[int] = []
    original_execute, counter = _query_counter()
    try:
        for _ in range(samples):
            counter["count"] = 0
            started = time.perf_counter()
            response = client.get(path, headers=headers)
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            if response.status_code != 200:
                raise RuntimeError(f"账号列表 HTTP 请求失败: status={response.status_code}")
            payload = response.get_json()
            if not isinstance(payload, dict):
                raise RuntimeError("账号列表 HTTP 响应不是分页 object")
            if payload.get("ok") is not True or int(payload.get("total") or 0) != rows:
                raise RuntimeError("账号列表 HTTP 响应总数异常")
            items = payload.get("items")
            if not isinstance(items, list) or len(items) != 50:
                raise RuntimeError("账号列表 HTTP 分页大小异常")
            latencies.append(elapsed_ms)
            query_counts.append(int(counter["count"]))
    finally:
        _restore_query_counter(original_execute)

    return {
        "path": path,
        "transport": "Flask test_client HTTP route",
        "repository": "core.storage.admin_repository.list_accounts",
        "rows": rows,
        "samples": samples,
        "query_count": {
            "per_request": query_counts,
            "p95": percentile([float(value) for value in query_counts], 95),
            "max": max(query_counts),
        },
        "latency_ms": {
            "p95": round(percentile(latencies, 95), 3),
            "max": round(max(latencies), 3),
        },
    }


def _measure_operation_list(*, rows: int, samples: int) -> dict[str, Any]:
    """Measure the real task-center route over terminal task/run history."""
    from core.storage.benchmarks.instrumentation import _query_counter, _restore_query_counter
    from webui.app import create_app

    path = "/api/operations?page=1&page_size=50"
    headers = {"X-Auth-Code": "performance-check"}
    app = create_app(auth_code="performance-check")
    client = app.test_client()

    warmup = client.get(path, headers=headers)
    if warmup.status_code != 200:
        raise RuntimeError(f"任务中心 HTTP warmup 失败: status={warmup.status_code}")
    warmup_payload = warmup.get_json()
    if not isinstance(warmup_payload, dict) or int(warmup_payload.get("total") or 0) != rows:
        raise RuntimeError("任务中心 HTTP warmup 未返回完整终态历史总数")

    latencies: list[float] = []
    query_counts: list[int] = []
    original_execute, counter = _query_counter()
    try:
        for _ in range(samples):
            counter["count"] = 0
            started = time.perf_counter()
            response = client.get(path, headers=headers)
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            if response.status_code != 200:
                raise RuntimeError(f"任务中心 HTTP 请求失败: status={response.status_code}")
            payload = response.get_json()
            if not isinstance(payload, dict):
                raise RuntimeError("任务中心 HTTP 响应不是分页 object")
            if payload.get("ok") is not True or int(payload.get("total") or 0) != rows:
                raise RuntimeError("任务中心 HTTP 响应总数异常")
            items = payload.get("items")
            batches = payload.get("batches")
            if not isinstance(items, list) or len(items) != 50:
                raise RuntimeError("任务中心 HTTP 分页大小异常")
            if not isinstance(batches, list) or not batches:
                raise RuntimeError("任务中心 HTTP 未返回合成历史批次")
            latencies.append(elapsed_ms)
            query_counts.append(int(counter["count"]))
    finally:
        _restore_query_counter(original_execute)

    return {
        "path": path,
        "transport": "Flask test_client HTTP route",
        "repository": "core.storage.operations.store.list_tasks + list_batches",
        "rows": rows,
        "samples": samples,
        "query_count": {
            "per_request": query_counts,
            "p95": percentile([float(value) for value in query_counts], 95),
            "max": max(query_counts),
        },
        "latency_ms": {
            "p95": round(percentile(latencies, 95), 3),
            "max": round(max(latencies), 3),
        },
    }
