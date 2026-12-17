"""用本地代际与逐目标关联证明账号级 Sub2API 巡检历史的归属。"""

from collections import defaultdict
from sqlalchemy import any_, func, or_, select
from core.storage.orm.domain_commands import all_rows, columns, equal
from core.storage.orm.domain_entities import Sub2apiRepair as Repair
from core.storage.orm.integration_entities import Sub2apiJob as Job
from core.storage.orm.record_entities import AccountIdentity as Account, MODELS

Credential = MODELS['codex_credentials']


from core.storage import postgres, records


def normalized_email(value):
    return str(value or "").strip().casefold()


def credential_identity(credential):
    from core.codex.credential_identity import parse_credential_identity

    content = credential.get("content")
    email = normalized_email(credential.get("email"))
    if not isinstance(content, dict) or not email:
        return None
    try:
        identity = parse_credential_identity(content, fallback_email=email)
    except ValueError:
        return None
    saved_workspace = str(credential.get("account_id") or "").strip()
    if identity.email != email or (saved_workspace and saved_workspace != identity.workspace_id):
        return None
    return identity


def credential_scope(credential):
    identity = credential_identity(credential)
    return {"email": identity.email, "account_id": identity.workspace_id, "user_id": identity.user_id} if identity else None


def job_binding_matches(job, credential):
    """验证已绑定目标身份；旧格式只接受原凭证正文代际。"""
    from core.storage import sub2api

    if not credential or normalized_email(job["email"]) != normalized_email(credential.get("email")):
        return False
    scope = credential_scope(credential)
    if not scope:
        return False
    saved = job.get("credential_scope")
    if saved is not None and saved != scope:
        return False
    return bool(saved and saved.get("account_id") and saved.get("user_id")) or (
        sub2api.credential_generation(credential["content"]) == job["generation"]
    )


def queue_binding_matches(job, credential, allowed_targets):
    """仅在入队已核实目标权限时接续同凭据行的旧无身份绑定记录。"""
    from core.storage.sub2api_associations import job_target

    if not credential or job.get("credential_id") not in (None, credential["id"]):
        return False
    if job_binding_matches(job, credential):
        return True
    scope = credential_scope(credential)
    return bool(
        job.get("credential_id") == credential["id"] and job.get("credential_scope") is None
        and scope and scope.get("account_id") and scope.get("user_id")
        and normalized_email(job.get("email")) == scope["email"]
        and job_target(job) in allowed_targets
    )


def direct_owners(backend, credentials, jobs):
    """用已确认的远端关联证明逐目标归属。"""
    from core.storage.sub2api_associations import job_target

    owners = defaultdict(set)
    by_id = {row["id"]: row for row in credentials}
    by_filename = {row["filename"]: row for row in credentials}
    for job in jobs:
        target = job_target(job)
        if not target or job["status"] not in {"success", "linked"} or job["backend"] != backend:
            continue
        credential_id = job.get("credential_id")
        row = by_id.get(credential_id) if credential_id else by_filename.get(job["filename"])
        if job_binding_matches(job, row):
            owners[target].add(row["id"])
    return owners


def verified_job_refs(cur, backend, *, credential_id=None, include_cancelled=False):
    """凭证级读和巡检候选用相同的绑定校验，不通过裸主目标 ID 继承。"""
    from core.storage import sub2api
    from core.storage.sub2api_associations import job_target

    join = or_(Credential.id == Job.credential_id, Job.credential_id.is_(None) & (Credential.filename == Job.filename) &
        (func.lower(func.btrim(Credential.email)) == func.lower(func.btrim(Job.email))))
    statement = select(*columns(Job), func.to_jsonb(Credential.__table__.table_valued()).label("credential")).join(Credential, join).where(
        equal(Job.backend, backend), or_(Job.status.in_(("success", "linked", "cancelled")), Job.credential_scope.is_not(None)),
        Job.status.not_in(("superseded", "disconnected", "blocked_archived", "blocked_credential_identity", "blocked_missing_credential")))
    if credential_id is not None:
        statement = statement.where(equal(Credential.id, credential_id))
    jobs = all_rows(cur.connection, statement)
    result = set()
    for job in jobs:
        if job["status"] == "cancelled" and (not include_cancelled or not job.get("credential_scope")):
            continue
        target = job_target(job)
        row = records.merge_row(records.CODEX_CREDENTIALS, job["credential"])
        if target and job_binding_matches(job, row):
            result.add((row["id"], target))
    return result


