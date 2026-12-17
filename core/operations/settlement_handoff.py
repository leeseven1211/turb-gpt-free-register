"""在本地精确责任中核实句柄与回调已不可逆移交。"""
from collections.abc import Mapping


def cleanup_handoff_ready(owner, ticket):
    """Prove local ownership transfer for this exact persisted obligation."""
    if not isinstance(ticket, Mapping):
        return False
    identity = owner.SimpleNamespace(permit_id=ticket.get("permit_id", ""),
                               execution_id=ticket.get("execution_id", ""),
                               settlement_domain=owner.SimpleNamespace(domain_id=ticket.get("domain_id", "")))
    with owner._LOCK:
        item = owner._find(identity)
        if item is None or not owner._has_authority(item) or not item.callback_exited or item.callback_active:
            return False
        if ticket.get("ticket_id") and ticket.get("ticket_id") != item.ticket.get("ticket_id"):
            return False
        return (all(owner._lease_confirmed(lease) for lease, _ in item._leases)
                and all(not cleanup.blocking or owner._cleanup_confirmed(cleanup) for cleanup in item._cleanups))


def superseded_handoff_ready(owner, origin):
    """Prove actors stopped while leaving final-token authority to storage."""
    if not isinstance(origin, Mapping):
        return False
    identity = owner.SimpleNamespace(
        permit_id=origin.get("permit_id", ""), execution_id=origin.get("execution_id", ""),
        settlement_domain=owner.SimpleNamespace(domain_id=origin.get("domain_id", "")))
    with owner._LOCK:
        item = owner._find(identity)
        if item is None or item.intent is None or not item.callback_exited or item.callback_active:
            return False
        if origin.get("ticket_id") != item.ticket.get("ticket_id"):
            return False
        for key in ("run_uuid", "run_id", "task_id", "domain_id"):
            if key in item.intent.origin and origin.get(key) != item.intent.origin[key]:
                return False
        if origin.get("transition_id", item.intent.transition_id) != item.intent.transition_id:
            return False
        if origin.get("request_digest", item.intent.request_digest) != item.intent.request_digest:
            return False
        return all(not cleanup.blocking or owner._cleanup_confirmed(cleanup) for cleanup in item._cleanups)
