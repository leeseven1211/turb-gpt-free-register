"""Canonical execution startup order; descriptions do not import any component."""
from __future__ import annotations

from dataclasses import dataclass

from contracts.operation_definitions import OPERATION_DEFINITIONS, WORKER_OPERATION_DEFINITIONS


@dataclass(frozen=True)
class ComponentSpec:
    name: str
    kind: str
    target: str
    required: bool = True
    with_logger: bool = False
    stop_target: str | None = None


_WORKER_HANDLERS = tuple(
    definition.worker_handler for definition in WORKER_OPERATION_DEFINITIONS if definition.worker_handler is not None
)


# Owner acquisition is performed by the controller before this sequence.
# T5 adds config observation explicitly; T3/T4/T6 wire this context's admission
# gate into every claim/producer path before this plan is activated.
COMPONENTS = (
    ComponentSpec("registration_storage", "initializer", "core.storage.registration:init"),
    ComponentSpec("operation_storage", "initializer", "core.operation_task_store:init"),
    ComponentSpec("sales_storage", "initializer", "core.sales.store:init"),
    ComponentSpec("settlement", "service", "core.operations.settlement:start_runtime",
                  stop_target="core.operations.settlement:stop_runtime"),
    ComponentSpec("bulk_storage", "initializer", "core.storage.operations.bulk:init"),
    ComponentSpec("c2a_monitor_storage", "initializer", "core.storage.c2a:init"),
    ComponentSpec("team_storage", "initializer", "core.storage.teams.repository:init"),
    ComponentSpec("config_observer", "service", "core.runtime.config_observer:create_config_observer"),
    ComponentSpec("recover_before_handlers", "recovery", "core.operations.reconciliation:recover_before_handlers", with_logger=True),
    ComponentSpec("proxy_pool", "service", "core.proxy.pool:start", required=False),
    *(ComponentSpec(handler.name, "handlers", handler.target) for handler in _WORKER_HANDLERS),
    ComponentSpec("verify_handlers", "check", "core.operations.task_gateway:registered_dispatch_types"),
    ComponentSpec("recover_before_dispatchers", "recovery", "core.operations.reconciliation:recover_before_dispatchers", with_logger=True),
    ComponentSpec("recover_team_operations", "recovery", "core.teams.runtime:recover_pending", with_logger=True),
    ComponentSpec("projection_worker", "service", "core.operation_task_store:start_projection_worker"),
    ComponentSpec("registration_dispatcher", "service", "core.registration.service:start_dispatcher",
                  stop_target="core.registration.service:stop_dispatcher"),
    ComponentSpec("operation_dispatcher", "service", "core.operations.task_gateway:start_dispatcher",
                  stop_target="core.operations.task_gateway:stop_dispatcher"),
    ComponentSpec("dependency_handler", "handlers", "core.accounts.completion_dependencies:submit_ready_completion_dependency"),
    ComponentSpec("dependency_dispatcher", "service", "core.operations.task_gateway:start_dependency_dispatcher",
                  stop_target="core.operations.task_gateway:stop_dependency_dispatcher"),
    ComponentSpec("bulk_workers", "service", "core.bulk_operations.service:start_workers"),
    ComponentSpec("butler_import_dispatcher", "service", "core.email.email_butler.manual_import:start_dispatcher",
                  stop_target="core.email.email_butler.manual_import:stop_dispatcher"),
    ComponentSpec("team_maintenance", "service", "core.teams.maintenance:start",
                  stop_target="core.teams.maintenance:stop"),
    ComponentSpec("recover_ready_dependencies", "recovery", "core.operations.reconciliation:recover_ready_dependencies", with_logger=True),
    ComponentSpec("recover_local_artifacts", "recovery", "core.operations.reconciliation:recover_local_artifacts", with_logger=True),
    ComponentSpec("sms_cancel_worker", "service", "core.sms.provider:start_cancel_worker"),
    ComponentSpec("recover_account_background_state", "recovery", "core.operations.reconciliation:recover_account_background_state", with_logger=True),
    ComponentSpec("deactivation_scanner", "service", "core.accounts.deactivation.mail_scan:start_periodic_scanner"),
    ComponentSpec("at_refresher", "service", "core.accounts.token_refresh:start_periodic_refresher"),
    ComponentSpec("codex_refresher", "service", "core.codex.token_refresh_service:start_periodic_refresher"),
    ComponentSpec("sub2api_sync", "service", "core.integrations.sub2api.jobs:start_periodic_sync"),
    ComponentSpec("sub2api_monitor", "service", "core.integrations.sub2api.monitor:start_periodic_monitor"),
    ComponentSpec("c2a_monitor", "service", "core.integrations.c2a.monitor:start_periodic_monitor"),
    ComponentSpec("sales_sync", "service", "core.sales.runtime:start_periodic_sync",
                  stop_target="core.sales.runtime:stop_periodic_sync"),
    ComponentSpec("auth_context_cleanup", "service", "core.accounts.auth_context_cleanup:start_periodic_cleanup"),
    ComponentSpec("task_retention", "service", "core.operations.retention:start_periodic_cleanup"),
    ComponentSpec("registration_proxy_backfill", "service",
                  "core.operations.reconciliation:start_periodic_account_proxy_backfill",
                  required=False,
                  stop_target="core.operations.reconciliation:stop_periodic_account_proxy_backfill"),
    ComponentSpec("email_usage_reports", "service", "core.email.email_butler.usage_reports:start_worker", required=False),
    ComponentSpec("email_service_sync", "service", "core.email.email_butler.service_facts:start_worker", required=False),
)


# Web consumes the same application definitions but executes none of these
# callbacks. Both execution modes use exactly this one registration catalog.
HANDLER_COMPONENTS = tuple(spec.name for spec in COMPONENTS if spec.kind == "handlers")

REQUIRED_DISPATCH_TYPES = frozenset(
    task_type for definition in OPERATION_DEFINITIONS if definition.worker_handler is not None
    for task_type in definition.dispatch_types
)
