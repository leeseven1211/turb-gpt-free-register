"""读取原执行的租约与清理确认事实。"""


def _lease_confirmed(lease):
    # 原生租约用自己的锁保护状态修改和数据库 I/O。
    # 此处直接读取原子更新的状态，避免取得租约锁。
    data = vars(lease)
    confirmed = (data.get("_state") == "release_confirmed"
                 or data.get("release_confirmed") is True
                 or data.get("released") is True or data.get("_released") is True)
    heartbeat = data.get("_heartbeat_thread")
    return bool(confirmed and (heartbeat is None or not heartbeat.is_alive()))


def _confirmed(resource, result=None):
    if result is False:
        return False
    data = vars(resource)
    return bool(data.get("release_confirmed") is True
                or data.get("released") is True or data.get("_released") is True
                or result is True)


def _cleanup_confirmed(cleanup):
    return cleanup.confirmed or _confirmed(cleanup.handle)


def _resources_pending(item):
    return (any(not _lease_confirmed(lease) for lease, _ in item._leases)
            or any(cleanup.blocking and not _cleanup_confirmed(cleanup) for cleanup in item._cleanups)
            or item._durable_pending)


def _precleanup_pending(item):
    return (any(cleanup.before_transition and not _cleanup_confirmed(cleanup)
                for cleanup in item._cleanups)
            or bool(item.intent is not None
                    and item.intent.origin.get("lease_requirement") == "step_release_unconfirmed"
                    and any(kind == "step" and not _lease_confirmed(lease)
                            for lease, kind in item._leases)))
