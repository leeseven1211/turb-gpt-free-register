"""Team 任务注册入口与原调用方使用的接口。"""
from __future__ import annotations

from core.operations import task_gateway as gateway
from core.teams.execution_common import SOURCE_SYSTEM, TASK_TYPES, _error_info, _failure, _validate_gateway_fence
from core.teams.execution_control import cancel_task, retry_task, terminate_task
from core.teams.execution_recovery import reconcile_execution_projections
from core.teams.invitation_execution import _accept, _invite
from core.teams.join_execution import _identity_coordinator, _join
from core.teams.join_request_execution import _join_request
from core.teams.outbox import _drain, ensure_outbox_drain, process_pending_outbox, recover_pending, wake_outbox
from core.teams.submission import attach_sync_batch, enqueue_operation, enqueue_sync_batch, enqueue_team_action
from core.teams.workspace_execution import _probe, _reverify, _sync
from core.teams.workspace_observation import _snapshot


def register_handlers():
    from core.operations.concurrency import register_admission_alias
    from core.teams.role_changes import execute_member_roles
    from core.teams.member_leaves import execute_member_leaves
    from core.teams.member_removals import execute_member_removals
    handlers = {
        "team_probe": _probe, "team_sync": _sync, "team_reverify": _reverify,
        "team_join_request": _join_request, "team_join": _join,
        "team_invite": _invite, "team_accept": _accept, "team_outbox_drain": _drain,
        "team_member_roles": execute_member_roles,
        "team_member_leave": execute_member_leaves,
        "team_member_remove": execute_member_removals,
    }
    for name, handler in handlers.items():
        register_admission_alias(name, "account_setup_retry")
        gateway.register_operation_handler(
            name, handler, source_systems=(SOURCE_SYSTEM,), retry_handler=retry_task,
            cancel_handler=cancel_task, terminate_handler=terminate_task,
        )
    return tuple(handlers)
