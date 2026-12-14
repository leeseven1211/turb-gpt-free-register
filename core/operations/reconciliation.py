# -*- coding: utf-8 -*-
"""任务运行恢复的应用编排，不拥有线程、执行许可或数据库事务。

启动入口按原顺序调用各恢复阶段；运行中的周期由 task_gateway 的既有
调度器控制。行级恢复规则在此保持唯一实现，实际状态转换仍由仓储拥有。
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable

from core.storage.operations import legacy_account_intents as db
from core.storage.operations import store as operation_task_store
from core.accounts.operation_handlers import RUNTIME_HANDLER_TYPES
from core.codex import operation_service as codex_operation_service
from core.operations import task_gateway as account_task_store
from core.runtime.periodic import PeriodicThread, execution_allowed

logger = logging.getLogger("webui.runtime")

_PROXY_BACKFILL = PeriodicThread("registration-proxy-backfill")
_PROXY_BACKFILL_BATCH_SIZE = 100
_PROXY_BACKFILL_BUDGET_SECONDS = 5.0
_PROXY_BACKFILL_RETRY_SECONDS = 30.0
_PROXY_BACKFILL_PAUSE_SECONDS = 0.5
_PROXY_BACKFILL_CHANGED_COOLDOWN_SECONDS = 300.0
_PROXY_BACKFILL_IDLE_SECONDS = 6 * 3600.0
_PROXY_BACKFILL_PROGRESS_EVERY = 5000

LEGACY_DURABLE_TASK_TYPES = frozenset({
    *RUNTIME_HANDLER_TYPES,
    "live_check", "token_refresh", "plan_check", "deactivation_mail",
    "codex_token_refresh", "codex_retry",
})


def legacy_recovery_exclusions(task_types, *, legacy_source_systems=None, operation_logger=None):
    from core.operations import recovery_selection
    return recovery_selection.legacy_recovery_exclusions(
        _recovery_owner(), task_types, legacy_source_systems=legacy_source_systems, operation_logger=operation_logger)


def legacy_recovery_allowed(task_types, *, operation_logger=None):
    from core.operations import recovery_selection
    return recovery_selection.legacy_recovery_allowed(_recovery_owner(), task_types, operation_logger=operation_logger)


def _recovery_owner():
    import sys
    return sys.modules[__name__]


def recover_before_handlers(runtime_logger: logging.Logger | None = None) -> None:
    """恢复执行归属与导入批次；在代理池和任务 handler 注册前调用。"""
    active_logger = runtime_logger or logger
    from core.storage.operations import recovery

    recovered_permits = recovery.recover_participating_executions()
    active_logger.info("执行许可恢复核验：已释放=%s，存活=%s，待核验=%s",
                       recovered_permits["released"], recovered_permits["alive"], recovered_permits["unverified"])
    from core.email.email_butler import manual_import as butler_manual_import
    recovered_imports = butler_manual_import.reconcile_interrupted()
    if recovered_imports:
        active_logger.warning("已恢复 %s 个因服务重启中断的 Butler 导入批次，可继续原批次", recovered_imports)


def recover_before_dispatchers(runtime_logger: logging.Logger | None = None) -> None:
    """恢复任务与兼容状态；在 handler 注册后、各 dispatcher 启动前调用。"""
    active_logger = runtime_logger or logger
    recovered_operation_runs = operation_task_store.recover_interrupted_runtime_runs()
    if recovered_operation_runs:
        active_logger.warning("已收口 %s 个因 WebUI 重启中断的原生账号操作", recovered_operation_runs)
    _resume_bulk_commands(active_logger)
    repaired_compatibility_projections = operation_task_store.repair_stale_compatibility_projections()
    if repaired_compatibility_projections:
        active_logger.warning(
            "已修复 %s 个底层已结束但统一任务仍显示活动的兼容投影",
            repaired_compatibility_projections,
        )
    live_check_recovery = legacy_recovery_exclusions(
        {"live_check", "token_refresh"}, legacy_source_systems=(),
    )
    if not live_check_recovery["skip_all"]:
        recovered_live_checks = db.recover_interrupted_live_checks(
            excluded_account_ids=live_check_recovery["account_ids"],
        )
        if recovered_live_checks:
            active_logger.warning("已恢复 %s 个因 WebUI 重启中断的查活状态", recovered_live_checks)
    else:
        active_logger.info("无法安全读取 durable live_check 行级排除项，跳过旧查活恢复")
    plan_check_recovery = legacy_recovery_exclusions(
        {"plan_check"}, legacy_source_systems=(),
    )
    if not plan_check_recovery["skip_all"]:
        recovered_plan_checks = db.recover_interrupted_plan_checks(
            excluded_account_ids=plan_check_recovery["account_ids"],
        )
        if recovered_plan_checks:
            active_logger.warning("已恢复 %s 个因 WebUI 重启中断的套餐查询状态", recovered_plan_checks)
    else:
        active_logger.info("无法安全读取 durable plan_check 行级排除项，跳过旧套餐查询恢复")
    registration_recovery = legacy_recovery_exclusions(
        {"registration_resume"},
        legacy_source_systems=("registration_jobs",),
    )
    if not registration_recovery["skip_all"]:
        recovered_jobs = db.recover_interrupted_registration_jobs(
            excluded_account_ids=registration_recovery["account_ids"],
            excluded_source_ids=registration_recovery["source_ids"],
        )
        if recovered_jobs:
            active_logger.warning("已恢复 %s 个因 WebUI 重启中断的注册/Codex 任务", recovered_jobs)
    else:
        active_logger.info("无法安全读取 durable registration_resume 行级排除项，跳过旧注册状态恢复")
    account_task_recovery = legacy_recovery_exclusions(
        LEGACY_DURABLE_TASK_TYPES,
        legacy_source_systems=("account_action_tasks",),
    )
    if not account_task_recovery["skip_all"]:
        recovered_account_tasks = account_task_store.recover_interrupted(
            excluded_account_ids=account_task_recovery["account_ids"],
            excluded_source_ids=account_task_recovery["source_ids"],
        )
        if recovered_account_tasks:
            active_logger.warning("已恢复 %s 个因 WebUI 重启中断的账号任务实例", recovered_account_tasks)
    else:
        active_logger.info("无法安全读取 durable 账号操作行级排除项，跳过兼容账号任务恢复")


def recover_ready_dependencies(runtime_logger: logging.Logger | None = None) -> None:
    from core.operations import recovery_selection
    recovery_selection.recover_ready_dependencies(_recovery_owner(), runtime_logger)


def recover_local_artifacts(runtime_logger: logging.Logger | None = None) -> None:
    """按原有能力开关清理孤儿浏览器与过期调试产物。"""
    active_logger = runtime_logger or logger
    from config.deployment import browser_enabled

    if browser_enabled():
        try:
            from core.browser.roxy.client import cleanup_orphaned_profiles

            orphan_result = cleanup_orphaned_profiles()
            if orphan_result.get("found"):
                active_logger.warning(
                    "Roxy 孤儿环境恢复完成：found=%s cleaned=%s failed=%s",
                    orphan_result.get("found"), orphan_result.get("cleaned"), orphan_result.get("failed"),
                )
        except Exception:
            active_logger.exception("Roxy 孤儿环境启动恢复失败；登记会保留到下次启动继续重试")

    try:
        from core.registration.debug import cleanup_expired_artifacts

        debug_cleanup = cleanup_expired_artifacts()
        if debug_cleanup.get("removed_files") or debug_cleanup.get("removed_dirs"):
            active_logger.info(
                "注册调试产物过期清理完成：files=%s dirs=%s",
                debug_cleanup.get("removed_files", 0),
                debug_cleanup.get("removed_dirs", 0),
            )
    except Exception:
        active_logger.exception("注册调试产物过期清理失败；不影响 WebUI 启动")


def recover_account_background_state(runtime_logger: logging.Logger | None = None) -> None:
    """在 SMS worker 启动后恢复 Codex 队列。"""
    active_logger = runtime_logger or logger
    resumed_codex_runs = codex_operation_service.resume_queued()
    if resumed_codex_runs:
        active_logger.info("已恢复调度 %s 个数据库队列中的 Codex attempt", resumed_codex_runs)


def run_deferred_account_proxy_backfill(
    runtime_logger: logging.Logger | None = None,
    *,
    limit: int | None = None,
    deadline: float | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> int:
    """在 Worker 心跳已启动后补齐历史账号代理上下文。"""
    active_logger = runtime_logger or logger
    try:
        kwargs = {} if limit is None else {"limit": int(limit)}
        if deadline is not None:
            kwargs["deadline"] = deadline
        if cancelled is not None:
            kwargs["cancelled"] = cancelled
        changed = int(db.backfill_account_registration_proxy_context(**kwargs) or 0)
    except Exception:
        active_logger.exception("历史账号注册代理来源及国家回填失败")
        return 0
    if changed:
        active_logger.info("已为 %s 个历史账号补齐注册代理来源/国家", changed)
    return changed


def _proxy_backfill_loop() -> None:
    """在独立维护线程中按账号 ID 推进，完成一轮后再从头扫描。"""
    ticker = _PROXY_BACKFILL.stop_event
    after_id: int | None = None
    scanned = changed = 0
    while not ticker.is_set():
        if not execution_allowed():
            if ticker.wait(1.0):
                return
            continue
        wait_for = _PROXY_BACKFILL_RETRY_SECONDS
        _PROXY_BACKFILL.work_started()
        try:
            page = db.backfill_account_registration_proxy_context_page(
                after_id=after_id, limit=_PROXY_BACKFILL_BATCH_SIZE,
                deadline=time.monotonic() + _PROXY_BACKFILL_BUDGET_SECONDS,
                cancelled=lambda: ticker.is_set() or not execution_allowed(),
            )
        except Exception as exc:
            logger.exception(
                "历史账号代理回填分页失败（%s），%.0f 秒后从当前游标重试",
                type(exc).__name__, wait_for,
            )
        else:
            previous_scanned = scanned
            scanned += page.scanned
            changed += page.changed
            if page.exhausted:
                if scanned:
                    logger.info("历史账号代理回填完成一轮，扫描 %s 个账号，更新 %s 次", scanned, changed)
                # 无任何历史账号需要补齐时进入长休眠，避免每 30 秒空扫全表抢占 DB/CPU。
                wait_for = _PROXY_BACKFILL_CHANGED_COOLDOWN_SECONDS if changed else _PROXY_BACKFILL_IDLE_SECONDS
                after_id = None
                scanned = changed = 0
            elif page.scanned:
                after_id = page.next_after_id
                wait_for = _PROXY_BACKFILL_PAUSE_SECONDS
                if (
                    not previous_scanned
                    or scanned // _PROXY_BACKFILL_PROGRESS_EVERY > previous_scanned // _PROXY_BACKFILL_PROGRESS_EVERY
                ):
                    logger.info("历史账号代理回填分页推进，本轮已扫描 %s 个账号，更新 %s 次", scanned, changed)
        finally:
            _PROXY_BACKFILL.work_finished()
        if ticker.wait(wait_for):
            return


def start_periodic_account_proxy_backfill() -> bool:
    """启动一次可观察、可停止的历史账号代理上下文维护。"""
    try:
        return _PROXY_BACKFILL.start(_proxy_backfill_loop)
    except Exception:
        logger.exception("历史账号代理上下文维护启动失败")
        return False


def stop_periodic_account_proxy_backfill(timeout: float = 2.0) -> bool:
    return _PROXY_BACKFILL.stop(timeout)


def account_proxy_backfill_status() -> dict:
    return _PROXY_BACKFILL.status(enabled=True)


def reconcile_recovered_projections(operation_logger: logging.Logger | None = None) -> int:
    """让维护服务收口通用恢复无法直接理解的业务状态投影。"""
    active_logger = operation_logger or logger
    try:
        from core.accounts.deactivation import mail_scan as deactivation_mail_service

        return int(deactivation_mail_service.reconcile_interrupted_scans() or 0)
    except Exception:
        active_logger.exception("恢复中断 Run 的业务状态投影失败")
        return 0


def _resume_bulk_commands(active_logger) -> None:
    from core.operations.bulk_mutation_service import resume_interrupted_commands

    try:
        count = resume_interrupted_commands()
        if count:
            active_logger.info("已重新排队 %s 个失联的批量命令", count)
    except Exception:
        active_logger.exception("恢复失联的批量命令失败")


def recover_stale_runtime_runs(operation_logger: logging.Logger | None = None) -> int:
    """收口失联 Run 并恢复领域投影；调用频率由既有 dispatcher 决定。"""
    active_logger = operation_logger or logger
    try:
        recovered = int(operation_task_store.recover_interrupted_runtime_runs() or 0)
    except Exception:
        active_logger.exception("周期性恢复中断 Run 失败")
        return 0
    _resume_bulk_commands(active_logger)
    reconcile_recovered_projections(active_logger)
    return recovered
