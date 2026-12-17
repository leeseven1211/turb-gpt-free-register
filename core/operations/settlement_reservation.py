"""在持久认领之前预留有界的本地结算责任，并逐票据消费。"""
from contextlib import contextmanager
from dataclasses import dataclass
from .managed_admission_contracts import GROUP_LIMIT


@dataclass
class _Reservation:
    remaining: int
    closed: bool = False


def has_credit(owner):
    """调用方必须持有 owner 锁；一次登记仅抵扣当前的一份预留。"""
    current = owner._RESERVATION.get()
    return current is not None and not current.closed and current.remaining > 0


def consume(owner):
    """调用方先在同一临界区发布原执行责任，再精确消费一份。"""
    if not has_credit(owner):
        return
    current = owner._RESERVATION.get()
    current.remaining -= 1
    owner._RESERVATIONS -= 1


@contextmanager
def reserve_admissions(owner, count):
    """在内部组上限内全额预留；退出只归还尚未消费的余额。"""
    if type(count) is not int or not 1 <= count <= GROUP_LIMIT:
        raise ValueError(f"结算准入预留数量必须为 1 至 {GROUP_LIMIT} 的整数")
    with owner._CONDITION:
        owner_blocked = owner._owner_blocks_claiming()
        granted = (
            not owner_blocked and owner._check_integrity() and owner._check_carrier_health()
            and not (owner._THREAD is not None and owner._STOP)
            and not owner._overdue_operation()
            and len(owner._EXPECTED) + owner._RESERVATIONS + count <= owner._MAX_RESPONSIBILITIES
        )
        if granted:
            owner._RESERVATIONS += count
        elif owner._ADMISSION is not None and not owner_blocked:
            owner._ADMISSION.block("settlement")
        reservation = _Reservation(count) if granted else None
        token = owner._RESERVATION.set(reservation)
    try:
        yield granted
    finally:
        with owner._CONDITION:
            owner._RESERVATION.reset(token)
            if reservation is not None and not reservation.closed:
                owner._RESERVATIONS -= reservation.remaining
                reservation.remaining = 0
                reservation.closed = True
                owner._update_admission()
                owner._CONDITION.notify_all()
