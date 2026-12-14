# -*- coding: utf-8 -*-
"""批量仓储共用契约、计数和事务工具。"""

from __future__ import annotations

from core.storage.operations.result_projection import public_result_status_sql as public_result_status_sql

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from core.operations.presentation import (
    public_result_status,
)
from core.storage.operations.bulk_result_projection import (
    _apply_partial_counts as _apply_partial_counts,
    partial_counts_sql as partial_counts_sql,
    plan_query_outcome_sql as plan_query_outcome_sql,
    preserve_partial_counts as preserve_partial_counts,
    preserve_partial_counts_many as preserve_partial_counts_many,
    public_reason_target_ids as public_reason_target_ids,
    public_target_result as public_target_result,
    source_summary_sql as source_summary_sql,
    target_status_sql as target_status_sql,
)
from core.storage.operations import store

BUCKETS = (
    "pending_submit",
    "waiting_account",
    "queued",
    "running",
    "waiting",
    "success",
    "partial_success",
    "failed",
    "not_executed",
    "cancelled",
    "attention_required",
)
TERMINAL = frozenset(BUCKETS[5:])
ACTIVE_RUNS = ("queued", "running", "waiting", "cancelling", "settling", "stopping")
OWNED = ("owned_root", "owned_child", "owned_continuation")
table = store._table
connect = store._connect


class BulkError(ValueError):
    def __init__(self, code: str, message: str, status: int = 409, detail: dict | None = None):
        super().__init__(message)
        self.code, self.message, self.status, self.detail = code, message, status, detail or {}


def batch_created_bounds(filters: dict) -> list[tuple[str, datetime]]:
    """Validate calendar values before SQL; date-only upper bounds include the whole day."""
    bounds = []
    start = None
    upper = []
    for field, operation in (("created_from", ">="), ("created_to", "<="), ("created_before", "<")):
        raw = filters.get(field)
        if raw in (None, ""):
            continue
        try:
            if not isinstance(raw, str):
                raise ValueError
            value = raw.strip()
            date_only = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value))
            if not date_only and not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2})?",
                value,
            ):
                raise ValueError
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            if field == "created_to" and date_only:
                parsed += timedelta(days=1)
                operation = "<"
            parsed = parsed.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            error = BulkError("parameter_invalid", "创建日期无效，请使用真实日期或 ISO 时间。", 400, {"field": field})
            error.field = field
            raise error from None
        bounds.append((operation, parsed))
        if field == "created_from":
            start = parsed
        else:
            upper.append((operation, parsed))
    if start is not None and any(start > end or (start == end and op == "<") for op, end in upper):
        error = BulkError("parameter_invalid", "创建日期的开始时间必须早于结束时间。", 400,
                          {"field": "created_from"})
        error.field = "created_from"
        raise error
    return bounds


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def digest(value: Any) -> str:
    return hashlib.sha256(dumps(value).encode()).hexdigest()


def counts(bucket: str = "pending_submit", total: int = 0) -> dict:
    result = dict.fromkeys(BUCKETS, 0)
    result[bucket] = total
    return result


def add_counts(original: dict, deltas: dict) -> dict:
    result = {key: int(original.get(key, 0)) + int(deltas.get(key, 0)) for key in BUCKETS}
    if any(value < 0 for value in result.values()):
        raise BulkError("projection_invariant_failed", "批次计数出现负数，事务已回滚", 500)
    return result


def receipt(row: dict | None, request_hash: str) -> dict | None:
    if row is None:
        return None
    if row["request_hash"] != request_hash:
        raise BulkError("idempotency_key_conflict", "该幂等键已经用于不同请求")
    return dict(row, reused=True)


def validate_key(key: str) -> str:
    if not isinstance(key, str) or not key.strip() or len(key) > 200:
        raise BulkError("invalid_idempotency_key", "必须提供不超过200字符的幂等键", 422)
    return key


def positive_ids(values) -> list[int]:
    result = []
    seen = set()
    for raw in values:
        if isinstance(raw, bool) or not str(raw).isdigit() or int(raw) <= 0 or int(raw) > 9223372036854775807:
            raise BulkError("invalid_target_id", "账号ID必须为正整数", 422)
        value = int(raw)
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def guard(cur, batch_id: int) -> None:
    cur.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"bulk_projection:{store._schema_name()}:{batch_id}",)
    )


def request_guard(cur, kind: str, key: str) -> None:
    # 仅序列化同一逻辑请求，避免唯一约束错误后事务已失效。
    cur.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"bulk_request:{store._schema_name()}:{kind}:{key}",)
    )


def require_row(cur, sql: str, params=(), *, code="not_found") -> dict:
    cur.execute(sql, params)
    row = cur.fetchone()
    if not row:
        raise BulkError(code, "请求的批量资源不存在", 404)
    return dict(row)


def public_selection(row: dict) -> dict:
    return dict(
        row,
        state=row["status"],
        target_count=row.get("total_count"),
        matched_count=None,
        basis_revision=row.get("basis_summary_revision"),
        preflight={"counts": row.get("preflight_summary", {}), "checked_at": row.get("preflight_at")},
    )


def public_batch(row: dict) -> dict:
    result = dict(row)
    result["id"] = row["batch_id"]
    result["control_state"] = row["state"]
    result["round_id"] = row.get("initial_round_id")
    result["target_count"] = sum(int(row.get("counts", {}).get(key, 0)) for key in BUCKETS)
    result["operation"] = {"key": row["action_key"], "version": row["action_version"]}
    result["execution_state"] = "completed" if row["state"] == "ended" else "running"
    result.update(counts=public_counts(row.get("counts", {})), metrics=public_metrics(row.get("metrics", {})))
    result["summary"] = {"counts": result["counts"], "metrics": result["metrics"]}
    return result


def public_counts(values: dict) -> dict:
    """历史结果归入对应失败统计，不改变持久化增量计数。"""
    result: dict = {}
    for key, value in values.items():
        state = public_result_status(key)
        result[state] = result.get(state, 0) + int(value or 0)
    return result


def public_metrics(values: dict) -> dict:
    result: dict = {}
    for key, value in values.items():
        metric = "account.token_refresh.failed" if key == "account.token_refresh.unconfirmed" else key
        result[metric] = result.get(metric, 0) + int(value or 0)
    return result


def public_round(row: dict) -> dict:
    return dict(row, counts=public_counts(row.get("counts") or {}), metrics=public_metrics(row.get("metrics") or {}))
