"""用本地代际与逐目标关联证明账号级 Sub2API 巡检历史的归属。"""

from collections import defaultdict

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

    table = postgres.qualified(records.CODEX_CREDENTIALS.name)
    scope = "AND c.id=%s" if credential_id is not None else ""
    params = (backend, credential_id) if credential_id is not None else (backend,)
    cur.execute(f"""SELECT j.*,to_jsonb(c) AS credential
        FROM {sub2api._table()} j JOIN {table} c ON c.id=j.credential_id
          OR (j.credential_id IS NULL AND c.filename=j.filename AND lower(btrim(c.email))=lower(btrim(j.email)))
        WHERE j.backend=%s AND (j.status IN ('success','linked','cancelled') OR j.credential_scope IS NOT NULL)
          AND j.status NOT IN ('superseded','disconnected','blocked_archived',
                               'blocked_credential_identity','blocked_missing_credential') {scope}""", params)
    result = set()
    for job in cur.fetchall():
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
    result = {}
    for target in targets:
        if target in exact and direct.get(target) and direct[target] != exact[target]:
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

    credentials = postgres.qualified(records.CODEX_CREDENTIALS.name)
    accounts = postgres.qualified(records.ACCOUNTS.name)
    repairs = postgres.qualified("sub2api_monitor_repairs")
    scope = ""
    params = [backend]
    if credential_id is not None:
        scope = (f"AND lower(btrim(a.email)) = (SELECT lower(btrim(email)) FROM {credentials} WHERE id=%s)")
        params.append(credential_id)
    cur.execute(f"""SELECT c.*,a.id AS owner_account_id,r.data AS repair_data
        FROM {repairs} r JOIN {accounts} a ON a.id=r.account_id
        JOIN {credentials} c ON lower(btrim(c.email))=lower(btrim(a.email))
        WHERE r.backend=%s AND jsonb_typeof(r.data->'remote_account_ids')='array'
          AND r.data->'remote_account_ids' <> '[]'::jsonb {scope}""", params)
    candidates, states, emails = defaultdict(list), {}, {}
    for row in cur.fetchall():
        account_id = row["owner_account_id"]
        candidates[account_id].append(records.merge_row(records.CODEX_CREDENTIALS, row))
        states[account_id] = row["repair_data"]
        emails[account_id] = normalized_email(row["email"])
    if not candidates:
        return []
    rows = [row for group in candidates.values() for row in group]
    source_ids = {source.get("credential_id") for state in states.values()
                  if isinstance(source := state.get("source_credential"), dict)} - {None}
    cur.execute(f"""SELECT credential_id,filename,email,backend,status,target_key,remote_account_id,generation,credential_scope
        FROM {sub2api._table()} WHERE backend=%s AND
          (credential_id=ANY(%s) OR (credential_id IS NULL AND filename=ANY(%s)))""",
                (backend, list(source_ids | {row["id"] for row in rows}), [row["filename"] for row in rows]))
    jobs = defaultdict(list)
    for job in cur.fetchall():
        jobs[normalized_email(job["email"])].append(job)
    return [(owner, target) for account_id in candidates
            for target, owner in repair_owners(backend, states[account_id], candidates[account_id],
                                              jobs[emails[account_id]], allow_legacy=allow_legacy).items()
            if credential_id is None or owner == credential_id]



def locked_credentials(cur, credential_ids):
    """在补传账本事务内固定原凭证，繁忙时留给后续轮次读取。"""
    table = postgres.qualified(records.CODEX_CREDENTIALS.name)
    cur.execute(f"SELECT * FROM {table} WHERE id=ANY(%s) ORDER BY id FOR SHARE SKIP LOCKED", (list(credential_ids),))
    return {row["id"]: records.merge_row(records.CODEX_CREDENTIALS, row) for row in cur.fetchall()}


def verified_monitor_targets(cur, credential_id, backend):
    refs = verified_job_refs(cur, backend, credential_id=credential_id)
    refs.update(association_refs(cur, backend, credential_id=credential_id, allow_legacy=True))
    return {target for _, target in refs}


def monitor_associated_targets(credential_id, backend):
    """OAuth 完成后重新核对凭证身份和巡检目标，保留有证明的旧格式行。"""
    from psycopg.rows import dict_row

    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        return verified_monitor_targets(cur, credential_id, backend)