def source_credential(credential, targets):
    from core.storage import sub2api

    scope = credential_scope(credential)
    return {**scope, "credential_id": credential["id"], "targets": list(targets),
            "generation": sub2api.credential_generation(credential["content"])} if scope else None


def _snapshot_owners(snapshot, identities, jobs, targets, generations):
    source_id = snapshot.get("credential_id")
    matches = {row_id for row_id, identity in identities.items() if identity and (
        identity.email == snapshot.get("email") and identity.workspace_id == snapshot.get("account_id")
        and identity.user_id == snapshot.get("user_id")
        and (identity.workspace_id or row_id == source_id)
        and ((identity.workspace_id and identity.user_id)
             or (snapshot.get("generation") and snapshot["generation"] == generations.get(row_id)))
    )}
    if source_id in matches:
        return {target: {source_id} for target in targets}
    if source_id in identities or len(matches) != 1:
        return {}
    # 换行只恢复未取消的同身份来源，已断联目标由 _repair_targets 排除。
    from core.storage.sub2api_associations import job_target

    cancelled = {job_target(job) for job in jobs if job.get("credential_id") == source_id
                 and job["status"] in {"cancelled", "disconnected"}}
    return {target: matches for target in targets if target not in cancelled}


def repair_owners(backend, repair, credentials, jobs, *, allow_legacy=False):
    """逐目标读取直接回执或已记录归属，旧代际仅可作为单目标来源。"""
    from core.storage import sub2api

    targets, _ = sub2api._repair_targets(repair)
    if not targets:
        return {}
    identities = {row["id"]: credential_identity(row) for row in credentials}
    snapshot = repair.get("source_credential")
    exact = {}
    if isinstance(snapshot, dict):
        captured, _ = sub2api._repair_targets({**repair, "remote_account_ids": snapshot.get("targets") or []})
        generations = {row["id"]: sub2api.credential_generation(row["content"])
                       for row in credentials if isinstance(row.get("content"), dict)}
        exact = _snapshot_owners(snapshot, identities, jobs, set(targets).intersection(captured), generations)
        # 同名重新保存后旧行 ID 不能证明之前的目标仍归当前身份。
        source_id = snapshot.get("credential_id")
        if source_id in identities and not any(source_id in owners for owners in exact.values()):
            identity = identities[source_id]
            if not identity or identity.workspace_id != snapshot.get("account_id") or identity.user_id != snapshot.get("user_id"):
                credentials = [row for row in credentials if row["id"] != source_id]
    direct = direct_owners(backend, credentials, jobs)
    generation = repair.get("source_generation") or repair.get("last_sync_generation")
    legacy = set()
    if not isinstance(snapshot, dict) and len(targets) == 1 and generation:
        legacy = {row["id"] for row in credentials if identities[row["id"]]
                  and sub2api.credential_generation(row["content"]) == generation}
    from core.storage.sub2api_associations import job_target
    result = {}
    for target in targets:
        if target in exact and direct.get(target) and direct[target] != exact[target]:
            # 完整来源快照只消解旧的无 scope 双重归属；任何已保存的其他 scope 都是新冲突。
            owner = next(iter(exact[target]))
            if not isinstance(snapshot, dict) or snapshot.get("credential_id") != owner:
                continue
            owner_scope = credential_scope(next((row for row in credentials if row["id"] == owner), {}))
            if not owner_scope or not all(owner_scope.get(key) for key in ("email", "account_id", "user_id")):
                continue
            related = [row for row in jobs
                       if row.get("backend") == backend and job_target(row) == target]
            if (any(row.get("status") in {
                        "cancelled", "disconnected", "superseded", "blocked_archived",
                        "blocked_credential_identity", "blocked_missing_credential",
                    } for row in related)
                    or any(row.get("credential_scope") is not None and row.get("credential_scope") != owner_scope
                           for row in related)):
                continue
            result[target] = owner
            continue
        candidates = exact.get(target) or direct.get(target) or legacy
        if len(candidates) == 1:
            owner = next(iter(candidates))
            if identities[owner] and (identities[owner].workspace_id or allow_legacy):
                result[target] = owner
    return result


