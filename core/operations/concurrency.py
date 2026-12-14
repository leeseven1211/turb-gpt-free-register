"""业务执行许可的稳定入口。"""
from __future__ import annotations

from typing import Any

from core.operations.concurrency_admission import observe_waiting, observe_waiting_many, try_admit_and_claim
from core.operations.concurrency_policy import (
    POLICIES,
    AdmissionClass,
    ConcurrencyPolicyError,
    ConcurrencyStoreUnavailable,
    _ALIASES,
    _policy,
    _scope_policy,
    order_dispatch_candidates,
    register_admission_alias,
    resolve_admission_class,
)
from core.operations.execution_context import AdmissionResult, ExecutionContext
from core.operations.permit_lifecycle import (
    _PermitRenewal,
    active_admissions,
    current_execution,
    execution_scope,
    heartbeat_permit,
    idle_for_owner_retry,
    local_renewal_pending,
    release_execution,
    release_permit,
    release_runtime_status,
    set_execution_state,
    stop_release_runtime,
    validate_execution,
)
from core.storage.operations import permits
from core.storage.operations.admission_work import AdmissionWork, admission_scope


active_execution_keys = permits.active_execution_keys
active_execution_ids = permits.active_execution_ids
recover_execution_permits = permits.recover_execution_permits
owner_liveness = permits.owner_liveness
admission_transaction = admission_scope


def admission_lock(conn: AdmissionWork, *, schema: str | None = None) -> None:
    """兼容历史调用形式，只在准入工作单元的现有事务中加锁。"""
    return conn.lock_admission(schema=schema)


def has_active_execution(execution_key: str, *, conn=None) -> bool:
    return str(execution_key) in active_execution_keys(conn=conn)



def get_concurrency_status(*, include_details: bool = False) -> dict[str, Any]:
    from core.operations.concurrency_status import get_concurrency_status as load_status

    return load_status(include_details=include_details)


status_snapshot = get_concurrency_status
