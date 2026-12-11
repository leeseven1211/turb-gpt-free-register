"""换绑服务入口及任务注册。"""
from __future__ import annotations

from core.accounts.email_change.actor import (
    _EmailChangeCleanup as _EmailChangeCleanup,
    _close_protocol_session as _close_protocol_session,
)
from core.accounts.email_change.mailbox import (
    _acquire_email_change_target as _acquire_email_change_target,
    _finalize_consumed_email as _finalize_consumed_email,
)
from core.accounts.email_change.protocol import EmailChangeProtocol
from core.accounts.email_change.reauth import (
    BeginChangeResult,
    _is_reauth_required as _is_reauth_required,
    begin_change_with_optional_reauth,
    perform_recent_login,
)
from core.accounts.email_change.remote_errors import (
    LocalRequestPrepareError,
    RemoteRequestRejected,
    RemoteRequestUnknown,
    _safe_local_failure_message as _safe_local_failure_message,
)
from core.accounts.email_change.settings import (
    EMAIL_CHANGE_CONFIG_ALLOWLIST,
    EMAIL_CHANGE_LIVE_RESOURCE_FAMILY,
    EMAIL_CHANGE_MAX_DUPLICATE_TARGET_REACQUISITIONS,
    EMAIL_CHANGE_RESOURCE_FAMILY,
    EMAIL_CHANGE_SOURCE_SYSTEM,
    EMAIL_CHANGE_TASK_TYPE,
    _config_snapshot as _config_snapshot,
)
from core.accounts.email_change.submission import submit_email_change, submit_email_change_bulk
from core.accounts.email_change.worker import (
    _handle_email_change as _handle_email_change,
    register_actions,
    register_operation_handlers,
)
from core.email import provider as email_provider
from core.operations import task_gateway
from core.storage import accounts as db


__all__ = [
    "EMAIL_CHANGE_CONFIG_ALLOWLIST",
    "EMAIL_CHANGE_LIVE_RESOURCE_FAMILY",
    "EMAIL_CHANGE_MAX_DUPLICATE_TARGET_REACQUISITIONS",
    "EMAIL_CHANGE_RESOURCE_FAMILY",
    "EMAIL_CHANGE_SOURCE_SYSTEM",
    "EMAIL_CHANGE_TASK_TYPE",
    "BeginChangeResult",
    "EmailChangeProtocol",
    "LocalRequestPrepareError",
    "RemoteRequestRejected",
    "RemoteRequestUnknown",
    "begin_change_with_optional_reauth",
    "perform_recent_login",
    "db",
    "email_provider",
    "task_gateway",
    "register_actions",
    "register_operation_handlers",
    "submit_email_change",
    "submit_email_change_bulk",
]


register_actions()
