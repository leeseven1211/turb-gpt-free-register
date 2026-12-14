"""批量读取账号页所需的原注册任务事实。"""
from __future__ import annotations

from collections import defaultdict

from psycopg.rows import dict_row

from core.storage.orm.array_predicates import array_member
from core.storage import postgres, records, registration
from core.storage.task_query_context import readonly_task_query
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.registration import orm_facts as orm


def retry_source_id(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int) or isinstance(value, str) and value.isascii() and value.isdigit():
        parsed = int(value)
        if 0 < parsed < 2**63:
            return parsed
    return None


def retry_source_email(value) -> str:
    return str(value or "").strip().casefold()


_RETRY_JOB_COLUMNS = ", ".join(
    f"j.{postgres.quote_identifier(col)}" for col in ("id", *records.JOBS.promoted)
)
# 重试判定仅读取 progress_steps 的 codex/twofa 状态和 config_snapshot；
# 剥离单条可达 1 MB 的步骤明细和套餐快照，避免每次加载账号页产生大量 TOAST 解压。
_RETRY_JOB_BIG_DATA_KEYS = (
    "ARRAY['plan_check_result_json','plan_last_success_result_json',"
    "'plan_check_country_results','progress_steps','route_attempts','occurrences']::text[]"
)
_RETRY_JOB_DATA_SQL = f"""
    CASE WHEN jsonb_typeof(j.data->'progress_steps') = 'object' THEN
        (j.data - {_RETRY_JOB_BIG_DATA_KEYS})
        || jsonb_build_object('progress_steps', jsonb_build_object(
            'codex', jsonb_build_object('state', j.data#>>'{{progress_steps,codex,state}}'),
            'twofa', jsonb_build_object('state', NULLIF(j.job_twofa_state, ''))
        ))
    ELSE
        (j.data - {_RETRY_JOB_BIG_DATA_KEYS})
    END
"""


def read_account_retry_sources(
    account_ids: list[int],
    *,
    active_statuses: tuple[str, ...],
    registration_types: tuple[str, ...],
    postprocess_types: tuple[str, ...],
) -> tuple[dict[int, dict], dict[int, list[dict]], dict[int, dict]]:
    """固定次数读取账号、显式关联 Attempt 和任务链；不按邮箱认领历史失败。"""
    if not readonly_task_query():
        records.init()
        registration.init()
    accounts_table = postgres.qualified(records.ACCOUNTS.name)
    attempts_table = postgres.qualified("registration_attempts")
    jobs_table = postgres.qualified(records.JOBS.name)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        accounts = orm.rows(cur, Account, array_member(Account.id, account_ids), fields=[Account.id, Account.email,
            Account.deactivated, Account.codex_status, Account.data['account_status'].astext.label('account_status'),
            Account.data['codex_credential_state'].astext.label('codex_credential_state')])
        by_account = {int(row["id"]): row for row in accounts}
        if not by_account:
            return {}, {}, {}
        cur.execute(
            f"WITH matched_attempt_ids AS ("
            f"SELECT a.id FROM {attempts_table} a WHERE a.account_id = ANY(%s) "
            f"UNION "
            f"SELECT j.attempt_id AS id FROM {jobs_table} j "
            f"WHERE j.account_id = ANY(%s) AND j.attempt_id IS NOT NULL"
            f") "
            f"SELECT a.id, a.account_id, a.root_job_id, a.source_root_job_id, a.email_snapshot, a.email "
            f"FROM matched_attempt_ids m JOIN {attempts_table} a ON a.id = m.id ORDER BY a.id DESC",
            (account_ids, account_ids),
        )
        attempts = list(cur.fetchall())
        roots = sorted({root for row in attempts for value in (row.get("root_job_id"), row.get("source_root_job_id"))
                        if (root := retry_source_id(value)) is not None})
        attempt_ids = [int(row["id"]) for row in attempts]
        emails = sorted({retry_source_email(row.get("email")) for row in accounts if retry_source_email(row.get("email"))})
        reg_types = list(registration_types)
        post_types = list(postprocess_types)
        active_status_values = list(active_statuses)
        # 拆成独立索引分支 UNION，避免多条件 OR 退化为全表扫描 registration_jobs。
        branches: list[str] = [
            f"SELECT id FROM {jobs_table} WHERE account_id = ANY(%s) "
            f"AND COALESCE(NULLIF(job_type, ''), 'registration') = ANY(%s)"
        ]
        job_params: list = [account_ids, reg_types]
        if attempt_ids:
            branches.append(
                f"SELECT id FROM {jobs_table} WHERE attempt_id = ANY(%s) "
                f"AND COALESCE(NULLIF(job_type, ''), 'registration') = ANY(%s)"
            )
            job_params.extend((attempt_ids, reg_types))
        if roots:
            branches.append(
                f"SELECT id FROM {jobs_table} WHERE id = ANY(%s) "
                f"AND COALESCE(NULLIF(job_type, ''), 'registration') = ANY(%s)"
            )
            job_params.extend((roots, reg_types))
            branches.append(
                f"SELECT id FROM {jobs_table} WHERE root_job_id = ANY(%s) "
                f"AND (COALESCE(NULLIF(job_type, ''), 'registration') = ANY(%s) OR job_type = ANY(%s))"
            )
            job_params.extend((roots, reg_types, post_types))
        if emails:
            branches.append(
                f"SELECT id FROM {jobs_table} WHERE LOWER(BTRIM(email)) = ANY(%s) "
                f"AND status = ANY(%s) AND COALESCE(NULLIF(job_type, ''), 'registration') = ANY(%s)"
            )
            job_params.extend((emails, active_status_values, reg_types))
        cur.execute(
            f"WITH matched_job_ids AS ({' UNION '.join(branches)}) "
            f"SELECT {_RETRY_JOB_COLUMNS}, ({_RETRY_JOB_DATA_SQL}) AS data "
            f"FROM matched_job_ids m JOIN {jobs_table} j ON j.id = m.id ORDER BY j.id DESC",
            tuple(job_params),
        )
        jobs = [records.merge_row(records.JOBS, row) for row in cur.fetchall()]
    by_job = {int(row["id"]): row for row in jobs}
    linked = defaultdict(list)
    for attempt in attempts:
        owners = {retry_source_id(attempt.get("account_id"))}
        owners.update(retry_source_id(job.get("account_id")) for job in jobs if job.get("attempt_id") == attempt["id"])
        for owner in owners & by_account.keys():
            linked[owner].append(attempt)
    return by_account, linked, by_job
