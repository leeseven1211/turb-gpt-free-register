"""Sub2API 远端删除记录与活动关联的事务边界。"""

from __future__ import annotations

import json

from psycopg.errors import LockNotAvailable
from psycopg.rows import dict_row

from core.storage import postgres, records


REMOTE_DELETED = "sub2api_remote_deleted"
REMOTE_DELETED_MESSAGE = "Sub2API 远端目标已删除，已解除关联"


def table():
    return postgres.qualified("sub2api_deleted_targets")


def initialize(cur):
    cur.execute(f"""CREATE TABLE IF NOT EXISTS {table()} (
        credential_id BIGINT NOT NULL, backend TEXT NOT NULL, remote_account_id BIGINT NOT NULL,
        deleted_at TIMESTAMPTZ NOT NULL DEFAULT now(), restored_at TIMESTAMPTZ,
        PRIMARY KEY(credential_id,backend,remote_account_id))""")


def deleted_targets(cur, credential_id, backend):
    if not credential_id:
        return {}
    cur.execute(f"""SELECT remote_account_id,restored_at IS NULL AS unresolved
        FROM {table()} WHERE credential_id=%s AND backend=%s""", (credential_id, backend))
    return {row["remote_account_id"]: row["unresolved"] for row in cur.fetchall()}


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


def mark_jobs_disconnected(cur, job_ids):
    from core.storage import sub2api

    cur.execute(f"""UPDATE {sub2api._table()}
        SET status='disconnected',stage='remote_deleted',error_code=%s,
            error=%s,dispatch_requested=FALSE,updated_at=now()
        WHERE id=ANY(%s)""", (REMOTE_DELETED, REMOTE_DELETED_MESSAGE, job_ids))


def _object(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return dict(value) if isinstance(value, dict) else {}


def _queue_lock(cur, credential_id, backend):
    from core.storage import sub2api

    cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0)) AS acquired",
                (sub2api._table() + str(credential_id) + backend,))
    return bool(cur.fetchone()["acquired"])


def cancelled_replacement_targets(cur, credential_id, backend):
    from core.storage import sub2api

    if not credential_id:
        return set()
    cur.execute(f"""SELECT remote_account_id,target_key FROM {sub2api._table()}
        WHERE credential_id=%s AND backend=%s AND status='cancelled' AND trigger='replacement'""",
                (credential_id, backend))
    return {job_target(row) for row in cur.fetchall()} - {None}


