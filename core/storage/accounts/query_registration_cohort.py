"""注册任务按日期和历史证据归属账号的只读 SQL。"""
from __future__ import annotations

from datetime import datetime

from core.operations.presentation import UNCONFIRMED_RESULT_STATUSES
from core.storage import (
    postgres as postgres_store,
)
from core.storage import (
    records as record_store,
)
from core.storage.query_support import _q


def _registration_cohort_source_sql(*, date_range: tuple[str, str] | None = None) -> str:
    """返回注册任务到账号的共享归属投影，不读取账号凭据 JSON。"""
    jobs = _q(record_store.JOBS)
    accounts = _q(record_store.ACCOUNTS)
    attempts = postgres_store.qualified("registration_attempts")
    local_offset = datetime.now().astimezone().utcoffset()
    offset_seconds = int(local_offset.total_seconds()) if local_offset else 0
    local_offset_sql = f"{offset_seconds} seconds"
    timestamp_value = "NULLIF(BTRIM(j.created_at), '')"
    created_at = f"""CASE
        WHEN {timestamp_value} ~ '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}[T ](0[0-9]|1[0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]([.][0-9]{{1,6}})?([zZ]|[+-](0[0-9]|1[0-4]):?[0-5][0-9])?$'
         AND pg_input_is_valid({timestamp_value}, 'timestamp with time zone')
        THEN CASE WHEN {timestamp_value} ~ '([zZ]|[+-][0-9]{{2}}:?[0-9]{{2}})$'
            THEN {timestamp_value}::timestamptz
            ELSE ({timestamp_value}::timestamp AT TIME ZONE INTERVAL '{local_offset_sql}') END
        ELSE NULL
    END"""
    date_predicates = [
        "LOWER(COALESCE(NULLIF(BTRIM(j.job_type), ''), 'registration')) IN "
        "('registration', 'registration_resume')",
    ]
    if date_range is not None:
        date_predicates.extend((
            f"(({created_at}) AT TIME ZONE 'Asia/Shanghai')::date >= %s::date",
            f"(({created_at}) AT TIME ZONE 'Asia/Shanghai')::date <= %s::date",
        ))
    base_where = " AND ".join(date_predicates)
    return f"""
        WITH base AS MATERIALIZED (
            SELECT j.id AS job_id, j.status,
                   CASE WHEN LOWER(BTRIM(COALESCE(j.status, ''))) IN
                        ({','.join(repr(value) for value in sorted(UNCONFIRMED_RESULT_STATUSES))})
                        THEN COALESCE(NULLIF(j.data->>'requested_status', ''),
                            NULLIF(j.data #>> '{{result_summary,requested_status}}', ''))
                   END AS requested_status,
                   j.batch_id, j.email AS job_email,
                   j.account_id AS job_account_id, j.attempt_id, j.root_job_id,
                   j.job_email_source AS job_email_source,
                   j.job_config_password_enabled, j.job_config_plan_check_enabled,
                   j.job_config_twofa_enabled, j.job_config_codex_enabled,
                   ({created_at} AT TIME ZONE 'Asia/Shanghai')::date AS task_date,
                   root.id AS root_id, root.attempt_id AS root_attempt_id,
                   root.email AS root_email, root.job_email_source AS root_email_source,
                   root.root_job_id AS root_root_job_id,
                   root.account_id AS root_account_id,
                   att.id AS attempt_row_id, att.email_snapshot AS attempt_email_snapshot,
                   att.email AS attempt_email, att.email_source AS attempt_email_source,
                   att.root_job_id AS attempt_root_job_id,
                   att.source_root_job_id AS attempt_source_root_job_id,
                   att.account_id AS attempt_account_id
              FROM {jobs} j
              LEFT JOIN {jobs} root
                ON root.id = COALESCE(j.root_job_id, j.id)
              LEFT JOIN {attempts} att ON att.id = j.attempt_id
             WHERE {base_where}
        ), verified AS MATERIALIZED (
            SELECT base.*,
                   CASE WHEN base.attempt_id IS NULL THEN TRUE ELSE (
                       base.attempt_row_id = base.attempt_id
                       AND base.root_id = COALESCE(base.root_job_id, base.job_id)
                       AND base.root_attempt_id = base.attempt_id
                       AND (base.attempt_root_job_id IS NOT NULL
                            OR base.attempt_source_root_job_id IS NOT NULL)
                       AND (base.attempt_root_job_id IS NULL
                            OR base.attempt_root_job_id = base.root_id)
                       AND (base.attempt_source_root_job_id IS NULL
                            OR base.attempt_source_root_job_id = base.root_id)
                       AND COALESCE(base.root_root_job_id, base.root_id) = base.root_id
                       AND LOWER(BTRIM(COALESCE(base.attempt_email_snapshot, ''))) =
                           LOWER(BTRIM(COALESCE(
                               NULLIF(base.root_email, ''),
                               NULLIF(base.attempt_email_snapshot, ''),
                               base.attempt_email,
                               ''
                           )))
                       AND (
                           LOWER(BTRIM(COALESCE(base.job_email, ''))) =
                               LOWER(BTRIM(COALESCE(
                                   NULLIF(base.root_email, ''),
                                   NULLIF(base.attempt_email_snapshot, ''),
                                   base.attempt_email,
                                   ''
                               )))
                           OR (
                               base.job_id = base.root_id
                               AND NULLIF(BTRIM(COALESCE(base.job_email, '')), '') IS NULL
                           )
                       )
                       AND LOWER(BTRIM(COALESCE(base.attempt_email, ''))) IN (
                           '',
                           LOWER(BTRIM(COALESCE(
                               NULLIF(base.root_email, ''),
                               NULLIF(base.attempt_email_snapshot, ''),
                               base.attempt_email,
                               ''
                           )))
                       )
                       AND (
                           NULLIF(BTRIM(COALESCE(base.root_email, '')), '') IS NOT NULL
                           OR (
                               NULLIF(BTRIM(COALESCE(base.root_email_source, '')), '') IS NOT NULL
                               AND BTRIM(COALESCE(base.job_email_source, '')) = BTRIM(base.root_email_source)
                               AND (
                                   NULLIF(BTRIM(COALESCE(base.attempt_email_source, '')), '') IS NULL
                                   OR BTRIM(base.attempt_email_source) = BTRIM(base.root_email_source)
                               )
                           )
                       )
                       AND NOT (
                           base.job_account_id IS NOT NULL
                           AND base.root_account_id IS NOT NULL
                           AND base.job_account_id <> base.root_account_id
                       )
                       AND NOT (
                           base.job_account_id IS NOT NULL
                           AND base.attempt_account_id IS NOT NULL
                           AND base.job_account_id <> base.attempt_account_id
                       )
                       AND NOT (
                           base.root_account_id IS NOT NULL
                           AND base.attempt_account_id IS NOT NULL
                           AND base.root_account_id <> base.attempt_account_id
                       )
                   ) END AS identity_valid,
                   CASE WHEN base.attempt_id IS NULL THEN base.job_account_id
                        ELSE COALESCE(base.job_account_id, base.root_account_id, base.attempt_account_id)
                   END AS explicit_account_id,
                   LOWER(BTRIM(CASE WHEN base.attempt_id IS NULL THEN base.job_email
                                    ELSE COALESCE(NULLIF(base.root_email, ''), base.attempt_email_snapshot, base.attempt_email)
                               END)) AS identity_email
              FROM base
        )
        SELECT verified.job_id, verified.status, verified.requested_status, verified.task_date,
               verified.job_account_id,
               verified.job_config_password_enabled, verified.job_config_plan_check_enabled,
               verified.job_config_twofa_enabled, verified.job_config_codex_enabled,
               CASE
                   WHEN verified.identity_valid IS NOT TRUE THEN NULL
                   WHEN verified.explicit_account_id IS NOT NULL
                        AND explicit_account.id = verified.explicit_account_id
                        AND (
                            LOWER(BTRIM(COALESCE(explicit_account.email, ''))) = verified.identity_email
                            OR (
                                verified.attempt_id IS NULL
                                AND NULLIF(verified.identity_email, '') IS NULL
                            )
                        )
                        THEN verified.explicit_account_id
                   WHEN verified.explicit_account_id IS NOT NULL THEN NULL
                   WHEN verified.attempt_id IS NOT NULL THEN NULL
                   WHEN NULLIF(verified.identity_email, '') IS NULL THEN NULL
                   WHEN NULLIF(BTRIM(COALESCE(verified.batch_id, '')), '') IS NOT NULL
                        AND EXISTS (
                            SELECT 1
                              FROM {jobs} duplicate
                             WHERE duplicate.batch_id = verified.batch_id
                               AND LOWER(BTRIM(COALESCE(duplicate.email, ''))) = verified.identity_email
                               AND duplicate.id <> verified.job_id
                        ) THEN NULL
                   ELSE matched_email.id
               END AS account_id
          FROM verified
          LEFT JOIN {accounts} explicit_account
            ON explicit_account.id = verified.explicit_account_id
          LEFT JOIN LATERAL (
              SELECT matched.id
                FROM {accounts} matched
               WHERE verified.identity_valid IS TRUE
                 AND verified.explicit_account_id IS NULL
                 AND verified.attempt_id IS NULL
                 AND NULLIF(verified.identity_email, '') IS NOT NULL
                 AND (
                     NULLIF(BTRIM(COALESCE(verified.batch_id, '')), '') IS NULL
                     OR NOT EXISTS (
                         SELECT 1
                           FROM {jobs} duplicate
                          WHERE duplicate.batch_id = verified.batch_id
                            AND LOWER(BTRIM(COALESCE(duplicate.email, ''))) = verified.identity_email
                            AND duplicate.id <> verified.job_id
                     )
                 )
                 AND LOWER(BTRIM(COALESCE(matched.email, ''))) = verified.identity_email
               ORDER BY matched.id DESC
               LIMIT 1
          ) matched_email ON TRUE
    """
