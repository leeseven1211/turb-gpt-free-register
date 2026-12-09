"""安装任务中心的管理动作。"""
from __future__ import annotations

from importlib import import_module

from contracts.operation_definitions import OPERATION_DEFINITIONS


ACTION_TARGETS = tuple(
    target for definition in OPERATION_DEFINITIONS for target in definition.action_targets
)


def register_actions() -> None:
    """在服务路由前登记各领域对持久化任务开放的管理动作。"""
    for target in ACTION_TARGETS:
        module, function = target.split(":", 1)
        getattr(import_module(module), function)()
