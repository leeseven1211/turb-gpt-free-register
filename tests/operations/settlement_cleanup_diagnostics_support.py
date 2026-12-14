"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations
import hashlib
import json
from core.operations.settlement_contracts import SettlementDomain


def domain_for(name="cleanup_diag"):
    parts = ["postgresql://unit.invalid/not-contacted", name, name]
    digest = hashlib.sha256(json.dumps(parts, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
    return SettlementDomain(*parts, digest)


def job_for(domain, *, attempts=1):
    return dict(id=17, receipt_id=23, domain_id=domain.domain_id, run_id=29,
                run_uuid="original-run", execution_id="original-execution",
                permit_id="original-permit", action_kind="resource_release",
                resource_identity="original-resource", payload={}, blocks_permit=True,
                state="claimed", claim_token="exact-claim", attempts=attempts)


class _Admission:
    def __init__(self):
        self.blocked = set()
    def block(self, reason):
        self.blocked.add(reason)
    def unblock(self, reason):
        self.blocked.discard(reason)
    def reasons(self):
        return set(self.blocked)
