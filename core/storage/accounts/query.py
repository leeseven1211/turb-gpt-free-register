"""账号只读筛选与分面 SQL，列表和批量选择共同消费。"""
from __future__ import annotations

from datetime import datetime
from dataclasses import dataclass
from typing import Any

from psycopg.sql import Literal

from contracts.account_filters import ACCOUNT_FILTER_FIELDS, PROMOTION_ALIASES, PROMOTION_OFFER_VALUES, is_promotion_offer_key
from core.accounts.search import REGISTRATION_DRIVERS, parse_account_search, parse_registration_date_range
from core.operations.presentation import UNCONFIRMED_RESULT_STATUSES


@dataclass(frozen=True)
class AccountQueryScope:
    """调用边界已确认的可选表能力；编译期间不读取数据库。"""
    team_available: bool = True
    sales_available: bool = True
from core.storage import postgres as postgres_store, records as record_store


def _q(spec: record_store.TableSpec) -> str:
    return postgres_store.qualified(spec.name)


def _text(value: Any) -> str:
    return str(value or "").strip()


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


def _filter_values(value: str) -> list[str]:
    """同列多选使用逗号分隔，保留旧单值查询并去除重复项。"""
    return list(dict.fromkeys(part.strip().lower() for part in _text(value).split(",") if part.strip()))


def _promotion_table() -> str:
    from core.storage.accounts import promotion_offers

    return postgres_store.qualified(promotion_offers.TABLE_NAME)


def _promotion_filter_values(filters: dict[str, str]) -> list[str]:
    raw = _filter_values(filters.get("promotion") or filters.get("trial"))
    return list(dict.fromkeys(item for value in raw for item in PROMOTION_ALIASES.get(value, (value,))))


def _promotion_offer_values(filters: dict[str, str]) -> list[str]:
    return [
        value for value in _promotion_filter_values(filters)
        if is_promotion_offer_key(value) or value in _offer_legacy_values()
    ]


def _dynamic_offer_filter_values(filters: dict[str, str]) -> list[str]:
    return [
        value for value in _promotion_filter_values(filters)
        if is_promotion_offer_key(value)
    ]


def _offer_legacy_values() -> frozenset[str]:
    return frozenset(PROMOTION_OFFER_VALUES)


def _promotion_offer_predicate(
    values: list[str], account_ref: str,
) -> tuple[str, list[Any]]:
    """按投影列匹配动态 key 和兼容的旧套餐细项。"""
    dynamic = [value for value in values if is_promotion_offer_key(value)]
    legacy = [value for value in values if value in _offer_legacy_values()]
    clauses: list[str] = []
    params: list[Any] = []
    if dynamic:
        clauses.append(
            "p.eligible IS TRUE AND p.kind IN ('free_trial', 'discount', 'other_promo') "
            "AND p.offer_key = ANY(%s)"
        )
        params.append(dynamic)
    if legacy:
        clauses.append("p.legacy_filter_values && %s::text[]")
        params.append(legacy)
    if not clauses:
        return "FALSE", []
    relation = _promotion_table()
    return (
        f"EXISTS (SELECT 1 FROM {relation} p "
        f"WHERE p.account_id = {account_ref} AND ({' OR '.join(clauses)}))",
        params,
    )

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


def _offer_filter_values(filters: dict[str, str]) -> list[str]:
    return _promotion_offer_values(filters)


def _plus_plan_predicate(expression: str) -> str:
    """Plus 视图与套餐筛选均兼容历史 Plus 标记，排除 free 变体。"""
    return f"(strpos(({expression}), 'plus') > 0 AND strpos(({expression}), 'free') = 0)"


def _account_facet_predicates(
    plan: str, filters: dict[str, str], expressions: dict[str, str], *,
    account_ref: str = "a.id",
    snapshot_presence_ref: str = "a.account_snapshot_presence",
    password_facts: bool = False,
) -> list[tuple[str, str, list[Any]]]:
    """生成带列名的筛选条件，方便统计时仅跳过当前列。"""
    predicates: list[tuple[str, str, list[Any]]] = []
    plans = _filter_values(plan)
    if plans:
        expression = expressions["plan"]
        predicate = f"({expression}) = ANY(%s)"
        params: list[Any] = [plans]
        if "plus" in plans:
            predicate = f"({predicate} OR {_plus_plan_predicate(expression)})"
        predicates.append(("plan", predicate, params))
    for key, expression in expressions.items():
        if key in {"plan", "promotion"}:
            continue
        values = _filter_values(filters.get(key))
        if values:
            if key == "password" and password_facts:
                # 本地有无密码与远端需改密是正交事实，不为 has/none 计算额外状态。
                if {"has", "none"}.issubset(values):
                    predicate = "TRUE"
                else:
                    choices = []
                    if "has" in values:
                        choices.append("a.account_has_password IS TRUE")
                    if "none" in values:
                        choices.append("a.account_has_password IS NOT TRUE")
                    if "change_required" in values:
                        choices.append("a.account_password_change_required IS TRUE")
                    predicate = "(" + " OR ".join(choices) + ")" if choices else "FALSE"
                predicates.append((key, predicate, []))
            else:
                predicate = f"string_to_array(({expression}), ',') && %s::text[]" if key == "password" else f"({expression}) = ANY(%s)"
                predicates.append((key, predicate, [values]))
    promotions = _filter_values(filters.get("promotion") or filters.get("trial"))
    if promotions:
        values = _promotion_filter_values(filters)
        offers = _offer_filter_values(filters)
        categories = [value for value in values if value not in offers and value != "all_none"]
        parts = []
        params = []
        if categories:
            parts.append(f"({expressions['promotion']}) = ANY(%s)")
            params.append(categories)
        if "all_none" in values:
            parts.append(f"{snapshot_presence_ref} = 'none'")
        if offers:
            predicate, predicate_params = _promotion_offer_predicate(offers, account_ref)
            parts.append(predicate)
            params.extend(predicate_params)
        predicates.append(("promotion", f"({' OR '.join(parts)})", params))
    return predicates


