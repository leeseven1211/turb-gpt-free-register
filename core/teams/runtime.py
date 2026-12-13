"""Team 运行时登记；出站维护由 Worker 承担，业务执行沿用统一调度器。"""
from core.operations import task_gateway
from core.teams import execution
from core.teams.execution import recover_pending, register_handlers


def register_actions():
    """登记已有 Team 任务的管理动作，供 Web 进程直接受理。"""
    for task_type in execution.TASK_TYPES:
        task_gateway.register_operation_actions(
            task_type, source_systems=(execution.SOURCE_SYSTEM,),
            retry_handler=execution.retry_task, cancel_handler=execution.cancel_task,
            terminate_handler=execution.terminate_task,
        )


__all__ = ["recover_pending", "register_actions", "register_handlers"]