def _association_targets(cur, credential_id, backend, blocked):
    from core.storage import sub2api

    cur.execute(f"""SELECT remote_account_id,target_key FROM {sub2api._table()}
        WHERE credential_id=%s AND backend=%s
        AND status NOT IN ('superseded','disconnected','cancelled',
                           'blocked_archived','blocked_credential_identity','blocked_missing_credential')""",
                (credential_id, backend))
    targets = {job_target(row) for row in cur.fetchall()}
    cur.execute(f"""SELECT data->>'sub2api_account_id' AS remote_account_id
        FROM {postgres.qualified(records.CODEX_CREDENTIALS.name)}
        WHERE id=%s AND data->>'sub2api_backend_identity'=%s""", (credential_id, backend))
    row = cur.fetchone()
    if row:
        targets.add(_target(row["remote_account_id"]))
    credentials = postgres.qualified(records.CODEX_CREDENTIALS.name)
    accounts = postgres.qualified(records.ACCOUNTS.name)
    repairs = postgres.qualified("sub2api_monitor_repairs")
    cur.execute(f"""SELECT r.data FROM {credentials} c
        JOIN {accounts} a ON lower(btrim(a.email))=lower(btrim(c.email))
        JOIN {repairs} r ON r.account_id=a.id AND r.backend=%s
        WHERE c.id=%s AND c.id=(
            SELECT owner.id FROM {credentials} owner
            WHERE lower(btrim(owner.email))=lower(btrim(a.email)) AND NOT owner.archived
            ORDER BY COALESCE(owner.mtime,owner.updated_at) DESC,owner.id DESC LIMIT 1
        )""", (backend, credential_id))
    for row in cur.fetchall():
        repair_targets, _ = sub2api._repair_targets(dict(row["data"] or {}))
        targets.update(repair_targets)
    return sorted(targets - set(blocked) - {None})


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
    repairs = postgres.qualified("sub2api_monitor_repairs")
    content_column = ",c.data->'content' AS content" if include_content else ""
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"""WITH target_refs AS (
            SELECT COALESCE(j.credential_id,legacy.id) AS credential_id,
                   COALESCE(j.remote_account_id,NULLIF(j.target_key,0))::text AS target
            FROM {sub2api._table()} j
            LEFT JOIN {credentials} legacy ON j.credential_id IS NULL AND legacy.filename=j.filename
              AND lower(btrim(legacy.email))=lower(btrim(j.email))
            WHERE j.backend=%s
              AND j.status NOT IN ('superseded','disconnected')
            UNION
            SELECT c.id, c.data->>'sub2api_account_id' FROM {credentials} c
            WHERE c.data->>'sub2api_backend_identity'=%s
            UNION
            SELECT c.id,t.value FROM {repairs} r
            JOIN {accounts} a ON a.id=r.account_id
            JOIN LATERAL (
                SELECT id FROM {credentials} WHERE lower(btrim(email))=lower(btrim(a.email))
                ORDER BY archived,COALESCE(mtime,updated_at) DESC,id DESC LIMIT 1
            ) c ON TRUE
            CROSS JOIN LATERAL jsonb_array_elements_text(CASE
                WHEN jsonb_typeof(r.data->'remote_account_ids')='array' THEN r.data->'remote_account_ids'
                ELSE '[]'::jsonb END) t(value)
            WHERE r.backend=%s AND NOT COALESCE(r.data->'superseded_targets','{{}}') ? t.value
        )
        SELECT c.id AS credential_id,a.id AS account_id,r.target{content_column}
        FROM target_refs r JOIN {credentials} c ON c.id=r.credential_id
        LEFT JOIN {accounts} a ON lower(btrim(c.email))=lower(btrim(a.email))
        WHERE r.target IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM {table()} d WHERE d.credential_id=c.id AND d.backend=%s
              AND d.remote_account_id::text=r.target
        ) ORDER BY c.id,r.target,a.id""", (backend, backend, backend, backend))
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


def disconnect_target(credential_id, backend, remote_account_id, *, generation=None, run_id=None, fence=None):
    """将已经证实删除的原目标收口，并保留其他目标和历史。"""
    from core.storage import sub2api
    from core.storage.operations import store as operation

    credential_id, remote_account_id = _target(credential_id), _target(remote_account_id)
    if not credential_id or not remote_account_id or not str(backend).strip() or (fence and not run_id):
        return False
    sub2api.init()
    operation.init()
    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            return _disconnect(conn, cur, credential_id, backend, remote_account_id, generation, run_id, fence)
    except (LockNotAvailable, PermissionError):
        return False