def _selected_promotion_match(
    filters: dict[str, str], expressions: dict[str, str], account_ref: str,
) -> tuple[str, list[Any]]:
    """把已选优惠谓词提早投影，避免 VALUES fanout 重复执行 EXISTS。"""
    for key, predicate, params in _account_facet_predicates(
        "", filters, expressions, account_ref=account_ref,
    ):
        if key == "promotion":
            return predicate, params
    return "TRUE", []


def _promotion_dynamic_facet_sql(
    *,
    selected_values: list[str],
    selected_legacy_values: list[str],
    other_predicates: list[str],
    other_params: list[Any],
    include_latest: bool = False,
) -> tuple[str, list[Any]]:
    """生成动态优惠与全套餐无优惠分面，跨国家按账号和组合键去重。"""
    table = _promotion_table()
    eligible_kinds = "('free_trial', 'discount', 'other_promo')"
    where = [f"p.eligible IS TRUE", f"p.kind IN {eligible_kinds}", *other_predicates]
    latest_column = ", NULL::text AS latest" if include_latest else ""
    sql = f"""
        UNION ALL
        SELECT 'promotion'::text AS facet,
               p.offer_key AS value,
               COUNT(DISTINCT b.__account_id) AS count{latest_column},
               MAX(p.plan) AS offer_plan,
               MAX(p.kind) AS offer_kind,
               MAX(p.discount_percentage) AS offer_percentage,
               MAX(p.duration_num_periods) AS offer_periods,
               MAX(p.duration_period) AS offer_period
          FROM base b
          JOIN {table} p ON p.account_id = b.__account_id
         WHERE {' AND '.join(where)}
         GROUP BY p.offer_key
        UNION ALL
        SELECT 'promotion'::text AS facet,
               'all_none'::text AS value,
               COUNT(*) AS count{latest_column},
               NULL::text AS offer_plan,
               NULL::text AS offer_kind,
               NULL::numeric AS offer_percentage,
               NULL::numeric AS offer_periods,
               NULL::text AS offer_period
          FROM base b
         WHERE b.__snapshot_presence = 'none'
           AND {' AND '.join(other_predicates) if other_predicates else 'TRUE'}
        HAVING COUNT(*) > 0
    """
    # 其他条件分别用于动态优惠和全套餐无优惠计数，选中旧细项时还会再次出现。
    # 返回参数必须严格按照 SQL 占位符出现的顺序排列。
    params: list[Any] = [*other_params, *other_params]
    if selected_values:
        sql += f"""
        UNION ALL
        SELECT 'promotion'::text AS facet,
               p.offer_key AS value,
               0::bigint AS count{latest_column},
               MAX(p.plan) AS offer_plan,
               MAX(p.kind) AS offer_kind,
               MAX(p.discount_percentage) AS offer_percentage,
               MAX(p.duration_num_periods) AS offer_periods,
               MAX(p.duration_period) AS offer_period
          FROM {table} p
         WHERE p.eligible IS TRUE
           AND p.kind IN {eligible_kinds}
           AND p.offer_key = ANY(%s)
         GROUP BY p.offer_key
        """
        params.append(selected_values)
    if selected_legacy_values:
        sql += f"""
        UNION ALL
        SELECT 'promotion'::text AS facet,
               legacy.value AS value,
               COUNT(DISTINCT b.__account_id) AS count{latest_column},
               NULL::text AS offer_plan,
               NULL::text AS offer_kind,
               NULL::numeric AS offer_percentage,
               NULL::numeric AS offer_periods,
               NULL::text AS offer_period
          FROM base b
          JOIN {table} p ON p.account_id = b.__account_id
          CROSS JOIN LATERAL unnest(p.legacy_filter_values) AS legacy(value)
         WHERE legacy.value = ANY(%s)
           AND {' AND '.join(other_predicates) if other_predicates else 'TRUE'}
         GROUP BY legacy.value
        UNION ALL
        SELECT 'promotion'::text, value, 0::bigint{latest_column},
               NULL::text, NULL::text, NULL::numeric, NULL::numeric, NULL::text
          FROM unnest(%s::text[]) AS selected(value)
        """
        params.extend((selected_legacy_values, *other_params, selected_legacy_values))
    return sql, params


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


