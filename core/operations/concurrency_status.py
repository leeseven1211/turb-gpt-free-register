"""并发容量、事实队列和业务范围的状态展示。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from core.storage import postgres
from core.storage.operations import permits
from core.operations import concurrency


POLICIES = concurrency.POLICIES
_ALIASES = concurrency._ALIASES
ConcurrencyPolicyError = concurrency.ConcurrencyPolicyError
ConcurrencyStoreUnavailable = concurrency.ConcurrencyStoreUnavailable


def get_concurrency_status(*, include_details: bool = False) -> dict[str, Any]:
    from core.storage import postgres

    try:
        permits.ensure_tables()
        with postgres.connect() as conn:
            values, revision, migration_required = concurrency._policy(conn)
        active, scopes, requests = permits.status_rows()
        queued_by_type, unknown_types, scheduled = _queued_counts()
        counts = {}
        for scope in scopes:
            key = (scope["scope_kind"], scope["scope_key"])
            counts[key] = counts.get(key, 0) + int(scope["units"])
        capacity_codes = {"global_capacity", "type_capacity", "batch_capacity", "account_busy", "resource_capacity"}
        for request in requests:
            # 释放或策略上调后，展示不得继续沿用已消退的容量标签。
            current_scopes = [dict(scope) for scope in request["scopes"]]
            for scope in current_scopes:
                if scope["kind"] == "global":
                    scope["limit"] = values["GLOBAL_TASK_WORKERS"]
                elif scope["kind"] == "type" and scope["key"] in POLICIES:
                    scope["limit"] = values[POLICIES[scope["key"]].config_key]
            actual = set(permits._capacity_reasons(current_scopes, counts))
            request["blocked_by"] = [code for code in request["blocked_by"] if code not in capacity_codes or code in actual
                                     or (code == "account_busy" and not request["observed_only"])]
    except ConcurrencyPolicyError:
        raise
    except Exception as exc:
        raise ConcurrencyStoreUnavailable("并发状态存储不可用") from exc
    states = {name: sum(row["state"] == name for row in active) for name in ("reserved", "executing", "cleaning", "debug_hold")}
    global_status = {"limit": values["GLOBAL_TASK_WORKERS"], "occupied": len(active), **states,
                     "draining": len(active) > values["GLOBAL_TASK_WORKERS"]}
    types = []
    for spec in POLICIES.values():
        queued = [row for row in requests if row["task_type"] == spec.key]
        facts = queued_by_type.get(spec.key, {})
        inferred = []
        if facts.get("queued", 0):
            # 满额候选不再逐个申请许可；等待提示从事实队列和当前占用只读推导。
            if counts.get(("global", "deployment"), 0) >= values["GLOBAL_TASK_WORKERS"]:
                inferred.append("global_capacity")
            if counts.get(("type", spec.key), 0) >= values[spec.config_key]:
                inferred.append("type_capacity")
            if any(counts.get(("batch", key), 0) >= limit
                   for key, limit in facts.get("batch_limits", {}).items()):
                inferred.append("batch_capacity")
        observed = [code for row in queued for code in row["blocked_by"]]
        types.append({"key": spec.key, "label": spec.label, "config_key": spec.config_key,
                      "limit": values[spec.config_key], "occupied": sum(row["task_type"] == spec.key for row in active),
                      "draining": sum(row["task_type"] == spec.key for row in active) > values[spec.config_key],
                      "queued": facts.get("queued", 0),
                      "oldest_ready_at": facts.get("oldest_ready_at"),
                      "task_types": [spec.key, *[alias for alias, canonical in _ALIASES.items() if canonical == spec.key]],
                      "blocked_by": list(dict.fromkeys([*observed, *inferred]))})
    result = {"scope": postgres.schema_name(), "policy_revision": revision,
              "observed_at": datetime.now(timezone.utc).isoformat(), "global": global_status,
              "types": types, "migration_required": migration_required,
              "unknown_types": unknown_types, "scheduled": scheduled,
              "batches": []}
    try:
        for kind, target in (("batch", "batches"),):
            keys = sorted({row["scope_key"] for row in scopes if row["scope_kind"] == kind})
            result[target] = [{"key": key, "occupied": sum(row["units"] for row in scopes if row["scope_kind"] == kind and row["scope_key"] == key),
                               "limit": _additional_scope_limit(kind, key, requests, scopes)} for key in keys[:100]]
    except Exception as exc:
        raise ConcurrencyStoreUnavailable("业务附加容量状态暂不可用") from exc
    result["queued"] = sum(row["queued"] for row in types)
    if include_details:
        result["executions"] = [{key: row.get(key) for key in ("permit_id", "execution_key", "run_id", "task_type", "state", "verification_state", "acquired_at")} for row in active]
    return result


status_snapshot = get_concurrency_status


def _additional_scope_limit(kind, key, requests, scopes):
    from core.storage import postgres
    from core.storage.operations.admission_reads import operation_batch_worker_limit

    with postgres.connect() as conn:
        if kind == "batch" and key.startswith("operation:"):
            return operation_batch_worker_limit(conn, int(key.split(":", 1)[1]))
    for request in requests:
        for scope in request["scopes"]:
            if scope["kind"] == kind and scope["key"] == key:
                return int(scope["limit"])
    for scope in scopes:
        if scope["scope_kind"] == kind and scope["scope_key"] == key and scope.get("limit_snapshot"):
            return int(scope["limit_snapshot"])
    return None


def _queued_counts() -> tuple[dict[str, dict], list[dict], int]:
    """统计事实队列，兼容注册投影按 source 排除，不能拿扫描候选冒充总数。"""
    from core.storage.operations.admission_reads import read_queued_counts

    rows, scheduled = read_queued_counts()
    result: dict[str, dict] = {}
    unknown_types: dict[str, int] = {}
    for row in rows:
        try:
            spec = concurrency.resolve_admission_class(row)
        except ConcurrencyPolicyError:
            name = str(row.get("task_type") or "")
            unknown_types[name] = unknown_types.get(name, 0) + int(row["queued"])
            continue
        entry = result.setdefault(spec.key, {"queued": 0, "oldest_ready_at": None, "batch_limits": {}})
        entry["queued"] += int(row["queued"])
        if row.get("batch_key"):
            key = str(row["batch_key"])
            limit = max(1, int(row.get("batch_limit") or 1))
            entry["batch_limits"][key] = min(entry["batch_limits"].get(key, limit), limit)
        value = row.get("oldest")
        value = value.isoformat() if hasattr(value, "isoformat") else str(value or "") or None
        if value and (entry["oldest_ready_at"] is None or value < entry["oldest_ready_at"]):
            entry["oldest_ready_at"] = value
    return result, [{"task_type": name, "queued": count, "code": "concurrency_policy_missing"}
                    for name, count in sorted(unknown_types.items())], scheduled
