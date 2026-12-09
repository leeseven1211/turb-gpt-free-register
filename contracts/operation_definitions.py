"""非注册任务的装配及领域归属声明。"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class HandlerRegistration:
    order: int
    name: str
    target: str


@dataclass(frozen=True)
class OperationType:
    name: str
    diagnostic_domain: str
    admission_class: str | None
    deferred_admission_alias: bool = False

    @property
    def step_template(self) -> str:
        """以持久任务类型作为步骤目录的模板键。"""
        return self.name


@dataclass(frozen=True)
class OperationDefinition:
    """同一组领域登记入口负责的任务类型，worker_handler 在调度恢复前安装。"""

    operations: tuple[OperationType, ...]
    action_targets: tuple[str, ...]
    worker_handler: HandlerRegistration | None = None
    action_only_operations: tuple[OperationType, ...] = ()

    @property
    def dispatch_types(self) -> tuple[str, ...]:
        return tuple(operation.name for operation in self.operations)

    @property
    def action_only_types(self) -> tuple[str, ...]:
        return tuple(operation.name for operation in self.action_only_operations)


# 元组保持 Web 动作登记顺序，Worker 使用各 handler 原有的启动顺序。
OPERATION_DEFINITIONS = (
    OperationDefinition(
        (
            OperationType("account_setup_retry", "account_setup", "account_setup_retry"),
            OperationType("password_setup", "account_setup", "password_setup"),
            OperationType("password_change", "account_setup", "password_change"),
            OperationType("password_reset_required", "account_setup", "password_reset_required"),
            OperationType("twofa_setup", "account_setup", "twofa_setup"),
            OperationType("twofa_change", "account_setup", "twofa_change"),
            OperationType("account_completion", "aggregates", "account_setup_retry"),
            # 旧转交任务仍按注册驱动选择额度，实际注册续跑由注册调度器处理。
            OperationType("registration_resume", "registration", None),
        ),
        ("core.accounts.operation_handlers:register_actions",),
        HandlerRegistration(20, "account_handlers", "core.accounts.operation_handlers:register_runtime_handlers"),
    ),
    OperationDefinition(
        (
            OperationType("account_inspection", "accounts_health", "account_inspection"),
            OperationType("live_check", "accounts_health", "live_check"),
            OperationType("token_refresh", "accounts_health", "token_refresh"),
            OperationType("plan_check", "accounts_health", "plan_check"),
            OperationType("deactivation_mail", "accounts_health", "deactivation_mail"),
            OperationType("extract_link", "commerce", "extract_link"),
            OperationType("email_change", "account_setup", "email_change"),
        ),
        (
            "core.accounts.liveness.service:register_actions",
            "core.accounts.plans.service:register_actions",
            "core.accounts.deactivation.mail_scan:register_actions",
            "core.accounts.email_change.service:register_actions",
            "core.accounts.inspection.service:register_actions",
            "core.extract_link.service:register_actions",
        ),
        HandlerRegistration(10, "maintenance_handlers",
                            "core.accounts.liveness.service:register_maintenance_operation_handlers"),
        action_only_operations=(OperationType("account_inspection_batch", "accounts_health", None),),
    ),
    OperationDefinition(
        (OperationType("codex_retry", "codex", "codex_retry"),), ("core.codex.operation_service:register_actions",),
        HandlerRegistration(30, "codex_retry_handler", "core.codex.operation_service:register_handler"),
    ),
    OperationDefinition(
        (OperationType("codex_token_refresh", "codex", "codex_token_refresh"),),
        ("core.codex.token_refresh_actions:register_actions",),
        HandlerRegistration(40, "codex_refresh_handler", "core.codex.token_refresh_service:_register_worker"),
    ),
    OperationDefinition(
        (OperationType("sub2api_scan", "codex", "sub2api_scan"),),
        ("core.integrations.sub2api.monitor:register_actions",),
        HandlerRegistration(60, "sub2api_monitor_handler", "core.integrations.sub2api.monitor:register_handler"),
    ),
    # 周期同步组件沿用既有启动阶段，在早期 handler 核验之后登记。
    OperationDefinition(
        (OperationType("sub2api_sync", "codex", "sub2api_sync"),), ("core.integrations.sub2api.jobs:register_actions",),
    ),
    OperationDefinition(
        (OperationType("sub2api_manual_upload", "codex", "sub2api_sync"),),
        ("core.integrations.sub2api.manual_upload:register_actions",),
        HandlerRegistration(70, "sub2api_upload_handler", "core.integrations.sub2api.manual_upload:register_handler"),
    ),
    OperationDefinition(
        (OperationType("c2a_session_reimport", "codex", "c2a_sync", deferred_admission_alias=True),),
        ("core.integrations.c2a.manual_sync:register_actions",),
        HandlerRegistration(80, "c2a_sync_handler", "core.integrations.c2a.manual_sync:register_handler"),
    ),
    OperationDefinition(
        (OperationType("c2a_scan", "codex", "maintenance_check"),),
        ("core.integrations.c2a.monitor:register_actions",),
        HandlerRegistration(90, "c2a_monitor_handler", "core.integrations.c2a.monitor:register_handler"),
    ),
    OperationDefinition(
        (OperationType("sentinel_maintenance_check", "registration", "maintenance_check"),),
        ("core.maintenance.sentinel:register_actions",),
        HandlerRegistration(50, "sentinel_handler", "core.maintenance.sentinel:register_handler"),
    ),
    OperationDefinition(
        (OperationType("sales_sync", "commerce", "sales_sync"),), ("core.sales.runtime:register_actions",),
        HandlerRegistration(110, "sales_handler", "core.sales.runtime:register_handler"),
    ),
    OperationDefinition(
        tuple(OperationType(name, "aggregates", "account_setup_retry", deferred_admission_alias=True)
              for name in ("team_probe", "team_sync", "team_reverify", "team_join_request", "team_join", "team_invite",
                           "team_accept", "team_outbox_drain", "team_member_roles", "team_member_leave")),
        ("core.teams.runtime:register_actions",),
        HandlerRegistration(100, "team_handlers", "core.teams.runtime:register_handlers"),
    ),
)

# 并发状态按 Worker 的领域顺序展示初始别名，周期登记的任务排在末尾。
WORKER_OPERATION_DEFINITIONS = tuple(sorted(
    OPERATION_DEFINITIONS,
    key=lambda definition: definition.worker_handler.order if definition.worker_handler else float("inf"),
))
OPERATION_TYPES = MappingProxyType({
    operation.name: operation
    for definition in WORKER_OPERATION_DEFINITIONS
    for operation in (*definition.operations, *definition.action_only_operations)
})

# 历史巡检子项和批量终止展示类型继续由步骤和诊断目录读取。
READ_COMPATIBILITY_OPERATION_TYPES = frozenset({"account_inspection_item", "bulk_terminate"})
