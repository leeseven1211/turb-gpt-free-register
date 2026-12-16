"""批量新 Run 的刷新选择器迁移；历史批次和请求身份保持原值。"""
from collections.abc import Mapping

from core.accounts.liveness.settings import migrate_refresh_snapshot, retired_refresh_snapshot

RETIRED_REASON = "refresh_protocol_snapshot_retired"


def uses_refresh(operation: str, snapshot: Mapping) -> bool:
    if operation == "token_refresh":
        return True
    if operation == "plan_check":
        return bool(snapshot.get("auto_refresh_at_enabled", False))
    if operation == "account_completion":
        return bool(snapshot.get("refresh_at_enabled", False))
    return operation == "password_setup" and bool(snapshot.get("password_change_refresh_before_reset", False))


def frozen_refresh_retired(operation: str, snapshot: Mapping) -> bool:
    return uses_refresh(operation, snapshot) and retired_refresh_snapshot(snapshot)


def is_explicit_retry(target: Mapping) -> bool:
    # 新轮次即使原目标未生成 Run，也属于用户明确重跑，允许在新 Run 边界迁移。
    return bool(target.get("source_task_id") or target.get("retry_from_target_round_id"))


def new_run_context(context: Mapping) -> dict:
    raw = context.get("config_snapshot") or {}
    snapshot = dict(raw) if isinstance(raw, Mapping) else {}
    migrated = migrate_refresh_snapshot(snapshot)
    return {**context, "config_snapshot": migrated,
            "refresh_protocol_migrated": snapshot != migrated}


def migration_receipt(item: Mapping, context: Mapping | None) -> dict:
    if not context or not context.get("refresh_protocol_migrated"):
        return {}
    target = item.get("target") or {}
    receipt = {"source_run_id": int(target.get("source_run_id_snapshot") or 0) or None,
               "reason": "unified_protocol"}
    if not receipt["source_run_id"] and target.get("retry_from_target_round_id"):
        receipt["source_target_round_id"] = int(target["retry_from_target_round_id"])
    return {"refresh_protocol_migration": receipt}


def same_selection_parameters(operation: str, raw: Mapping, saved: Mapping, normalized: Mapping) -> bool:
    # 旧版本曾有不同执行含义。原幂等键只能找回原请求，不能把 v2/v3 合并为同一意图。
    from contracts.operation_drivers import REFRESH_AT_HISTORICAL_VERSIONS
    legacy_driver = str(saved.get("refresh_driver") or "").strip().lower() in REFRESH_AT_HISTORICAL_VERSIONS
    if operation == "token_refresh" and ("refresh_protocol_version" in saved or legacy_driver):
        return dict(raw) == dict(saved)
    return dict(normalized) == dict(saved)


def batch_parameters(operation: str, raw: Mapping, normalized: Mapping, selection: Mapping) -> dict:
    saved = selection.get("parameters") or {}
    if not same_selection_parameters(operation, raw, saved, normalized):
        return dict(normalized)
    # 保留已消费名单的原参数摘要，使仓储先按原 request_hash 找回旧批次。
    return dict(saved)
