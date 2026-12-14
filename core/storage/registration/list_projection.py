"""注册作业列表的状态、筛选条件和窄列投影。"""
from __future__ import annotations

from typing import Any

from core.storage.operations.result_projection import public_result_status_sql
from core.operations.presentation import public_result_status
from core.storage import postgres as postgres_store, records as record_store
from core.storage.accounts.query import _ACCOUNT_PASSWORD_PRESENT, _ACCOUNT_TOTP_PRESENT
from core.storage.query_support import _text


_JOB_PASSWORD_PRESENT = _ACCOUNT_PASSWORD_PRESENT
_JOB_TOTP_PRESENT = _ACCOUNT_TOTP_PRESENT
_ACCOUNT_TOTP_SETUP_PENDING = "COALESCE(a.account_totp_setup_pending, FALSE)"
_JOB_PASSWORD_REQUIRED = "COALESCE(j.job_config_password_enabled, TRUE)"
_JOB_PLAN_CHECK_REQUIRED = "COALESCE(j.job_config_plan_check_enabled, TRUE)"
_JOB_TWOFA_REQUIRED = "COALESCE(j.job_config_twofa_enabled, TRUE)"
_JOB_CODEX_REQUIRED = "COALESCE(j.job_config_codex_enabled, TRUE)"
_JOB_SETUP_COMPLETE = f"""(
    (NOT {_JOB_PASSWORD_REQUIRED} OR {_JOB_PASSWORD_PRESENT})
    AND (NOT {_JOB_PLAN_CHECK_REQUIRED} OR COALESCE(a.plan_check_status, '') = 'success')
    AND (NOT {_JOB_TWOFA_REQUIRED} OR (
        {_JOB_TOTP_PRESENT}
        AND NOT {_ACCOUNT_TOTP_SETUP_PENDING}
    ))
)"""
_JOB_DISPLAY_STATUS = f"""CASE
    WHEN a.id IS NOT NULL AND j.account_id IS NOT NULL THEN
      CASE WHEN (NOT {_JOB_CODEX_REQUIRED} OR COALESCE(a.codex_status, '') = 'success') AND {_JOB_SETUP_COMPLETE}
           THEN 'success' ELSE 'partial_success' END
    ELSE COALESCE(j.status, '')
END"""


# 批次进度行与表格行只需要表格/按钮用到的字段。progress_steps 单条可达 1 MB，
# 不能把整段 data 原样搬进 Python 再丢掉。
_PROGRESS_JOB_COLUMNS = ", ".join(
    f"j.{postgres_store.quote_identifier(column)}"
    for column in ("id", *record_store.JOBS.promoted)
)
_PROGRESS_BIG_DATA_KEYS = (
    "ARRAY['plan_check_result_json','plan_last_success_result_json',"
    "'plan_check_country_results']::text[]"
)
_PROGRESS_SUMMARY_DATA_SQL = f"""
    (j.data - {_PROGRESS_BIG_DATA_KEYS} - ARRAY['progress_steps','route_attempts','occurrences']::text[])
    || jsonb_build_object('progress_steps', jsonb_build_object(
        'codex', jsonb_build_object('state', j.data#>>'{{progress_steps,codex,state}}'),
        'twofa', jsonb_build_object('state', j.data#>>'{{progress_steps,twofa,state}}')
    ))
"""
_JOB_TABLE_DATA_SQL = f"""
    CASE WHEN jsonb_typeof(j.data->'progress_steps') = 'object' THEN
        (j.data - {_PROGRESS_BIG_DATA_KEYS} - ARRAY['progress_steps','route_attempts','occurrences']::text[])
        || jsonb_build_object('progress_steps', jsonb_build_object(
            'codex', jsonb_build_object('state', j.data#>>'{{progress_steps,codex,state}}'),
            'twofa', jsonb_build_object('state', NULLIF(j.job_twofa_state, ''))
        ))
    ELSE
        (j.data - {_PROGRESS_BIG_DATA_KEYS} - ARRAY['progress_steps','route_attempts','occurrences']::text[])
    END
"""
_PROGRESS_SUMMARY_STAGE_COLUMNS = """
    , CASE WHEN j.status <> 'success' THEN (
        SELECT jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
                   'stage', step.stage, 'state', step.detail->>'state', 'evidence', step.detail->>'evidence',
                   'step_id', step.detail->>'step_id', 'main_step_id', step.detail->>'main_step_id',
                   'child_step_id', step.detail->>'child_step_id', 'driver', step.detail#>>'{detail,driver}',
                   'checkpoint', step.detail#>'{detail,checkpoint}'
               )) ORDER BY COALESCE(step.detail->>'occurred_at', step.detail->>'completed_at',
                                    step.detail->>'started_at') NULLS FIRST, step.stage)
          FROM jsonb_each(CASE WHEN jsonb_typeof(j.data->'progress_steps') = 'object'
                               THEN j.data->'progress_steps' ELSE '{}'::jsonb END) AS step(stage, detail)
         WHERE step.stage NOT IN ('complete','result')
           AND (j.status IN ('pending','running','stopping') OR step.detail->>'state' IN ('failed','success'))
    ) END AS recorded_progress
"""


