"""执行许可的进程内状态、续期、释放和排空。"""
from __future__ import annotations

import logging
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from core.operations.concurrency_policy import ConcurrencyPolicyError
from core.operations.execution_context import ExecutionContext, heartbeat_permit, release_permit
from core.storage.operations import permits

logger = logging.getLogger("core.operations.concurrency")


_CURRENT: ContextVar[ExecutionContext | None] = ContextVar("business_execution_permit", default=None)
_RELEASE_PENDING: dict[tuple[str, str], tuple[ExecutionContext, str]] = {}
_RELEASE_LOCK = threading.Lock()
_RELEASE_RETRY_THREAD: threading.Thread | None = None
_RELEASE_INFLIGHT = 0
_ADMISSION_INFLIGHT = 0
_LEGACY_ADMISSIONS: set[tuple[str, str]] = set()
_REGISTRATION_FAILED = threading.Event()
_PERMIT_RENEWALS: dict[tuple[str, str, str, str], Any] = {}


@contextmanager
def admission_in_progress():
    """在检查能否准入前登记本地认领，排空时可以准确计数。"""
    global _ADMISSION_INFLIGHT
    with _RELEASE_LOCK:
        _ADMISSION_INFLIGHT += 1
    try:
        yield
    finally:
        with _RELEASE_LOCK:
            _ADMISSION_INFLIGHT -= 1


def track_legacy_admission(permit_id: str, execution_id: str) -> None:
    with _RELEASE_LOCK:
        _LEGACY_ADMISSIONS.add((permit_id, execution_id))


def admission_registration_failed() -> bool:
    return _REGISTRATION_FAILED.is_set()


def mark_admission_registration_failed() -> None:
    _REGISTRATION_FAILED.set()


class _PermitRenewal:
    """持续持有原许可的心跳线程，直到确认线程已经退出。"""
    def __init__(self, context, stop, thread):
        self.stop = stop
        self.thread = thread
        self.participating = bool(getattr(context, "settlement_ticket", None))
        self.identity = (str(context._domain_url), str(context.domain_schema),
                         str(context.permit_id), str(context.execution_id))
        self.release_confirmed = False
        self._start_complete = False

    def start(self):
        try:
            self.thread.start()
        finally:
            self._start_complete = True

    def release(self, *, deadline=None):
        self.stop.set()
        if not self._start_complete:
            return False
        if self.thread.ident is not None:
            if self.thread is threading.current_thread():
                return False
            self.thread.join(timeout=0.0 if deadline is None else max(0.0, deadline - time.monotonic()))
        if self.thread.is_alive():
            return False
        self.release_confirmed = True
        with _RELEASE_LOCK:
            if _PERMIT_RENEWALS.get(self.identity) is self:
                _PERMIT_RENEWALS.pop(self.identity)
        return True


def _database_identity(value):
    from core.storage.database_identity import capture_database
    return capture_database(value)


def local_renewal_pending(permit_id: str, execution_id: str, *, schema=None, database_url=None) -> bool:
    """判断本地心跳是否仍在使用连接池。"""
    with _RELEASE_LOCK:
        handles = [handle for identity, handle in _PERMIT_RENEWALS.items()
                   if identity[2:] == (str(permit_id), str(execution_id))
                   and (schema is None or identity[1] == str(schema))
                   and (database_url is None or identity[0] == str(_database_identity(database_url)))]
    # 观察到线程已退出时，仍通过一次不等待的 join 确认后移除。
    for handle in handles:
        if handle._start_complete and not handle.thread.is_alive():
            handle.release()
    return any(not handle.release_confirmed for handle in handles)


def current_execution() -> ExecutionContext | None:
    return _CURRENT.get()


def set_execution_state(context: ExecutionContext, state: str) -> bool:
    return heartbeat_permit(context.permit_id, context.execution_id, state=state,
                            schema=context.domain_schema, database_url=context._domain_url)


