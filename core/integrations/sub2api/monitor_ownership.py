"""巡检仅在所有待处理目标归属同一凭证时进入账号级修复流程。"""

from dataclasses import replace

from core.codex.credential_identity import compare_credential_identities, parse_credential_identity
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


def _complete(identity):
    return bool(identity and identity.email and identity.workspace_id and identity.user_id)


def _legacy_candidate(backend, email, target, identities, jobs, repair, remote_identity, candidates):
    """只用完整身份消解旧无绑定歧义，后续以同一来源快照接续。"""
    related = [row for row in jobs if row.get("backend") == backend
               and (row.get("remote_account_id") or row.get("target_key")) == target
               and normalized_email(row.get("email")) == normalized_email(email)]
    if not related or any(row.get("status") in {
        "cancelled", "disconnected", "superseded", "blocked_credential_identity",
    } for row in related):
        return None
    snapshot = repair.get("source_credential")
    if isinstance(snapshot, dict):
        captured, _ = sub2api.repair_targets({**repair, "remote_account_ids": snapshot.get("targets") or []})
        try:
            identity = parse_credential_identity(snapshot)
        except ValueError:
            return None
        if target not in captured or not _complete(identity):
            return None
    else:
        if not candidates or any(row.get("credential_scope") is not None for row in related):
            return None
        identity = remote_identity
    if not _complete(identity) or identity.email != normalized_email(email) or (remote_identity is not None and (
        not _complete(remote_identity) or compare_credential_identities(identity, remote_identity) != "same"
    )):
        return None
    matches = {row_id for row_id, current in identities.items()
               if _complete(current) and compare_credential_identities(current, identity) == "same"}
    if len(matches) != 1:
        return None
    candidate = next(iter(matches))
    if isinstance(snapshot, dict) and snapshot.get("credential_id") != candidate:
        return None
    scope = {"email": identity.email, "account_id": identity.workspace_id, "user_id": identity.user_id}
    if any(row.get("credential_scope") is not None and row["credential_scope"] != scope for row in related):
        return None
    return candidate


def select_credential(backend, email, credentials, jobs, repair, targets, remote):
    """优先复用本地证明，新的目标按现有扫描响应核实身份。"""
    remote_identities = _remote_identities(remote, email)
    known = repair_owners(backend, repair, credentials, jobs, allow_legacy=True)
    direct = direct_owners(backend, credentials, jobs)
    historical, _ = sub2api.repair_targets(repair)
    available = {row["id"]: row for row in credentials if not row.get("archived")}
    identities = {row_id: credential_identity(row) for row_id, row in available.items()}
    snapshot = repair.get("source_credential")
    try:
        snapshot_identity = parse_credential_identity(snapshot) if isinstance(snapshot, dict) else None
    except ValueError:
        snapshot_identity = None
    selected = set()
    for target in targets:
        remote_identity = remote_identities.get(target)
        if target in remote_identities and remote_identity is None:
            return None
        candidates = {known[target]} if target in known else direct.get(target)
        candidate = next(iter(candidates)) if candidates and len(candidates) == 1 else None
        identity = identities.get(candidate)
        conflicting = bool(candidates and (len(candidates) != 1 or not identity or (
            remote_identity and compare_credential_identities(identity, remote_identity) == "different"
        )))
        snapshot_conflict = _complete(snapshot_identity) and identity and (
            compare_credential_identities(identity, snapshot_identity) != "same"
        )
        blocked_snapshot = target in historical and isinstance(snapshot, dict) and (target not in known or snapshot_conflict)
        legacy_conflict = bool(direct.get(target) and direct[target] != {candidate})
        if conflicting or blocked_snapshot or legacy_conflict:
            candidate = _legacy_candidate(backend, email, target, identities, jobs, repair, remote_identity, candidates)
            if candidate is None:
                return None
        elif candidates:
            pass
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
