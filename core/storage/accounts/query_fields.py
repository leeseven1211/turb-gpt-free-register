"""账号通用投影与历史注册驱动归属 SQL。"""
from __future__ import annotations

from typing import Any

from psycopg.sql import Literal

from contracts.account_filters import ACCOUNT_FILTER_FIELDS
from core.storage import records as record_store
from core.storage.query_support import _q, _text

_ACCOUNT_ACCESS_TOKEN_PRESENT = "COALESCE(a.account_has_access_token, FALSE)"
_ACCOUNT_STATUS = "COALESCE(a.account_status_text, 'active')"
_ACCOUNT_EMAIL_STATUS = "CASE WHEN COALESCE(a.email_invalid, FALSE) THEN 'invalid' ELSE 'unmarked' END"
_ACCOUNT_TOKEN_EXPIRED = f"""(
    {_ACCOUNT_ACCESS_TOKEN_PRESENT}
    AND (
        COALESCE(a.account_token_expired, FALSE)
        OR CASE
            WHEN COALESCE(a.token_expires_at, '') ~
                 '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}T[0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}}'
              THEN a.token_expires_at::TIMESTAMPTZ <= CURRENT_TIMESTAMP
            ELSE FALSE
        END
    )
)"""
_ACCOUNT_TOKEN_LIVE_FAILED = f"""(
    {_ACCOUNT_ACCESS_TOKEN_PRESENT}
    AND LOWER(COALESCE(a.live_check_status, '')) = 'failed'
)"""
_ACCOUNT_TOKEN_STATE = f"""CASE
    WHEN NOT ({_ACCOUNT_ACCESS_TOKEN_PRESENT}) THEN 'none'
    WHEN {_ACCOUNT_TOKEN_LIVE_FAILED}
         AND COALESCE(a.account_live_check_http_status, '') = '401'
      THEN 'invalid_401'
    WHEN {_ACCOUNT_TOKEN_LIVE_FAILED}
         AND COALESCE(a.account_live_check_http_status, '') = '403'
      THEN 'invalid_403'
    WHEN {_ACCOUNT_TOKEN_LIVE_FAILED} THEN 'invalid_other'
    WHEN {_ACCOUNT_TOKEN_EXPIRED} THEN 'expired'
    ELSE 'has'
END"""
_ACCOUNT_PASSWORD_PRESENT = "COALESCE(a.account_has_password, FALSE)"
_ACCOUNT_TOTP_PRESENT = "COALESCE(a.account_totp_enabled, FALSE)"
_ACCOUNT_PLAN_VALUE = """LOWER(COALESCE(
    NULLIF(BTRIM(a.current_plan_type), ''),
    NULLIF(BTRIM(a.plan_type), ''), 'unqueried'
))"""


_ACCOUNT_PROMO_KIND = """CASE
    WHEN LOWER(COALESCE(a.plus_promo_kind, '')) IN
         ('free_trial', 'discount', 'other_promo', 'none', 'unknown')
      THEN LOWER(a.plus_promo_kind)
    WHEN a.plus_discount_eligible IS TRUE THEN 'discount'
    WHEN a.plus_promo_eligible IS TRUE OR a.plus_trial_eligible IS TRUE
      THEN 'unknown'
    ELSE 'none'
END"""

_ACCOUNT_PROMOTION_VALUE = "a.account_promotion_value"
_ACCOUNT_PROMOTION_FACET_VALUE = f"""CASE
    WHEN LOWER(COALESCE(a.plan_check_status, '')) IN ('queued', 'running')
      THEN 'pending'
    ELSE {_ACCOUNT_PROMOTION_VALUE}
END"""


def _filter_values(value: str) -> list[str]:
    """同列多选使用逗号分隔，保留旧单值查询并去除重复项。"""
    return list(dict.fromkeys(part.strip().lower() for part in _text(value).split(",") if part.strip()))


_ACCOUNT_RISK_VALUE = """CASE
    WHEN COALESCE(a.account_deactivation_detected, FALSE) THEN 'detected'
    WHEN COALESCE(a.deactivation_mail_scan_status, '') = 'success' THEN 'clear'
    ELSE 'pending'
END"""


