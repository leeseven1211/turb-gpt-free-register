"""巡检仅在所有待处理目标归属同一凭证时进入账号级修复流程。"""

from dataclasses import replace

from core.codex.credential_identity import compare_credential_identities
from core.integrations.sub2api.client import _remote_identity
from core.storage import sub2api
from core.storage.sub2api_repair_ownership import credential_identity, direct_owners, normalized_email, repair_owners


def _remote_identities(remote, email):
    identities = {}
    for row in remote:
        if not str(row.get("id") or "").isdigit():
            continue
        credentials = row.get("credentials")
        credentials = credentials if isinstance(credentials, dict) else {}
        target = int(row["id"])
        try:
            identity = _remote_identity({**row, "credentials": credentials})
            if not identity.workspace_id and not identity.email:
                identity = replace(identity, email=normalized_email(email))
            identities[target] = identity
        except ValueError:
            identities[target] = None
    return identities


def select_credential(backend, email, credentials, jobs, repair, targets, remote):
    """优先复用本地证明，新的目标按现有扫描响应核实身份。"""
    remote_identities = _remote_identities(remote, email)
    known = repair_owners(backend, repair, credentials, jobs, allow_legacy=True)
    direct = direct_owners(backend, credentials, jobs)
    historical, _ = sub2api._repair_targets(repair)
    available = {row["id"]: row for row in credentials if not row.get("archived")}
    identities = {row_id: credential_identity(row) for row_id, row in available.items()}
    selected = set()
    for target in targets:
        remote_identity = remote_identities.get(target)
        if target in remote_identities and remote_identity is None:
            return None
        if target in historical and target not in known and isinstance(repair.get("source_credential"), dict):
            return None
        candidates = {known[target]} if target in known else direct.get(target)
        if candidates:
            if len(candidates) != 1:
                return None
            candidate = next(iter(candidates))
            identity = identities.get(candidate)
            if not identity or (remote_identity and compare_credential_identities(identity, remote_identity) == "different"):
                return None
        elif remote_identity and remote_identity.workspace_id:
            matches = {row_id for row_id, identity in identities.items()
                       if identity and compare_credential_identities(identity, remote_identity) == "same"}
            if len(matches) != 1:
                return None
            candidate = next(iter(matches))
        else:
            return None
        selected.add(candidate)
    if len(selected) == 1:
        return available[next(iter(selected))]
    return None
