"""外围阶段诊断；写入失败不改变已有业务结果。"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def report_phase(report, *, non_interrupting=False, **event):
    """尽力保存新增观察；必须收口区不因诊断错误新增中断边界。"""
    from core.operations import task_gateway
    from core.auth.state_machine import CancellationRequested
    from core.operations.runtime import OperationAccountDeactivated, OperationCancelled

    if report is None:
        return None
    try:
        return report(**event)
    except (CancellationRequested, OperationCancelled, OperationAccountDeactivated, PermissionError, task_gateway.OperationLeaseLost,
            task_gateway.OperationLeaseUnavailable, *task_gateway.SETTLEMENT_CONTROL_ERRORS):
        if not non_interrupting:
            raise
        logger.warning("任务关键收口阶段诊断暂未保存：阶段=%s，继续原业务结算", event.get("stage"))
        return None
    except Exception as exc:
        logger.warning("任务阶段诊断暂未保存：阶段=%s，异常类型=%s", event.get("stage"), type(exc).__name__)
        return None
