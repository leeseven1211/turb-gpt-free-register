"""重试资格用的任务根记录及注册账号关联。"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Mapping

from core.storage.orm.array_predicates import array_member
from core.storage import postgres as postgres_store, records as record_store
from core.storage.accounts.repository import _decorate_account
from core.storage.task_query_context import readonly_task_query
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm

_RETRY_ACCOUNT_PROJECTION: ContextVar[bool] = ContextVar("_RETRY_ACCOUNT_PROJECTION", default=False)
_RETRY_ROOT_JOBS: ContextVar[Mapping[int, dict] | None] = ContextVar("_RETRY_ROOT_JOBS", default=None)


@contextmanager
def retry_account_projection(*, roots_by_id: Mapping[int, dict] | None = None):
    """在列表重试投影期间启用极窄账号读取并复用预取根任务，保持 get_accounts_for_jobs 外部签名不变。"""
    token = _RETRY_ACCOUNT_PROJECTION.set(True)
    roots_token = _RETRY_ROOT_JOBS.set(roots_by_id)
    try:
        yield
    finally:
        _RETRY_ROOT_JOBS.reset(roots_token)
        _RETRY_ACCOUNT_PROJECTION.reset(token)


def read_retry_jobs(job_ids: list[int]) -> dict[int, dict]:
    """重跑受理所需完整作业；空集合不访问数据库。"""
    if not job_ids:
        return {}
    rows = record_store.list_rows(record_store.JOBS, where="id = ANY(%s)", params=(job_ids,))
    return {int(row["id"]): row for row in rows}


def list_retry_root_jobs(job_ids: list[int]) -> dict[int, dict]:
    """按 ID 窄投影读取重试资格/归属身份核验所需字段，避免解压 registration_jobs.data。"""
    ids = sorted({int(value) for value in (job_ids or []) if value is not None})
    if not ids:
        return {}
    if not readonly_task_query():
        record_store.init()
    from psycopg.rows import dict_row

    table = postgres_store.qualified(record_store.JOBS.name)
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        Job = MODELS['registration_jobs']
        found = orm.rows(cur, Job, array_member(Job.id, ids), fields=[Job.id, Job.root_job_id, Job.parent_job_id,
            Job.attempt_id, Job.account_id, Job.email, Job.batch_id, Job.status, Job.job_type,
            Job.job_email_source.label('email_source')])
        return {int(row['id']): row for row in found}


def _fetch_retry_account_candidates(
    account_ids: list[int],
    emails: list[str],
) -> list[dict]:
    """按 ID 与邮箱窄投影读取重试判定所需字段，避免对 TOAST data 重复解压解析。"""
    table = postgres_store.qualified(record_store.ACCOUNTS.name)
    cols = """
        a.id, a.email,
        NULLIF(BTRIM(COALESCE(d.account_status, '')), '') AS account_status,
        a.codex_status, a.codex_credential_state, a.plan_check_status, a.deactivated,
        CASE WHEN a.account_has_access_token THEN 'present' ELSE '' END AS access_token,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.totp_secret, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS totp_secret,
        NULLIF(BTRIM(COALESCE(d.registration_checkpoint, '')), '') AS registration_checkpoint,
        NULLIF(BTRIM(COALESCE(d.registration_target_status, '')), '') AS registration_target_status,
        NULLIF(BTRIM(COALESCE(d.target_status, '')), '') AS target_status,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS password,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.login_password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS login_password,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.registration_password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS registration_password,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.account_password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS account_password,
        jsonb_build_object(
            'registration_checkpoint', ej.registration_checkpoint,
            'account_password_state', ej.account_password_state,
            'totp_setup_pending', ej.totp_setup_pending,
            'twofa', CASE WHEN jsonb_typeof(ej.twofa) = 'object'
                          THEN jsonb_build_object('status', ej.twofa->'status')
                          ELSE NULL END,
            'account_password', CASE WHEN NULLIF(BTRIM(COALESCE(ej.account_password, '')), '') IS NOT NULL
                                     THEN 'present' ELSE '' END,
            'registration_password', CASE WHEN NULLIF(BTRIM(COALESCE(ej.registration_password, '')), '') IS NOT NULL
                                          THEN 'present' ELSE '' END,
            'login_password', CASE WHEN NULLIF(BTRIM(COALESCE(ej.login_password, '')), '') IS NOT NULL
                                   THEN 'present' ELSE '' END
        ) AS extra_json
    """
    lateral_from = f"""
        FROM {table} a
        CROSS JOIN LATERAL jsonb_to_record(COALESCE(a.data, '{{}}'::jsonb)) AS d(
            account_status text,
            totp_secret text,
            registration_checkpoint text,
            registration_target_status text,
            target_status text,
            password text,
            login_password text,
            registration_password text,
            account_password text,
            extra_json jsonb
        )
        CROSS JOIN LATERAL jsonb_to_record(
            CASE
                WHEN jsonb_typeof(d.extra_json) = 'object' THEN d.extra_json
                WHEN jsonb_typeof(d.extra_json) = 'string'
                     AND (d.extra_json #>> '{{}}') IS JSON OBJECT
                    THEN (d.extra_json #>> '{{}}')::jsonb
                ELSE '{{}}'::jsonb
            END
        ) AS ej(
            registration_checkpoint jsonb,
            account_password_state jsonb,
            totp_setup_pending jsonb,
            twofa jsonb,
            account_password text,
            registration_password text,
            login_password text
        )
    """
    from psycopg.rows import dict_row

    rows: list[dict] = []
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        if account_ids:
            cur.execute(
                f"SELECT {cols} {lateral_from} WHERE a.id = ANY(%s) ORDER BY a.id DESC",
                (account_ids,),
            )
            rows.extend(dict(row) for row in cur.fetchall())
        found_emails = {str(row.get("email") or "").strip().lower() for row in rows}
        missing_emails = sorted(set(emails) - found_emails)
        if missing_emails:
            cur.execute(
                f"SELECT {cols} {lateral_from} WHERE lower(a.email) = ANY(%s) ORDER BY a.id DESC",
                (missing_emails,),
            )
            rows.extend(dict(row) for row in cur.fetchall())
    return rows


def get_accounts_for_jobs(
    jobs: list[dict], *, attempts_by_root: Mapping[int, dict] | None = None,
    projection: str | None = None,
) -> dict[int, dict]:
    """先核验显式注册归属，再批量关联账号；查询次数不随任务数增长。"""
    rows = [row for row in (jobs or []) if row.get("id") is not None]
    if not rows:
        return {}
    from core.storage.registration.account_links import registration_account_link

    linked = [row for row in rows if row.get("attempt_id") is not None]
    roots = {int(row["id"]): row for row in rows}
    preloaded_roots = _RETRY_ROOT_JOBS.get()
    if preloaded_roots:
        for root_id, root in preloaded_roots.items():
            if root is not None:
                roots.setdefault(int(root_id), root)
    if linked:
        from core.storage import registration

        root_ids = sorted({int(row.get("root_job_id") or row["id"]) for row in linked})
        if attempts_by_root is None:
            attempts_by_root = registration.get_attempts_for_root_jobs(root_ids)
        missing_roots = [value for value in root_ids if value not in roots]
        if missing_roots:
            roots.update(list_retry_root_jobs(missing_roots))
    identities = {}
    for row in rows:
        if row.get("attempt_id") is not None:
            root_id = int(row.get("root_job_id") or row["id"])
            identity = registration_account_link(row, roots.get(root_id), attempts_by_root.get(root_id))
            if identity is None or identity[1] is None:
                continue
        else:
            identity = (str(row.get("email") or "").strip().casefold(), row.get("account_id"))
        identities[int(row["id"])] = identity
    account_ids = sorted({int(value[1]) for value in identities.values() if value[1] is not None})
    emails = sorted({value[0] for value in identities.values() if value[0] and value[1] is None})
    fallback_batches = sorted({str(row.get("batch_id")) for row in rows
                               if str(row.get("batch_id") or "").strip() and int(row["id"]) in identities
                               and identities[int(row["id"])][1] is None})
    duplicate_emails = set()
    if fallback_batches and emails:
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT batch_id, lower(btrim(email)) FROM {postgres_store.qualified(record_store.JOBS.name)} "
                "WHERE batch_id = ANY(%s) AND lower(btrim(email)) = ANY(%s) "
                "GROUP BY batch_id, lower(btrim(email)) HAVING COUNT(*) > 1",
                (fallback_batches, emails),
            )
            duplicate_emails = {(row[0], row[1]) for row in cur.fetchall()}
    accounts: list[dict] = []
    # 列表重试投影只需要身份/凭据状态，不需要套餐响应原文；这些 JSONB
    # 字段单条约 5–15 KB，50 条任务就会多读几百 KB。
    data_exclude = (
        "plan_check_result_json",
        "plan_last_success_result_json",
        "plan_check_country_results",
        "account_promotions",
        "promotion_query_snapshot",
        "quota_windows",
    )
    effective_projection = projection or ("retry" if _RETRY_ACCOUNT_PROJECTION.get() else "full")
    if account_ids or emails:
        if effective_projection == "retry":
            decorated = _fetch_retry_account_candidates(account_ids, emails)
        else:
            candidates = []
            if account_ids:
                candidates.extend(record_store.list_rows(
                    record_store.ACCOUNTS,
                    where="id = ANY(%s)",
                    params=(account_ids,),
                    order_by="id DESC",
                    data_exclude=data_exclude,
                    exclude_columns=("chatgpt_session",),
                ))
            found_emails = {str(account.get("email") or "").strip().lower() for account in candidates}
            missing_emails = sorted(set(emails) - found_emails)
            if missing_emails:
                candidates.extend(record_store.list_rows(
                    record_store.ACCOUNTS,
                    where="lower(email) = ANY(%s)",
                    params=(missing_emails,),
                    order_by="id DESC",
                    data_exclude=data_exclude,
                    exclude_columns=("chatgpt_session",),
                ))
            explicit_ids = set(account_ids)
            accounts = [account for account in candidates if int(account["id"]) in explicit_ids]
            found_explicit_emails = {str(account.get("email") or "").strip().lower() for account in accounts}
            missing_explicit_emails = set(emails) - found_explicit_emails
            accounts.extend(account for account in candidates
                            if str(account.get("email") or "").lower() in missing_explicit_emails)
            decorated = [_decorate_account(account) for account in accounts]
    else:
        decorated = []
    by_id = {int(account["id"]): account for account in decorated}
    by_email = {str(account.get("email") or "").strip().lower(): account for account in decorated}
    out: dict[int, dict] = {}
    for row in rows:
        identity = identities.get(int(row["id"]))
        if identity is None:
            continue
        email, account_id = identity
        if account_id is not None:
            account = by_id.get(int(account_id))
        elif (str(row.get("batch_id") or ""), email) not in duplicate_emails:
            account = by_email.get(email)
        else:
            account = None
        if account is not None and (not email or str(account.get("email") or "").strip().casefold() == email):
            out[int(row["id"])] = account
    return out
