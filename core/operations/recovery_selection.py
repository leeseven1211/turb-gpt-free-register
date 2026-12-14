"""恢复前的精确任务排除范围与旧版兼容校验。"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any


def legacy_recovery_exclusions(owner,
    task_types: set[str] | frozenset[str] | tuple[str, ...],
    *,
    legacy_source_systems: tuple[str, ...] | list[str] | set[str] | frozenset[str] | None = None,
    operation_logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Return row-level fences for legacy recovery.

    A category-wide ``has_active`` bit is unsafe during the migration: an
    active native Run for account A must not leave an unrelated legacy row for
    account B running forever.  A failed safety query deliberately returns
    ``skip_all`` so startup cannot clear a durable worker while its ownership
    is uncertain.
    """
    active_logger = operation_logger or owner.logger
    normalized = tuple(sorted({str(item).strip() for item in task_types if str(item).strip()}))
    target_source_systems = None if legacy_source_systems is None else {
        str(item).strip() for item in legacy_source_systems if str(item).strip()
    }
    empty = {
        "skip_all": False,
        "account_ids": [],
        "source_ids": [],
        "source_fences": [],
    }
    try:
        result = owner.operation_task_store.list_active_runtime_recovery_exclusions(
            task_types=normalized,
        )
    except AttributeError:
        # Keep a safe rolling-upgrade fallback for an older coordinator facade.
        # It may over-skip, but it can never clear a row belonging to an active
        # durable operation.
        try:
            active = owner.operation_task_store.has_active_runtime_operations(task_types=normalized)
        except Exception:
            active_logger.exception("无法确认 durable Run 是否活跃，跳过本次 legacy recovery")
            return {**empty, "skip_all": True}
        return {
            "skip_all": bool(active),
            "account_ids": [],
            "source_ids": [],
            "source_fences": [],
        }
    except Exception:
        # A failed safety query must not let the old recovery code clear a
        # durable worker that may be alive in another process.
        active_logger.exception("无法读取 durable Run 行级恢复排除项，跳过本次 legacy recovery")
        return {**empty, "skip_all": True}

    if not isinstance(result, Mapping):
        active_logger.error("durable Run 行级恢复排除项格式无效，跳过本次 legacy recovery")
        return {**empty, "skip_all": True}
    try:
        account_ids = sorted({int(item) for item in (result.get("account_ids") or ())})
        raw_fences = result.get("source_fences") or ()
        source_fences: list[dict[str, str]] = []
        for item in raw_fences:
            if not isinstance(item, Mapping):
                raise ValueError("source fence 不是对象")
            source_system = str(item.get("source_system") or "").strip()
            source_id = str(item.get("source_id") or "").strip()
            if not source_system or not source_id:
                raise ValueError("source fence 缺少 namespace/id")
            source_fences.append({"source_system": source_system, "source_id": source_id})
        source_fences = sorted(
            source_fences,
            key=lambda item: (item["source_system"], item["source_id"]),
        )
        if target_source_systems is None:
            # Callers that only need a boolean must not receive an
            # unqualified id list that can later be applied to another table.
            source_ids = []
        else:
            source_ids = sorted({
                item["source_id"] for item in source_fences
                if item["source_system"] in target_source_systems
            })
            # A non-empty legacy source_ids response without namespaces is an
            # unsafe partial rollout. Do not clear any legacy category when
            # the exact source fence cannot be reconstructed.
            if not source_fences and result.get("source_ids"):
                return {**empty, "skip_all": True}
    except (TypeError, ValueError):
        active_logger.exception("durable Run 行级恢复排除项包含非法标识，跳过本次 legacy recovery")
        return {**empty, "skip_all": True}
    if account_ids or source_fences:
        active_logger.info(
            "按 durable active Run 行级保留 legacy 状态：types=%s accounts=%s source_fences=%s",
            list(normalized), account_ids, source_fences,
        )
    return {
        "skip_all": False,
        "account_ids": account_ids,
        "source_ids": source_ids,
        "source_fences": source_fences,
    }


def legacy_recovery_allowed(owner,
    task_types: set[str] | frozenset[str] | tuple[str, ...],
    *,
    operation_logger: logging.Logger | None = None,
) -> bool:
    """兼容布尔判断；启动恢复使用行级排除项。"""
    exclusions = owner.legacy_recovery_exclusions(task_types, operation_logger=operation_logger)
    return (
        not exclusions["skip_all"]
        and not exclusions["account_ids"]
        and not exclusions["source_ids"]
        and not exclusions.get("source_fences")
    )


def recover_ready_dependencies(owner, runtime_logger: logging.Logger | None = None) -> None:
    """唤醒已持久化的依赖续接；唯一 claim owner 仍为现有扫描器。"""
    active_logger = runtime_logger or owner.logger
    try:
        resumed_dependencies = owner.account_task_store.drain_ready_dependencies(initialized=True)
        if resumed_dependencies:
            active_logger.info("已恢复 %s 个待续接的账号补全父任务", resumed_dependencies)
    except Exception:
        # Dependency recovery is additive.  The durable ready rows remain
        # queryable and will be retried on the next startup/reconcile.
        active_logger.exception("恢复账号补全父子依赖失败；不影响 WebUI 启动")