def compile_account_predicates(
    archived: str,
    plan: str,
    q: str,
    date_from: str,
    date_to: str,
    filters: dict[str, str],
    *,
    team_scope: str = "all",
    plus_scope: str = "all",
    exclude_sales: bool = False,
    scope: AccountQueryScope = AccountQueryScope(),
) -> tuple[list[str], list[Any]]:
    where: list[str] = []
    params: list[Any] = []
    archived = _text(archived).lower()
    if archived in {"1", "true", "yes", "only"}:
        where.append("a.archived IS TRUE")
    elif archived not in {"all", "include"}:
        where.append("a.archived IS FALSE")
    active_scope = (archived not in {"1", "true", "yes", "only", "all", "include"}
                    and plus_scope == "non_plus" and team_scope == "non_team")
    if exclude_sales or active_scope:
        # 活跃列表与批量查询共用销售排除；批量范围不受 Plus、Team 或归档限制。
        # local 是内置本机来源；远端来源的相同账号 ID 不能影响本机范围。
        sales_items = postgres_store.qualified("sales_items")
        if scope.sales_available:
            where.append(
                f"NOT EXISTS (SELECT 1 FROM {sales_items} sale_item"
                " WHERE sale_item.source_id='local' AND sale_item.account_id=a.id"
                " AND sale_item.sync_status<>'released')"
            )
    if plus_scope != "all":
        plus = _plus_plan_predicate(_ACCOUNT_PLAN_VALUE)
        where.append(plus if plus_scope == "plus" else f"NOT {plus}")
    if team_scope != "all":
        joined = (
            f"EXISTS (SELECT 1 FROM {postgres_store.qualified('team_members')} team_member"
            " WHERE team_member.membership_state='joined' AND (team_member.account_id=a.id OR ("
            "team_member.account_id IS NULL AND btrim(COALESCE(a.email,''))<>''"
            " AND lower(btrim(COALESCE(team_member.email,'')))=lower(btrim(COALESCE(a.email,'')))"
            f" AND NOT EXISTS (SELECT 1 FROM {_q(record_store.ACCOUNTS)} duplicate"
            " WHERE duplicate.id<>a.id"
            " AND lower(btrim(COALESCE(duplicate.email,'')))=lower(btrim(COALESCE(a.email,'')))))))"
            if scope.team_available else "FALSE"
        )
        where.append(joined if team_scope == "team" else f"NOT ({joined})")
    for term in parse_account_search(q):
        if term.field == "method":
            predicate, predicate_params = _registration_driver_matches(REGISTRATION_DRIVERS[term.value])
            where.append(predicate)
            params.extend(predicate_params)
        elif term.field == "region":
            where.append("a.account_registration_region = %s")
            params.append(term.value)
        elif term.field == "id":
            where.append("CAST(a.id AS TEXT) = %s")
            params.append(term.value)
        elif term.field == "registration_date":
            start, end = parse_registration_date_range(term.value)
            cohort_source = _registration_cohort_source_sql(date_range=(start, end))
            where.append(
                f"""EXISTS (
                    SELECT 1
                      FROM ({cohort_source}) registration_cohort
                     WHERE registration_cohort.account_id = a.id
                )"""
            )
            params.extend((start, end))
        else:
            # 只搜索列表可安全展示的固定字段；不要把整段 JSONB 或凭证纳入 ILIKE。
            columns = {
                "email": "a.email", "name": "a.account_user_name",
                "source": "COALESCE(a.email_source, '')", "note": "a.account_note",
            }
            expression = columns.get(term.field) or (
                "concat_ws(' ', "
                "CAST(a.id AS TEXT), a.email, a.account_user_name, "
                "COALESCE(a.email_source, ''), a.account_note"
                ")"
            )
            where.append(f"{expression} ILIKE %s")
            literal = term.value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            params.append(f"%{literal}%")
    if date_from:
        raw_from = date_from[:10]
        try:
            datetime.strptime(raw_from, "%Y-%m-%d")
        except ValueError:
            where.append("a.account_created_date::text >= %s")
        else:
            where.append("a.account_created_date >= %s::date")
        params.append(raw_from)
    if date_to:
        raw_to = date_to[:10]
        try:
            datetime.strptime(raw_to, "%Y-%m-%d")
        except ValueError:
            where.append("a.account_created_date::text <= %s")
        else:
            where.append("a.account_created_date <= %s::date")
        params.append(raw_to)

    value = _text(filters.get("id"))
    if value:
        where.append("CAST(a.id AS TEXT) ILIKE %s")
        params.append(f"%{value.lstrip('#')}%")
    value = _text(filters.get("email"))
    if value:
        where.append("(a.email ILIKE %s OR a.account_user_name ILIKE %s)")
        params.extend((f"%{value}%", f"%{value}%"))
    for _key, predicate, values in _account_facet_predicates(plan, filters, _account_facet_expressions(), password_facts=True):
        where.append(predicate)
        params.extend(values)
    return where, params
