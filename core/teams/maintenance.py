"""Worker 内独立的 Team 维护。只核对本地状态并投递持久任务。"""
from __future__ import annotations

from contextlib import closing
import logging
import threading
import time

from core.operations import task_gateway
from core.runtime import execution_access
from core.runtime.periodic import PeriodicThread
from core.storage.teams import notifications
from core.teams import execution_recovery, outbox

logger = logging.getLogger(__name__)
_FALLBACK_SECONDS = 30.0
_RECONNECT_SECONDS = 5.0
_RETRY_SECONDS = 2.0
_POLL_SECONDS = 0.25
_thread = PeriodicThread('team-maintenance')
_lock = threading.Lock()
_working = False
_online = False
_counts = {'checks': 0, 'idle_checks': 0, 'processed': 0, 'reconciled': 0, 'failures': 0}


def idle_for_owner_retry() -> bool:
    with _lock:
        return not _working


def _allowed() -> bool:
    return not _thread.stop_event.is_set() and execution_access.execution_allowed()


def run_once() -> float:
    """先登记再复核，归属暂停和排空时不再领取。"""
    global _working
    with _lock:
        _working = True
    _thread.work_started()
    try:
        if not _allowed():
            return _POLL_SECONDS
        changed = execution_recovery.reconcile_execution_projections(recover=True)
        if not _allowed():
            return _POLL_SECONDS
        delivered = outbox.process_pending_outbox(admitted=_allowed)
        with _lock:
            _counts['checks'] += 1
            _counts['processed'] += delivered
            _counts['reconciled'] += changed
            if not delivered and not changed:
                _counts['idle_checks'] += 1
        if changed or delivered:
            logger.info('Team 维护完成，投递=%d，修复=%d', delivered, changed)
        if changed:
            task_gateway.notify_dispatch()
        return notifications.next_delay(outbox._OUTBOX_KINDS, ceiling=_FALLBACK_SECONDS)
    finally:
        _thread.work_finished()
        with _lock:
            _working = False


def _connection_state(connected: bool) -> None:
    global _online
    with _lock:
        _online = connected


def _disconnect(connection) -> None:
    _connection_state(False)
    if connection is not None:
        try:
            connection.close()
        except Exception as exc:
            logger.warning('Team 通知连接关闭异常，类型=%s', type(exc).__name__)


def _loop() -> None:
    connection = None
    next_check = reconnect = 0.0
    last_failure = None
    stop_event = _thread.stop_event
    try:
        while not stop_event.is_set():
            if connection is None and time.monotonic() >= reconnect:
                try:
                    connection = notifications.listen()
                    _connection_state(True)
                    # 先订阅再核对，覆盖启动或断线间隙里已经提交的事件。
                    next_check = 0.0
                except Exception as exc:
                    logger.warning('Team 通知暂不可用，转定时核对，类型=%s', type(exc).__name__)
                    reconnect = time.monotonic() + _RECONNECT_SECONDS
            now = time.monotonic()
            if now >= next_check and _allowed():
                try:
                    delay = run_once()
                    if last_failure is not None:
                        logger.info('Team 维护已恢复')
                        last_failure = None
                except Exception as exc:
                    with _lock:
                        _counts['failures'] += 1
                    if last_failure != type(exc).__name__:
                        last_failure = type(exc).__name__
                        logger.warning('Team 维护稍后重试，类型=%s', last_failure)
                    _thread.record_error('team_maintenance_retry')
                    delay = _RETRY_SECONDS
                next_check = time.monotonic() + delay
            if stop_event.is_set():
                break
            wait = next_check - time.monotonic()
            timeout = min(_POLL_SECONDS, wait) if wait > 0 else _POLL_SECONDS
            if connection is None:
                next_check = min(next_check, time.monotonic() + _RETRY_SECONDS)
                stop_event.wait(timeout)
                continue
            try:
                with closing(connection.notifies(timeout=timeout, stop_after=1)) as notices:
                    if next(notices, None) is not None:
                        next_check = 0.0
            except Exception as exc:
                _disconnect(connection)
                connection = None
                logger.warning('Team 通知连接中断，类型=%s', type(exc).__name__)
                reconnect = time.monotonic() + _RECONNECT_SECONDS
                next_check = 0.0
    finally:
        _disconnect(connection)


def start() -> bool:
    return _thread.start(_loop)


def stop(*, timeout: float = 2.0) -> bool:
    return _thread.stop(timeout)


def status() -> dict:
    snapshot = _thread.status(enabled=True)
    with _lock:
        return {**snapshot, 'listening': _online, **_counts}