def _progress_data_sql(has_operation_runs: bool) -> str:
    """返回批次进度行的窄 data 投影；映射到 Run 时保留 codex/twofa 事实。"""
    if not has_operation_runs:
        return f"(j.data - {_PROGRESS_BIG_DATA_KEYS})"
    return f"""CASE WHEN j.status IN ('pending','running','stopping','cancelling','settling','waiting') AND EXISTS (
        SELECT 1 FROM {postgres_store.qualified('operation_runs')} run
         WHERE run.source_system = 'registration_jobs'
           AND run.source_id = j.id::text
    ) THEN
        (j.data - {_PROGRESS_BIG_DATA_KEYS} - ARRAY['progress_steps']::text[])
        || jsonb_build_object('progress_steps', jsonb_build_object(
            'codex', j.data->'progress_steps'->'codex',
            'twofa', j.data->'progress_steps'->'twofa'
        ))
    ELSE
        (j.data - {_PROGRESS_BIG_DATA_KEYS})
    END"""


def _job_where(filters: dict[str, str], *, public_status: bool = False) -> tuple[list[str], list[Any]]:
    where: list[str] = []
    params: list[Any] = []
    value = _text(filters.get("q"))
    if value:
        needle = f"%{value}%"
        where.append(
            "(CAST(j.id AS TEXT) ILIKE %s OR COALESCE(j.email, '') ILIKE %s "
            "OR COALESCE(j.batch_id, '') ILIKE %s OR COALESCE(j.job_email_source, '') ILIKE %s "
            "OR COALESCE(j.status, '') ILIKE %s "
            "OR COALESCE(j.data->>'error_message', '') ILIKE %s "
            "OR COALESCE(j.data->>'proxy_provider', '') ILIKE %s "
            "OR COALESCE(j.data->>'proxy_endpoint', '') ILIKE %s "
            "OR COALESCE(j.data->>'proxy_exit_ip', '') ILIKE %s)"
        )
        params.extend((needle,) * 9)
    value = _text(filters.get("id")).lstrip("#")
    if value:
        where.append("CAST(j.id AS TEXT) ILIKE %s")
        params.append(f"%{value}%")
    value = _text(filters.get("email"))
    if value:
        where.append("COALESCE(j.email, '') ILIKE %s")
        params.append(f"%{value}%")
    value = _text(filters.get("email_source")).lower()
    if value:
        where.append("LOWER(COALESCE(j.job_email_source, '')) = %s")
        params.append(value)
    value = _text(filters.get("proxy"))
    if value:
        where.append("CONCAT_WS(' ', j.data->>'proxy_provider', j.data->>'proxy_endpoint', j.data->>'proxy_region', j.data->>'proxy_status') ILIKE %s")
        params.append(f"%{value}%")
    value = _text(filters.get("error"))
    if value:
        where.append("COALESCE(j.data->>'error_message', '') ILIKE %s")
        params.append(f"%{value}%")
    value = _text(filters.get("date_from"))
    if value:
        where.append("LEFT(COALESCE(j.data->>'started_at', j.created_at), 10) >= %s")
        params.append(value[:10])
    value = _text(filters.get("date_to"))
    if value:
        where.append("LEFT(COALESCE(j.data->>'completed_at', j.created_at), 10) <= %s")
        params.append(value[:10])
    value = _text(filters.get("status")).lower()
    if value:
        status_sql = (
            public_result_status_sql(_JOB_DISPLAY_STATUS, requested_status_expression="j.job_requested_status")
            if public_status else _JOB_DISPLAY_STATUS
        )
        where.append(f"({status_sql}) = %s")
        params.append(public_result_status(value) if public_status else value)
    return where, params