def release_execution(context: ExecutionContext, *, reason: str = "worker_exit", deadline: float | None = None) -> bool:
    acquired = (context._release_lock.acquire() if deadline is None else
                context._release_lock.acquire(timeout=max(0.0, deadline - time.monotonic())))
    if not acquired:
        return False
    try:
        return _release_execution_locked(context, reason=reason, deadline=deadline)
    finally:
        context._release_lock.release()


def _release_execution_locked(context: ExecutionContext, *, reason: str, deadline: float | None = None) -> bool:
    if context.released:
        return False
    renewal = getattr(context, "_permit_renewal", None)
    if context.settlement_ticket:
        from core.operations import settlement

        if settlement.responsibility(context) is None or not settlement.release_eligible(context):
            settlement.request_release(context, reason=reason)
            return False
        if renewal is not None and not renewal.release(deadline=deadline):
            settlement.request_release(context, reason=reason)
            return False
        context._permit_release_error_code = ""
        try:
            result = release_permit(context.permit_id, context.execution_id, reason,
                                    schema=context.domain_schema, database_url=context._domain_url,
                                    settlement_verified=True, deadline=deadline)
        except Exception as exc:
            # 参与统一结算的许可释放失败由结算负责重试。
            context._permit_release_error_code, _permanent = settlement.classify_failure(exc)
            settlement.request_release(context, reason=reason)
            return False
        if result:
            context.released = True
            context._stop.set()
            permits.clear_execution_exit(context.permit_id, context.execution_id)
        return result
    if renewal is not None and not renewal.release(deadline=deadline):
        _queue_legacy_release(context, reason)
        return False
    permits.mark_execution_exited(context.permit_id, context.execution_id)
    context._stop.set()
    try:
        result = release_permit(context.permit_id, context.execution_id, reason,
                                schema=context.domain_schema, database_url=context._domain_url)
        context.released = True
        permits.clear_execution_exit(context.permit_id, context.execution_id)
        with _RELEASE_LOCK:
            _RELEASE_PENDING.pop((context.permit_id, context.execution_id), None)
            _LEGACY_ADMISSIONS.discard((context.permit_id, context.execution_id))
        return result
    except Exception:
        logger.exception("执行已退出，许可释放暂不可用，保留占用并重试：permit_id=%s", context.permit_id)
        _queue_legacy_release(context, reason)
        return False


def _queue_legacy_release(context, reason):
    global _RELEASE_RETRY_THREAD
    with _RELEASE_LOCK:
        _RELEASE_PENDING[(context.permit_id, context.execution_id)] = (context, reason)
        if _RELEASE_RETRY_THREAD is None or not _RELEASE_RETRY_THREAD.is_alive():
            _RELEASE_RETRY_THREAD = threading.Thread(target=_retry_releases, name="execution-permit-release", daemon=True)
            _RELEASE_RETRY_THREAD.start()


def _retry_releases() -> None:
    global _RELEASE_INFLIGHT
    while True:
        threading.Event().wait(1)
        with _RELEASE_LOCK:
            pending = list(_RELEASE_PENDING.values())
            if not pending:
                return
        for context, reason in pending:
            with _RELEASE_LOCK:
                _RELEASE_INFLIGHT += 1
            try:
                release_execution(context, reason=reason)
            finally:
                with _RELEASE_LOCK:
                    _RELEASE_INFLIGHT -= 1


def idle_for_owner_retry() -> bool:
    """只检查进程内活动，不等待锁或执行数据库操作。"""
    if not _RELEASE_LOCK.acquire(blocking=False):
        return False
    try:
        return not (_ADMISSION_INFLIGHT or _LEGACY_ADMISSIONS or _RELEASE_PENDING
                    or _RELEASE_INFLIGHT or _PERMIT_RENEWALS
                    or _REGISTRATION_FAILED.is_set())
    finally:
        _RELEASE_LOCK.release()


