"""保留集合准入提交结果不明及登记失败的原票据，只补偿而不执行业务。"""
from dataclasses import dataclass, field
import threading
import time
import uuid

from core.runtime.process import get_runtime_context
from core.storage.operations import admission_work
from core.operations.settlement_contracts import OperationSettlementPending, SettlementIntent, same_intent


_LOCK = threading.RLock()
_RESOLVE_LOCK = threading.Lock()
_PENDING = {}
_INFLIGHT = 0
_REASON = "managed_admission_pending"


@dataclass
class _Pending:
    results: tuple
    requests: tuple
    scopes: dict
    contexts: dict
    domain: object = None
    committed: bool = False
    completed: set = field(default_factory=set)
    gate: object = None
    next_attempt: float = 0.0
    error_code: str = ""


def runtime_counts():
    with _LOCK:
        return {"pending": len(_PENDING), "inflight": _INFLIGHT}


def status_pending():
    return runtime_counts()["pending"]


def status_inflight():
    return runtime_counts()["inflight"]


def retain_pending(results, contexts, requests, scopes, *, committed=False, domain=None):
    """先关闭本模块门禁，再保存整组责任；原始票据永不由派发异常吞掉。"""
    runtime = get_runtime_context()
    gate = runtime.admission if runtime is not None else None
    entry = _Pending(tuple(results), tuple(requests), dict(scopes),
                     {str(item.permit_id): item for item in contexts}, domain, committed, gate=gate)
    token = uuid.uuid4().hex
    with _LOCK:
        if gate is not None:
            gate.block(_REASON)
        _PENDING[token] = entry
    return token


def retain_contexts(contexts):
    """保留已完整登记但尚未提交执行器的执行，复用原未启动补偿。"""
    contexts = tuple(contexts)
    if not contexts:
        return None
    results, requests, scopes = [], [], {}
    for index, context in enumerate(contexts):
        results.append({"permit_id": context.permit_id, "execution_id": context.execution_id,
                        "policy_revision": context.policy_revision, "claimed_run": context.claimed_run,
                        "settlement_ticket": context.settlement_ticket,
                        "settlement_domain": context.settlement_domain})
        requests.append({"execution_key": context.execution_key, "task_type": context.task_type})
        scopes[index] = context.admission_scopes
    return retain_pending(results, contexts, requests, scopes, committed=True)


def _rollback_handed_off(context):
    from core.operations import settlement

    intent = getattr(context, "_gateway_rollback_intent", None)
    item = settlement.responsibility(context)
    accepted = getattr(item, "intent", None)
    return bool(isinstance(intent, SettlementIntent) and item is not None and item.execution is context
                and same_intent(accepted, intent) and intent.kind == "defer"
                and intent.payload.get("subtype") == "unstarted_rollback"
                and all(intent.origin.get(key) == value for key, value in context.settlement_ticket.items()
                        if key not in {"lease_requirement", "lease_token", "leases"})
                and not item._callback_started and not item.callback_active
                and item.callback_exited and item.release_requested)


def _compensate(entry, deadline):
    from core.operations import settlement, task_gateway
    from core.operations.concurrency_admission_batch import _make_context

    if len(entry.results) != len(entry.requests):
        raise ValueError("集合准入责任索引数量不匹配")
    # 全部构造和登记完成后才交接任一补偿，不产生业务回调。
    for index, result in enumerate(entry.results):
        if (result.get("permit_id") and str(result["permit_id"]) not in entry.completed
                and str(result["permit_id"]) not in entry.contexts):
            entry.contexts[str(result["permit_id"])] = _make_context(result, entry.requests[index], entry.scopes[index])
    for key, context in entry.contexts.items():
        if key not in entry.completed and _rollback_handed_off(context):
            entry.completed.add(key)
    for key, context in entry.contexts.items():
        if key not in entry.completed and context.settlement_ticket:
            settlement.register_execution(context, context.settlement_ticket)
    for key, context in entry.contexts.items():
        if key in entry.completed:
            continue
        if time.monotonic() >= deadline:
            return False
        try:
            task_gateway.rollback_admission(context, reason="batch_admission_recovery", deadline=deadline)
        except OperationSettlementPending:
            if not _rollback_handed_off(context):
                raise
        entry.completed.add(key)
    return True


def resolve_pending(deadline=None):
    """每次最多处理一组；没有责任时不访问数据库，也不启动后台线程。"""
    global _INFLIGHT
    with _LOCK:
        if not _PENDING:
            return 0
    deadline = min(time.monotonic() + .5, float(deadline)) if deadline is not None else time.monotonic() + .5
    if time.monotonic() >= deadline or not _RESOLVE_LOCK.acquire(blocking=False):
        return 0
    token, entry = None, None
    try:
        with _LOCK:
            candidate = next(((key, item) for key, item in _PENDING.items()
                              if item.next_attempt <= time.monotonic()), None)
            if candidate is None:
                return 0
            token, entry = candidate
            _INFLIGHT += 1
        if not entry.committed:
            outcome = admission_work.resolve_managed_admission_outcome(
                entry.results, domain=entry.domain, deadline=deadline,
            )
            state = outcome.get("state")
            if state == "pending":
                entry.error_code = str(outcome.get("reason") or "outcome_pending")
                return 0
            if state == "committed":
                entry.committed = True
                originals = {str(item["permit_id"]) for item in entry.results if item.get("permit_id")}
                entry.completed.update(str(key) for key in outcome.get("compensated_permit_ids", ()) if str(key) in originals)
            elif state != "aborted":
                entry.error_code = "outcome_invalid"
                return 0
        if entry.committed and not _compensate(entry, deadline):
            return 0
        with _LOCK:
            _PENDING.pop(token)
            if entry.gate is not None and not any(item.gate is entry.gate for item in _PENDING.values()):
                entry.gate.unblock(_REASON)
        return 1
    except Exception as error:
        if entry is not None:
            # 异常文本可能包含私有身份，内存诊断只保留有限分类。
            entry.error_code = type(error).__name__
        return 0
    finally:
        with _LOCK:
            if entry is not None:
                _INFLIGHT -= 1
                if token in _PENDING:
                    entry.next_attempt = time.monotonic() + .1
        _RESOLVE_LOCK.release()
