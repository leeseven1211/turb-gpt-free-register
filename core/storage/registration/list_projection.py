"""仪表盘注册状态与批次、单任务进度所需的窄列投影。"""
from __future__ import annotations

from core.storage.accounts.query import _ACCOUNT_PASSWORD_PRESENT, _ACCOUNT_TOTP_PRESENT
from core.storage import postgres as postgres_store, records as record_store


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
