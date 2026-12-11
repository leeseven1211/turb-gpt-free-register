"""原结算域内逐项处理清理队列。"""
from __future__ import annotations

from core.storage.operations.settlement_identity import _protocol, _verify_domain_identity
from core.storage.operations.settlement_cleanup_queue import _claim_cleanup, _cleanup_identity, _cleanup_read, _complete_cleanup, cleanup_diagnostics
from core.storage.operations.settlement_resource_cleanup import _execute_cleanup


def run_cleanup_once(*, domain, deadline=None, permit_id=None, execution_id=None):
    _verify_domain_identity(domain)
    protocol = _protocol()
    with _cleanup_read():
        diagnostics = cleanup_diagnostics(domain=domain, deadline=deadline,
                                          permit_id=permit_id, execution_id=execution_id)
    try:
        job = _claim_cleanup(domain=domain, deadline=deadline, permit_id=permit_id, execution_id=execution_id)
    except protocol.CleanupDiagnosticReadUnavailable as exc:
        if not diagnostics:
            raise
        # The diagnostic SELECT does not see every unfinished action. Preserve
        # its observations without reporting a completed scan to the caller.
        raise protocol.CleanupDiagnosticReadUnavailable(diagnostics=diagnostics) from exc
    if job is None:
        if not diagnostics:
            return None
        selected = max(diagnostics, key=lambda row: (bool(row['blocks_permit']), bool(row['blocked'])))
        return {**selected, 'diagnostics': [row for row in diagnostics if row is not selected]}
    # A blocked action never becomes claimable, but must not starve unrelated
    # due actions. Return its diagnostic alongside this one action's progress.
    remaining = [row for row in diagnostics if int(row['cleanup_id']) != int(job['id'])]
    def with_diagnostics(value):
        return {**value, 'diagnostics': remaining} if remaining else value
    try:
        outcome = _execute_cleanup(job, domain=domain, deadline=deadline)
        disposition = outcome.get('state', 'done') if isinstance(outcome, dict) else outcome or 'done'
        detail = outcome if isinstance(outcome, dict) else {}
    except Exception as exc:
        code, blocked = protocol.classify_cleanup_failure(exc)
        delay = min(5.0, 0.1 * 2 ** min(int(job.get('attempts') or 1), 6))
        state = 'reconciliation_required' if blocked else 'pending'
        if not _complete_cleanup(job, domain=domain, error_code=code, deadline=deadline,
                                 disposition=state, detail={'retry_blocked': blocked},
                                 retry_after_seconds=delay):
            return with_diagnostics({'cleanup_id': int(job['id']), 'state': 'claim_lost'})
        return with_diagnostics({'cleanup_id': int(job['id']), 'state': state, 'error_code': code,
                'blocked': blocked, 'retry_after_seconds': delay,
                'attempts': int(job.get('attempts') or 1),
                'blocks_permit': bool(job.get('blocks_permit', True)),
                'identity': _cleanup_identity(job)})
    if not _complete_cleanup(job, domain=domain, deadline=deadline, disposition=disposition, detail=detail):
        return with_diagnostics({'cleanup_id': int(job['id']), 'state': 'claim_lost'})
    return with_diagnostics({'cleanup_id': int(job['id']), 'state': disposition})