def _disconnect(conn, cur, credential_id, backend, remote_id, generation, run_id, fence):
    from core.storage import sub2api
    from core.storage.operations import store as operation

    snapshot = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn)
    if not snapshot:
        return False
    email = str(snapshot.get("email") or "").strip().casefold()
    account = records.get_row_by(records.ACCOUNTS, "email", email, lower=True, conn=conn) if email else None
    account_id = account["id"] if account else None
    if account_id:
        cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0)) AS acquired",
                    (sub2api._repair_lock_key(backend, account_id),))
        if not cur.fetchone()["acquired"]:
            return False
    if run_id:
        cur.execute(f"SELECT account_id,status,cancel_requested_at FROM {operation._table('operation_runs')} "
                    "WHERE id=%s FOR UPDATE NOWAIT", (run_id,))
        run = cur.fetchone()
        if (not run or not account_id or run["account_id"] != account_id or run["cancel_requested_at"]
                or run["status"] in {"cancelled", "cancelling", "stopping", "stopped", "terminated"}):
            return False
        if fence:
            operation.fence_execution(cur, run_id, execution_id=fence["execution_id"], lease_token=fence["lease_token"])
    if account_id:
        account = records.get_row(records.ACCOUNTS, account_id, conn=conn, for_update=True)
        if not account or str(account.get("email") or "").strip().casefold() != email:
            return False
        # Run 和租约创建会先锁账号。只读核验不能盖过其间提交的上传或同步。
        cur.execute(f"""SELECT EXISTS (
            SELECT 1 FROM {operation._table('operation_runs')}
            WHERE account_id=%s AND resource_family='openai_interactive'
              AND status=ANY(%s) AND id<>%s
        ) OR EXISTS (
            SELECT 1 FROM {operation._table('account_operation_leases')}
            WHERE account_id=%s AND resource_family='openai_interactive'
              AND expires_at>now() AND run_id<>%s
        ) AS busy""", (account_id, list(sub2api.ACTIVE), run_id or 0, account_id, run_id or 0))
        if cur.fetchone()["busy"]:
            return False
    credential = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn, for_update=True)
    content = (credential or {}).get("content")
    if (not isinstance(content, dict) or not email or str(content.get("email") or "").strip().casefold() != email
            or (generation is not None and sub2api.credential_generation(content) != generation)
            or not _queue_lock(cur, credential_id, backend)):
        return False

    cur.execute(f"""SELECT * FROM {sub2api._table()} WHERE backend=%s
        AND (credential_id=%s OR (credential_id IS NULL AND filename=%s AND lower(btrim(email))=%s))
        ORDER BY id FOR UPDATE NOWAIT""", (backend, credential_id, credential["filename"], email))
    jobs = list(cur.fetchall())
    matching = [row for row in jobs if remote_id in (row["target_key"], row["remote_account_id"])]
    if run_id and not any(row["run_id"] == run_id
                          and row["generation"] == sub2api.credential_generation(content)
                          and row["status"] in sub2api.ACTIVE for row in matching):
        return False

    repair_table = postgres.qualified("sub2api_monitor_repairs")
    repair_data = {}
    if account_id:
        cur.execute(f"SELECT data FROM {repair_table} WHERE backend=%s AND account_id=%s FOR UPDATE NOWAIT",
                    (backend, account_id))
        repair_data = dict((cur.fetchone() or {}).get("data") or {})
    targets, _ = sub2api._repair_targets(repair_data)
    deleted = deleted_targets(cur, credential_id, backend)
    credential_backend = credential.get("sub2api_backend_identity")
    same_credential_target = _target(credential.get("sub2api_account_id")) == remote_id
    credential_matches = same_credential_target and credential_backend == backend
    owned_target = any(row["status"] != "superseded" for row in matching) or remote_id in targets
    extra_value = (account or {}).get("extra_json")
    extra = _object(extra_value)
    extra_backend = extra.get("sub2api_backend_identity")
    same_extra_target = _target(extra.get("sub2api_account_id")) == remote_id
    needs_legacy_proof = (same_credential_target and not credential_backend) or (
        same_extra_target and not extra_backend and not same_credential_target
    )
    legacy_owned = owned_target and needs_legacy_proof and legacy_target_owned(
        cur, credential_id, account_id, backend, remote_id,
    )
    extra_matches = same_extra_target and (
        extra_backend == backend or (not extra_backend and (credential_matches or legacy_owned))
    )
    if not (owned_target or credential_matches or extra_matches or remote_id in deleted):
        return False

    cur.execute(f"""INSERT INTO {table()} (credential_id,backend,remote_account_id)
        VALUES (%s,%s,%s) ON CONFLICT DO NOTHING""", (credential_id, backend, remote_id))
    # 无远端 ID 的旧自动补传也不能借新代际再次泛导入。
    obsolete = [row["id"] for row in jobs if (
        remote_id in (row["target_key"], row["remote_account_id"]) or
        (job_target(row) is None and row["status"] in (*sub2api.ACTIVE, "pending", "blocked_backend"))
    )]
    if obsolete:
        mark_jobs_disconnected(cur, obsolete)
    legacy_ids = [row["id"] for row in matching if row["credential_id"] is None]
    if legacy_ids:
        cur.execute(f"""UPDATE {sub2api._table()} j SET credential_id=%s WHERE j.id=ANY(%s)
            AND NOT EXISTS (
                SELECT 1 FROM {sub2api._table()} current_job
                WHERE current_job.credential_id=%s AND current_job.backend=j.backend
                  AND current_job.target_key=j.target_key
            )""", (credential_id, legacy_ids, credential_id))
    clear_primary = credential_matches or (same_credential_target and not credential_backend and legacy_owned)
    remaining_targets = [value for value in targets if value != remote_id]
    changes = {}
    if not remaining_targets and not (credential_backend and credential_backend != backend):
        adopted = {**deleted, remote_id: True}
        if not _association_targets(cur, credential_id, backend, adopted):
            changes["sub2_sync_error"] = f"{REMOTE_DELETED}: {REMOTE_DELETED_MESSAGE}"
    if clear_primary or changes:
        records.patch_row(
            records.CODEX_CREDENTIALS, credential_id, changes, conn=conn,
            remove_data_keys=("sub2api_account_id", "sub2api_backend_identity") if clear_primary else (),
        )
    if extra_matches:
        extra.pop("sub2api_account_id", None)
        extra.pop("sub2api_backend_identity", None)
        records.patch_row(records.ACCOUNTS, account_id, {
            "extra_json": json.dumps(extra, ensure_ascii=False) if isinstance(extra_value, str) else extra,
        }, conn=conn)
    if account_id:
        removed = set(repair_data.get("disconnected_targets") or [])
        repair_data.update(disconnected_targets=sorted(removed | {remote_id}), remote_account_ids=remaining_targets)
        if not remaining_targets:
            repair_data.update(stage="disconnected", last_code=REMOTE_DELETED,
                               manual_requested=False, run_id=None, task_id=None)
        cur.execute(f"""INSERT INTO {repair_table} (backend,account_id,data)
            VALUES (%s,%s,%s::jsonb) ON CONFLICT(backend,account_id) DO UPDATE
            SET data=EXCLUDED.data,updated_at=now()""", (backend, account_id, json.dumps(repair_data, ensure_ascii=False)))
    return True


