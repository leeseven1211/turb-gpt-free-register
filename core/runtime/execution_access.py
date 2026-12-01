"""Execution-role boundary; entrypoints install managed context explicitly.

Unmanaged CLI compatibility is explicit here. Managed Web always persists requests
without creating execution carriers; managed workers require owner and admission.
"""
from __future__ import annotations


def _context():
    from core.runtime.process import get_runtime_context
    return get_runtime_context()


def _standalone_allowed() -> bool:
    from core.runtime.standalone import execution_allowed
    return execution_allowed()


def component_start_allowed() -> bool:
    context = _context()
    if context is None:
        return _standalone_allowed()
    return bool(context.executes)


def execution_allowed() -> bool:
    context = _context()
    if context is None:
        return _standalone_allowed()
    if not context.executes:
        return False
    from core.runtime.process import execution_admitted
    return bool(execution_admitted())


def scoped_claim_allowed(execution=None) -> bool:
    """有范围限制时允许筛选候选，启动已领取的回调还须复核其许可范围。"""
    if execution_allowed():
        return True
    context = _context()
    if context is None or not context.executes or context.admission.reasons() != ("settlement_scope",):
        return False
    from core.runtime.process import scoped_claim_admitted
    if not scoped_claim_admitted():
        return False
    if execution is None:
        return True
    from core.operations.settlement import claim_scope_may_match
    return claim_scope_may_match(execution.execution_key, getattr(execution, "admission_scopes", ()),
                                 claimed=execution.claimed_run)


def execution_owner_valid() -> bool:
    """Existing work may settle during drain while the same owner is valid."""
    context = _context()
    if context is None:
        return _standalone_allowed()
    if not context.executes:
        return False
    from core.runtime.process import execution_owner_valid as owner_valid
    return bool(owner_valid())


def execution_support_allowed() -> bool:
    """Keep resources for active work available while managed claims drain."""
    context = _context()
    if context is None:
        return _standalone_allowed()
    if execution_allowed():
        return True
    reasons = set(context.admission.reasons())
    return ("draining" in reasons
            and not reasons.intersection({"startup", "startup_failed", "owner_lost"})
            and execution_owner_valid())


def settlement_cleanup_allowed() -> bool:
    """允许仍持有执行权的进程处理已有资源的结算队列。"""
    context = _context()
    if context is None:
        return _standalone_allowed()
    if not context.executes:
        return False
    if execution_allowed():
        return True
    cleanup_reasons = {"settlement", "settlement_scope", "draining"}
    reasons = set(context.admission.reasons())
    return (bool(reasons) and reasons <= cleanup_reasons
            and execution_owner_valid()
            and set(context.admission.reasons()) <= cleanup_reasons)


def require_execution_component() -> None:
    if not component_start_allowed():
        raise RuntimeError('web_execution_forbidden')
