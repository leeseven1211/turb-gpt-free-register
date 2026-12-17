"""将归还集合的原责任、运行代和排空预算接入结算 owner。"""
from collections.abc import Mapping

from . import permit_handoff_batch as batch
from .handoff_batch_types import NativeHandoffRequest
from .settlement_contracts import SettlementDomain, _digest


def _counts(owner):
    if owner._HANDOFF_BATCH_STATE is None:
        return {"queued": 0, "selected": 0, "unconsumed": 0, "active_groups": 0, "unverified": 0}
    try:
        return batch._runtime_counts(owner=owner)
    except Exception:
        return {"queued": 0, "selected": 0, "unconsumed": 0, "active_groups": 0, "unverified": 1}


def pending(owner):
    counts = _counts(owner)
    return sum(counts[key] for key in ("queued", "selected", "unconsumed", "unverified"))


def idle(owner):
    return not any(_counts(owner).values())


def initialize(owner):
    """调用方持 owner 锁；旧请求或已捕获旧 state 的冻结 caller 不能被换代。"""
    if not idle(owner) or any(item._handoff_release_inflight for item in owner._REGISTRY.values()):
        return False
    owner._HANDOFF_BATCH_STATE = batch._new_state()
    return True


def prepare_submission(owner):
    """原 carrier 活着且临时排空已解除时，只恢复完整空闲队列的预算。"""
    if (owner._STOP or owner._DEADLINE is not None or owner._THREAD is None
            or not owner._THREAD.is_alive() or owner._HANDOFF_BATCH_STATE is None):
        return False
    return batch._rearm_idle_runtime(owner=owner)


def _matches(owner, request, phase):
    if type(request) is not NativeHandoffRequest or phase not in {"queued", "selected", "io", "done"}:
        return False
    ticket, domain = request.ticket, request.domain
    key = (domain.domain_id, ticket["permit_id"], ticket["execution_id"])
    item = owner._REGISTRY.get(key)
    if item is None or key not in owner._EXPECTED:
        return False
    context, receipt = item.execution, item._receipt
    if (item.released or not item._release_inflight or not item._handoff_release_inflight
            or type(domain) is not SettlementDomain or getattr(context, "settlement_domain", None) != domain
            or getattr(context, "_domain_url", None) != domain.database_url
            or getattr(context, "domain_schema", None) != domain.permit_schema
            or owner._key(context, item.ticket) != key or not isinstance(receipt, Mapping)):
        return False
    context_ticket = getattr(context, "settlement_ticket", None)
    if not isinstance(context_ticket, Mapping):
        return False
    fingerprint = {field: receipt.get(field) for field in
                   ("receipt_id", "receipt_uuid", "transition_id", "request_digest", "actual_digest")}
    return (_digest(item.ticket) == _digest(ticket) == _digest(context_ticket)
            and _digest(fingerprint) == _digest(request.receipt_fingerprint))


def verify(owner):
    """只核不可变身份和队列冻结，不把可变业务资格转成登记丢失。"""
    if owner._HANDOFF_BATCH_STATE is None:
        return True
    try:
        requests = batch._owned_requests(owner=owner)
        return not _counts(owner)["unverified"] and all(_matches(owner, *entry) for entry in requests)
    except Exception:
        return False


def install_deadline(owner, deadline):
    owner._DEADLINE = float(deadline) if owner._DEADLINE is None else min(owner._DEADLINE, float(deadline))
    if owner._HANDOFF_BATCH_STATE is not None:
        batch._begin_shutdown(owner._DEADLINE, owner=owner)
    return owner._DEADLINE


def begin_shutdown(owner, deadline):
    with owner._CONDITION:
        effective = install_deadline(owner, deadline)
        owner._CONDITION.notify_all()
        return effective


def end_shutdown(owner, deadline):
    with owner._CONDITION:
        if (owner._DEADLINE != float(deadline) or owner._STOP
                or owner._THREAD is None or not owner._THREAD.is_alive()):
            return False
        owner._DEADLINE = None
        # 原队列尚有责任时不延长它们已经捕获的预算，下一轮仍可精确重试。
        if owner._HANDOFF_BATCH_STATE is not None:
            batch._reset_idle_runtime(owner=owner)
        owner._CONDITION.notify_all()
        return True


def begin_finalization(owner, deadline):
    with owner._CONDITION:
        owner._DEADLINE = float(deadline)
        if owner._HANDOFF_BATCH_STATE is not None:
            batch._begin_shutdown(owner._DEADLINE, owner=owner)
        owner._CONDITION.notify_all()
        return owner._DEADLINE


def stop(owner, deadline):
    """STOP 禁止队列再进库；原已开始 I/O 仍由捕获旧代的 caller 真实收尾。"""
    if owner._HANDOFF_BATCH_STATE is not None:
        batch._stop(deadline, owner=owner)