def restore_manual_association(conn, *, credential_id, backend, generation, remote_account_id):
    """用手动上传确认的新 ID 恢复关联，上传计数由调用方写入。"""
    from core.storage import sub2api

    credential_id, remote_account_id = _target(credential_id), _target(remote_account_id)
    if not credential_id or not remote_account_id or not backend or not generation:
        return False
    sub2api.init()
    try:
        with conn.transaction(), conn.cursor(row_factory=dict_row) as cur:
            credential = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn, for_update=True)
            content = (credential or {}).get("content")
            if (not isinstance(content, dict) or sub2api.credential_generation(content) != generation
                    or not _queue_lock(cur, credential_id, backend)
                    or remote_account_id in deleted_targets(cur, credential_id, backend)):
                return False
            email = str(content.get("email") or "").strip()
            account = records.get_row_by(records.ACCOUNTS, "email", email, lower=True, conn=conn) if email else None
            # 手动上传只确认关联，启用调度仍应由原补传执行。
            cur.execute(f"""INSERT INTO {sub2api._table()}
                (filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation,
                 status,stage,trigger,dispatch_requested)
                SELECT %s,%s,%s,%s,%s,%s,%s,%s,'linked','linked','manual_upload',FALSE
                WHERE NOT EXISTS (
                    SELECT 1 FROM {sub2api._table()}
                    WHERE backend=%s AND credential_id=%s AND %s IN (target_key,remote_account_id)
                ) ON CONFLICT DO NOTHING""", (
                credential["filename"], backend, remote_account_id, remote_account_id,
                account["id"] if account else None, credential_id, email, generation,
                backend, credential_id, remote_account_id,
            ))
            changes = {"sub2api_account_id": remote_account_id, "sub2api_backend_identity": backend}
            if str(credential.get("sub2_sync_error") or "").startswith(f"{REMOTE_DELETED}:"):
                changes["sub2_sync_error"] = None
            records.patch_row(records.CODEX_CREDENTIALS, credential_id, changes, conn=conn)
            cur.execute(f"UPDATE {table()} SET restored_at=now() "
                        "WHERE credential_id=%s AND backend=%s AND restored_at IS NULL", (credential_id, backend))
            return True
    except LockNotAvailable:
        return False