def active_admissions() -> int:
    """计入进行中的认领及此 Worker 尚未归还的旧路径许可。"""
    with _RELEASE_LOCK:
        return _ADMISSION_INFLIGHT + len(_LEGACY_ADMISSIONS)


def release_runtime_status() -> dict[str, Any]:
    """统计旧路径的释放重试及仍需处理的许可。"""
    with _RELEASE_LOCK:
        handles = list(_PERMIT_RENEWALS.values())
    for handle in handles:
        if handle._start_complete and not handle.thread.is_alive():
            handle.release()
    with _RELEASE_LOCK:
        return {"pending": len(_RELEASE_PENDING), "inflight": _RELEASE_INFLIGHT,
                "alive": bool(_RELEASE_RETRY_THREAD and _RELEASE_RETRY_THREAD.is_alive()),
                "registration_pending": int(_REGISTRATION_FAILED.is_set()),
                "renewal_pending": sum(int(not handle.participating) for handle in _PERMIT_RENEWALS.values())}


def stop_release_runtime(deadline: float) -> bool:
    """按同一截止时间等待现有释放线程，保留失败记录。"""
    with _RELEASE_LOCK:
        thread = _RELEASE_RETRY_THREAD
        renewals = list(_PERMIT_RENEWALS.values())
    for handle in renewals:
        handle.release(deadline=deadline)
    if thread is not None and thread is not threading.current_thread():
        thread.join(timeout=max(0.0, float(deadline) - time.monotonic()))
    status = release_runtime_status()
    return (not any(status.values()) and active_admissions() == 0
            and all(handle.release_confirmed for handle in renewals))


@contextmanager
def execution_scope(context: ExecutionContext):
    """同步内部步骤继承当前许可，心跳只证明所有者存活，不触发业务重跑。"""
    if not validate_execution(context):
        raise ConcurrencyPolicyError("permit_owner_lost", "当前执行许可已失效")
    existing = current_execution()
    if existing is not None:
        if existing.permit_id != context.permit_id or existing.execution_id != context.execution_id:
            raise ConcurrencyPolicyError("concurrency_policy_invalid", "禁止在已有许可下嵌套另一个执行许可")
        yield context
        return
    if not permits.heartbeat(context.permit_id, context.execution_id, state="executing", thread_id=threading.get_ident(),
                             schema=context.domain_schema, database_url=context._domain_url):
        raise ConcurrencyPolicyError("permit_owner_lost", "当前执行许可已失效")
    token = _CURRENT.set(context)
    stop = threading.Event()

    def renew():
        while not stop.wait(10):
            try:
                if not heartbeat_permit(context.permit_id, context.execution_id,
                                        schema=context.domain_schema, database_url=context._domain_url):
                    logger.error("执行许可归属已变化：permit_id=%s", context.permit_id)
                    return
            except Exception:
                logger.exception("执行许可心跳暂不可用，保留占用并停止新准入")

    thread = threading.Thread(target=renew, name=f"execution-permit-{context.permit_id[:8]}", daemon=True)
    renewal = _PermitRenewal(context, stop, thread)
    context._permit_renewal = renewal
    with _RELEASE_LOCK:
        _PERMIT_RENEWALS[renewal.identity] = renewal
    try:
        if getattr(context, "settlement_ticket", None):
            from core.operations import settlement
            settlement.register_cleanup(context, renewal, key=f"permit_heartbeat:{context.permit_id}", blocking=True)
        renewal.start()
        yield context
    finally:
        stop.set()
        # 此处只做不等待的释放检查，结算负责按共享截止时间等待。
        if not renewal._start_complete:
            renewal._start_complete = True
        renewal.release()
        _CURRENT.reset(token)


def validate_execution(context: ExecutionContext) -> bool:
    return not context.released and permits.validate(context.permit_id, context.execution_id,
                                                     schema=context.domain_schema, database_url=context._domain_url)