def association_refs(cur, backend, *, credential_id=None, allow_legacy=False):
    """集合读取巡检历史归属，只有内部身份校验读取凭证正文。"""
    from core.storage import sub2api

    statement = select(*columns(Credential), Account.id.label("owner_account_id"), Repair.data.label("repair_data")).select_from(Repair).join(
        Account, Account.id == Repair.account_id).join(Credential, func.lower(func.btrim(Credential.email)) == func.lower(func.btrim(Account.email))).where(
        equal(Repair.backend, backend), func.jsonb_typeof(Repair.data["remote_account_ids"]) == "array", Repair.data["remote_account_ids"] != [])
    if credential_id is not None:
        origin = select(func.lower(func.btrim(Credential.email))).where(equal(Credential.id, credential_id)).correlate(None).scalar_subquery()
        statement = statement.where(func.lower(func.btrim(Account.email)) == origin)
    candidates_rows = all_rows(cur.connection, statement)
    candidates, states, emails = defaultdict(list), {}, {}
    for row in candidates_rows:
        account_id = row["owner_account_id"]
        candidates[account_id].append(records.merge_row(records.CODEX_CREDENTIALS, row))
        states[account_id] = row["repair_data"]
        emails[account_id] = normalized_email(row["email"])
    if not candidates:
        return []
    rows = [row for group in candidates.values() for row in group]
    source_ids = {source.get("credential_id") for state in states.values()
                  if isinstance(source := state.get("source_credential"), dict)} - {None}
    fields = ("credential_id", "filename", "email", "backend", "status", "target_key", "remote_account_id", "generation", "credential_scope")
    job_rows = all_rows(cur.connection, select(*(getattr(Job, name) for name in fields)).where(equal(Job.backend, backend),
        or_(Job.credential_id == any_(list(source_ids | {row["id"] for row in rows})),
            Job.credential_id.is_(None) & (Job.filename == any_([row["filename"] for row in rows])))))
    jobs = defaultdict(list)
    for job in job_rows:
        jobs[normalized_email(job["email"])].append(job)
    return [(owner, target) for account_id in candidates
            for target, owner in repair_owners(backend, states[account_id], candidates[account_id],
                                              jobs[emails[account_id]], allow_legacy=allow_legacy).items()
            if credential_id is None or owner == credential_id]



def locked_credentials(cur, credential_ids):
    """在补传账本事务内固定原凭证，繁忙时留给后续轮次读取。"""
    rows = all_rows(cur.connection, select(*columns(Credential))
        .where(Credential.id == any_(list(credential_ids))).order_by(Credential.id)
        .with_for_update(read=True, skip_locked=True))
    return {row["id"]: records.merge_row(records.CODEX_CREDENTIALS, row) for row in rows}


def verified_monitor_targets(cur, credential_id, backend):
    refs = verified_job_refs(cur, backend, credential_id=credential_id)
    refs.update(association_refs(cur, backend, credential_id=credential_id, allow_legacy=True))
    return {target for _, target in refs}


def monitor_associated_targets(credential_id, backend):
    """OAuth 完成后重新核对凭证身份和巡检目标，保留有证明的旧格式行。"""
    from psycopg.rows import dict_row

    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        return verified_monitor_targets(cur, credential_id, backend)
