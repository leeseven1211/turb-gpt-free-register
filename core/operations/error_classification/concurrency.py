"""共享并发限制、排队等待及准入故障的展示。"""
from __future__ import annotations

import re

from .projection import _error_projection

_CONCURRENCY_ERROR_DETAILS = {
    "concurrency_policy_invalid": ("configuration", "CFG-CONC-001", "并发策略数值或执行范围无效"),
    "concurrency_policy_missing": ("configuration", "CFG-CONC-002", "任务类型尚未登记并发策略"),
    "scheduler_store_unavailable": ("system", "SYS-CONC-001", "调度存储暂不可用，任务保留排队"),
    "executor_submit_failed": ("system", "SYS-CONC-002", "执行器未接收任务，原队列已保留"),
    "permit_owner_lost": ("system", "SYS-CONC-003", "执行许可归属已变化，旧执行停止写回并等待核验"),
}
_CONCURRENCY_WAIT_REASONS = {
    "executor_capacity": "等待当前业务执行承载空位",
    "global_capacity": "等待部署全局执行空位",
    "type_capacity": "等待本任务类型执行空位",
    "batch_paused": "批次已暂停，等待继续执行",
    "batch_capacity": "等待当前批次执行空位",
    "account_busy": "账号正由其他任务使用",
    "execution_active": "上一次执行仍在退出或清理",
    "resource_capacity": "等待业务资源执行空位",
    "fairness_turn": "等待其他可运行任务轮转",
    "not_due": "等待下次计划执行时间",
    "concurrency_policy_migration_required": "等待显式确认并保存部署并发策略",
}


def _concurrency_error_projection(raw, error_code, summary, stage):
    candidates = [str(error_code or ""), str(summary.get("error_code") or ""),
                  str(summary.get("cause_code") or ""), raw.partition(":")[0]]
    for name in (*_CONCURRENCY_ERROR_DETAILS, *_CONCURRENCY_WAIT_REASONS):
        if name in candidates or re.search(rf"(?<![a-z_]){re.escape(name)}(?![a-z_])", raw.lower()):
            if name in _CONCURRENCY_WAIT_REASONS:
                result = _error_projection(
                    "task.pending", "system", "并发调度", "等待执行",
                    stage=stage, error_code=name, raw=raw,
                    summary=_CONCURRENCY_WAIT_REASONS[name], display_code="TASK-CONC-WAIT",
                )
                result["is_error"] = False
                return result
            source, display_code, message = _CONCURRENCY_ERROR_DETAILS[name]
            return _error_projection(name, source, "并发调度", "策略错误" if source == "configuration" else "执行协调异常",
                               stage=stage, error_code=name, raw=raw, summary=message, display_code=display_code)
    return None
