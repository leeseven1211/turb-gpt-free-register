"""账号执行的结果投影、读回及运行时适配的兼容入口。"""
from __future__ import annotations

from core import db as db, operation_task_store as operation_task_store
from core.accounts.operation_lifecycle import (
    NativeTaskLifecycle as NativeTaskLifecycle,
    finish_native_context as finish_native_context,
    native_task_data as native_task_data,
)
from core.accounts.operation_receipts import (
    _password_reset_outcome as _password_reset_outcome,
    account_setup_readback as account_setup_readback,
    account_setup_receipt as account_setup_receipt,
)
from core.accounts.operation_result_projection import safe_operation_result as safe_operation_result
from core.accounts.operation_routes import (
    AccountRouteCleanup as AccountRouteCleanup,
    own_account_route as own_account_route,
)
