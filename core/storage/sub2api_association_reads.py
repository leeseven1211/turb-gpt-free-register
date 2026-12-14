"""Sub2API 的本地目标关联、删除历史与同步准入查询。"""

from __future__ import annotations

import json
from sqlalchemy import or_, select
from core.storage.orm.domain_commands import all_rows, equal
from core.storage.orm.integration_entities import Sub2apiJob as Job, Sub2apiDisconnection as Deleted


from psycopg.rows import dict_row

from core.storage import postgres, records
from core.storage.sub2api_repair_ownership import association_refs, verified_job_refs


def table():
    return postgres.qualified("sub2api_deleted_targets")


def deleted_targets(cur, credential_id, backend):
    if not credential_id:
        return {}
    rows = all_rows(cur.connection, select(Deleted.remote_account_id, Deleted.restored_at.is_(None).label("unresolved"))
                    .where(equal(Deleted.credential_id, credential_id), equal(Deleted.backend, backend)))
    return {row["remote_account_id"]: row["unresolved"] for row in rows}


def _target(value):
    try:
        number = int(str(value))
    except (ValueError, TypeError):
        return None
    return number if 0 < number < 2**63 else None


def job_target(row):
    return _target(row["remote_account_id"]) or _target(row["target_key"])


def deleted_job_sql(alias):
    # 目标为 0 的泛导入在有删除历史时也失效。
    return (f"EXISTS (SELECT 1 FROM {table()} d WHERE d.credential_id={alias}.credential_id "
            f"AND d.backend={alias}.backend AND (d.remote_account_id IN "
            f"({alias}.remote_account_id,{alias}.target_key) OR "
            f"({alias}.remote_account_id IS NULL AND {alias}.target_key=0)))")


def job_is_deleted(row, deleted):
    return bool(deleted) and (job_target(row) is None or
                              row["remote_account_id"] in deleted or row["target_key"] in deleted)


def cancelled_replacement_targets(cur, credential_id, backend):
    from core.storage import sub2api

    if not credential_id:
        return set()
    rows = all_rows(cur.connection, select(Job.remote_account_id, Job.target_key).where(
        equal(Job.credential_id, credential_id), equal(Job.backend, backend), Job.status == "cancelled", Job.trigger == "replacement"))
    return {job_target(row) for row in rows} - {None}


def _association_targets(cur, credential_id, backend, blocked):
    if not credential_id:
        return []
    refs = verified_job_refs(cur, backend, credential_id=credential_id)
    refs.update(association_refs(cur, backend, credential_id=credential_id))
    return sorted({target for _, target in refs} - set(blocked))


def association_policy(credential_id: int, backend: str, *, conn=None) -> dict:
    """返回待人工恢复的删除事实和仍可同步的指定目标。"""
    from core.storage import sub2api

    sub2api.init()

    def read(cur):
        deleted = deleted_targets(cur, credential_id, backend)
        cancelled = cancelled_replacement_targets(cur, credential_id, backend)
        unresolved_deletion = any(deleted.values())
        policy = {"disconnected": unresolved_deletion or bool(cancelled),
                  "remote_account_ids": _association_targets(cur, credential_id, backend, set(deleted) | cancelled)}
        if cancelled and not unresolved_deletion:
            policy["reason_code"] = "sub2api_sync_cancelled"
        return policy

    if conn is not None:
        with conn.cursor(row_factory=dict_row) as cur:
            return read(cur)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        return read(cur)


def automatic_confirmation_allowed(cur, credential_id, backend, remote_id, *, replacement=False):
    blocked = set(deleted_targets(cur, credential_id, backend))
    blocked.update(cancelled_replacement_targets(cur, credential_id, backend))
    if remote_id in blocked:
        return False
    return not blocked or replacement or remote_id in _association_targets(cur, credential_id, backend, blocked)


def list_association_targets(backend: str, *, include_content: bool = False) -> list[dict]:
    """按稳定本地凭证引用返回本后端待进行只读存在性核验的目标。"""
    from core.storage import sub2api

    sub2api.init()
    credentials = postgres.qualified(records.CODEX_CREDENTIALS.name)
    accounts = postgres.qualified(records.ACCOUNTS.name)
    content_column = ",c.data->'content' AS content" if include_content else ""
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        refs = verified_job_refs(cur, backend, include_cancelled=True)
        refs.update(association_refs(cur, backend))
        cur.execute(f"""SELECT c.id AS credential_id,a.id AS account_id,r.target{content_column}
        FROM jsonb_to_recordset(%s::jsonb) r(credential_id bigint,target bigint)
        JOIN {credentials} c ON c.id=r.credential_id
        LEFT JOIN {accounts} a ON lower(btrim(c.email))=lower(btrim(a.email))
        WHERE NOT EXISTS (
            SELECT 1 FROM {table()} d WHERE d.credential_id=c.id AND d.backend=%s
              AND d.remote_account_id=r.target
        ) ORDER BY c.id,r.target,a.id""", (json.dumps([
            {"credential_id": credential_id, "target": target} for credential_id, target in refs
        ]), backend))
        result = []
        for row in cur.fetchall():
            target = _target(row["target"])
            if target is None:
                continue
            association = {"credential_id": row["credential_id"], "account_id": row["account_id"],
                           "remote_account_id": target}
            if include_content:
                content = row["content"]
                if not isinstance(content, dict):
                    continue
                association.update(generation=sub2api.credential_generation(content), content=content)
            result.append(association)
        return result


def legacy_target_owned(cur, credential_id, account_id, backend, remote_id):
    """调用方确认本后端拥有旧目标后，检查同账号是否还有其他后端归属证据。"""
    from core.storage import sub2api

    credentials = postgres.qualified(records.CODEX_CREDENTIALS.name)
    repairs = postgres.qualified("sub2api_monitor_repairs")
    cur.execute(f"""WITH credential_owners AS (
        SELECT candidate.id, candidate.filename, candidate.email, candidate.data
        FROM {credentials} source
        JOIN {credentials} candidate ON lower(btrim(candidate.email))=lower(btrim(source.email))
        WHERE source.id=%s
    )
    SELECT EXISTS (
        SELECT 1 FROM {sub2api._table()} j
        WHERE j.backend<>%s AND %s IN (j.target_key,j.remote_account_id)
          AND j.status NOT IN ('superseded','disconnected')
          AND (j.credential_id=%s OR j.account_id=%s OR EXISTS (
              SELECT 1 FROM credential_owners owner WHERE owner.id=j.credential_id
                  OR (j.credential_id IS NULL AND owner.filename=j.filename
                      AND lower(btrim(owner.email))=lower(btrim(j.email)))
          ))
    ) OR EXISTS (
        SELECT 1 FROM credential_owners
        WHERE NULLIF(data->>'sub2api_backend_identity','')<>%s AND data->>'sub2api_account_id'=%s
    ) OR EXISTS (
        SELECT 1 FROM {repairs} r
        CROSS JOIN LATERAL jsonb_array_elements_text(CASE
            WHEN jsonb_typeof(r.data->'remote_account_ids')='array' THEN r.data->'remote_account_ids'
            ELSE '[]'::jsonb END) AS t(value)
        WHERE r.backend<>%s AND r.account_id=%s AND t.value=%s
    ) AS ambiguous""", (
        credential_id, backend, remote_id, credential_id, account_id,
        backend, str(remote_id), backend, account_id, str(remote_id),
    ))
    return not cur.fetchone()["ambiguous"]
