"""读取许可线程与批量准入恢复责任，并按共同截止时间排空。"""
import threading
import time


def _managed_counts():
    from . import managed_admission_recovery

    return managed_admission_recovery.runtime_counts()


def managed_admissions_idle():
    counts = _managed_counts()
    return all(type(counts.get(key)) is int and counts[key] == 0 for key in ("pending", "inflight"))


def drain_admissions(deadline):
    """未持有释放锁；仅有待取证责任时才调用有限恢复入口。"""
    from . import managed_admission_recovery

    while not managed_admissions_idle():
        remaining = float(deadline) - time.monotonic()
        if remaining <= 0:
            return False
        managed_admission_recovery.resolve_pending(deadline=deadline)
        if not managed_admissions_idle():
            threading.Event().wait(min(.05, max(0.0, float(deadline) - time.monotonic())))
    return True


def idle_for_owner_retry(owner):
    if not managed_admissions_idle() or not owner._RELEASE_LOCK.acquire(blocking=False):
        return False
    try:
        idle = not (owner._ADMISSION_INFLIGHT or owner._LEGACY_ADMISSIONS or owner._RELEASE_PENDING
                    or owner._RELEASE_INFLIGHT or owner._PERMIT_RENEWALS
                    or owner._REGISTRATION_FAILED.is_set())
    finally:
        owner._RELEASE_LOCK.release()
    # 准入可在首次读取后完成移交；离开释放锁再复核新发布的恢复责任。
    return idle and managed_admissions_idle()


def active_admissions(owner):
    with owner._RELEASE_LOCK:
        return owner._ADMISSION_INFLIGHT + len(owner._LEGACY_ADMISSIONS)


def release_runtime_status(owner):
    counts = _managed_counts()
    with owner._RELEASE_LOCK:
        handles = list(owner._PERMIT_RENEWALS.values())
    for handle in handles:
        if handle._start_complete and not handle.thread.is_alive():
            handle.release()
    with owner._RELEASE_LOCK:
        return {"pending": len(owner._RELEASE_PENDING), "inflight": owner._RELEASE_INFLIGHT,
                "alive": bool(owner._RELEASE_RETRY_THREAD and owner._RELEASE_RETRY_THREAD.is_alive()),
                "registration_pending": int(owner._REGISTRATION_FAILED.is_set()),
                "renewal_pending": sum(int(not handle.participating) for handle in owner._PERMIT_RENEWALS.values()),
                "batch_admission_pending": counts.get("pending"),
                "batch_admission_inflight": counts.get("inflight")}


def stop_release_runtime(owner, deadline):
    admissions_idle = drain_admissions(deadline)
    with owner._RELEASE_LOCK:
        thread = owner._RELEASE_RETRY_THREAD
        renewals = list(owner._PERMIT_RENEWALS.values())
    for handle in renewals:
        handle.release(deadline=deadline)
    if thread is not None and thread is not threading.current_thread():
        thread.join(timeout=max(0.0, float(deadline) - time.monotonic()))
    status = owner.release_runtime_status()
    return (admissions_idle and not any(status.values()) and owner.active_admissions() == 0
            and all(handle.release_confirmed for handle in renewals))