def _registration_driver_matches(drivers: frozenset[str]) -> tuple[str, list[Any]]:
    """按账号最新注册任务的配置快照匹配注册驱动。"""
    jobs = _q(record_store.JOBS)
    return (
        f"""COALESCE((
            SELECT COALESCE(j.job_registration_driver, '')
              FROM {jobs} j
             WHERE j.account_id = a.id
               AND LOWER(COALESCE(j.job_type, 'registration'))
                   IN ('registration', 'registration_resume')
             ORDER BY j.id DESC LIMIT 1
        ) = ANY(%s), FALSE)""",
        [sorted(drivers)],
    )


def _latest_account_drivers_cte_sql() -> str:
    """一次按 account_id 归并最新注册任务驱动，避免分面统计对每行账号做相关子查询。"""
    jobs = _q(record_store.JOBS)
    return f"""__latest_account_drivers AS MATERIALIZED (
        SELECT DISTINCT ON (j.account_id)
               j.account_id, NULLIF(j.job_registration_driver, '') AS driver
          FROM {jobs} j
         WHERE j.account_id IS NOT NULL
           AND LOWER(COALESCE(j.job_type, 'registration'))
               IN ('registration', 'registration_resume')
         ORDER BY j.account_id, j.id DESC
    )"""


def _account_registration_driver_sql(*, fallback_driver_sql: str | None = None) -> str:
    """只投影注册驱动，兼容账号元数据和历史注册任务快照。"""
    if fallback_driver_sql is None:
        jobs = _q(record_store.JOBS)
        fallback_driver_sql = f"""(SELECT NULLIF(j.job_registration_driver, '')
         FROM {jobs} j WHERE j.account_id = a.id
           AND LOWER(COALESCE(j.job_type, 'registration'))
               IN ('registration', 'registration_resume')
         ORDER BY j.id DESC LIMIT 1)"""
    return f"""LOWER(BTRIM(COALESCE(
        NULLIF(BTRIM(a.account_registration_driver), ''),
        {fallback_driver_sql}
    )))"""


def _account_registration_driver_filter_sql(*, fallback_driver_sql: str | None = None) -> str:
    """筛选选项与列表当前及历史驱动的显示一致，其余记录合并为未记录。"""
    known_drivers = (
        Literal(key).as_string()
        for key in ACCOUNT_FILTER_FIELDS["registration_driver"].values
        if key != "unknown"
    )
    cases = " ".join(f"WHEN {driver} THEN {driver}" for driver in known_drivers)
    driver_sql = _account_registration_driver_sql(fallback_driver_sql=fallback_driver_sql)
    return f"CASE {driver_sql} {cases} ELSE 'unknown' END"


# 额度类型取自界面正在展示的窗口；查询失败时仍使用保留的成功快照。
# 仅在没有窗口时按单元格的优先级区分查询状态，不依赖可能残留的 quota_type。


_ACCOUNT_QUOTA_VALUE = "a.account_quota_value"
_ACCOUNT_PASSWORD_CHANGE_REQUIRED = "a.account_password_change_required"


def _account_facet_expressions(*, fallback_driver_sql: str | None = None) -> dict[str, str]:
    """列表筛选和选项统计共用同一组账号状态投影。"""
    return {
        "source": "LOWER(COALESCE(a.email_source, ''))",
        "registration_driver": _account_registration_driver_filter_sql(
            fallback_driver_sql=fallback_driver_sql,
        ),
        "token": _ACCOUNT_TOKEN_STATE,
        "password": (f"(CASE WHEN {_ACCOUNT_PASSWORD_PRESENT} THEN 'has' ELSE 'none' END"
                     f" || CASE WHEN {_ACCOUNT_PASSWORD_CHANGE_REQUIRED} IS TRUE THEN ',change_required' ELSE '' END)"),
        "plan": _ACCOUNT_PLAN_VALUE,
        "quota": _ACCOUNT_QUOTA_VALUE,
        "promotion": _ACCOUNT_PROMOTION_FACET_VALUE,
        "totp": f"CASE WHEN {_ACCOUNT_TOTP_PRESENT} THEN 'enabled' ELSE 'disabled' END",
        "risk": _ACCOUNT_RISK_VALUE,
        "codex": "LOWER(COALESCE(a.codex_status, ''))",
        "account_status": _ACCOUNT_STATUS,
        "email_status": _ACCOUNT_EMAIL_STATUS,
    }



def _plus_plan_predicate(expression: str) -> str:
    """Plus 视图与套餐筛选均兼容历史 Plus 标记，排除 free 变体。"""
    return f"(strpos(({expression}), 'plus') > 0 AND strpos(({expression}), 'free') = 0)"
