# -*- coding: utf-8 -*-
"""管理后台只读仓储。

这里是 WebUI 列表、facets、revision 和总览聚合的唯一入口。业务写入仍由 db.py 和
各领域 service 负责；读仓储绝不扫描兼容文件，也不在 GET 请求中同步数据。
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import threading
import time
from datetime import datetime
from dataclasses import dataclass, field
from typing import Any

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store, records as record_store
from core.storage.account_dates import account_created_date_sql
from core.storage.task_query_context import MISSING_SCHEMA_ERRORS, readonly_task_query
from core.accounts.search import REGISTRATION_DRIVERS, parse_account_search, parse_registration_date_range
from core.accounts.password_status import PASSWORD_CHANGE_CODES, PASSWORD_CHANGE_MESSAGE, password_auth_status
from core.operations.presentation import UNCONFIRMED_RESULT_STATUSES, public_result_status, public_result_status_sql


@dataclass(frozen=True)
class PageRequest:
    page: int = 1
    page_size: int = 20
    filters: dict[str, str] = field(default_factory=dict)

    @property
    def limit(self) -> int:
        return max(1, min(500, int(self.page_size or 20)))

    @property
    def offset(self) -> int:
        return (max(1, int(self.page or 1)) - 1) * self.limit


def _connect():
    if not readonly_task_query():
        record_store.init()
    return postgres_store.connect(row_factory=dict_row)


def _q(spec: record_store.TableSpec) -> str:
    return postgres_store.qualified(spec.name)


def _text(value: Any) -> str:
    return str(value or "").strip()


_ACCOUNT_FACET_CACHE: dict[tuple, tuple[float, tuple[int, str, int, str, str], dict]] = {}
_ACCOUNT_FACET_CACHE_LOCK = threading.RLock()
_ACCOUNT_FACET_CACHE_MAX = 128
_ACCOUNT_FACET_CACHE_TTL = 15.0


def clear_account_facet_cache() -> None:
    """清空账号列表分面统计缓存。"""
    with _ACCOUNT_FACET_CACHE_LOCK:
        _ACCOUNT_FACET_CACHE.clear()


_PROGRESS_BATCHES_CACHE: dict[tuple, tuple[float, tuple[int, str, int], list[dict]]] = {}
_PROGRESS_BATCHES_CACHE_LOCK = threading.RLock()
_PROGRESS_BATCHES_CACHE_MAX = 16
_PROGRESS_BATCHES_CACHE_TTL = 60.0


def clear_progress_batches_cache() -> None:
    """清空注册批次目录摘要缓存。"""
    with _PROGRESS_BATCHES_CACHE_LOCK:
        _PROGRESS_BATCHES_CACHE.clear()


def _job_revision_fingerprint(rows: list[dict]) -> list[tuple]:
    """提取任务列表/批次可见状态窄指纹，避免对整批大字典做 sort_keys 序列化。"""
    return [
        (
            row.get("id"),
            row.get("updated_at"),
            row.get("status"),
            row.get("display_status"),
            row.get("retryable"),
            row.get("retry_action"),
            row.get("account_id"),
            row.get("email"),
            row.get("progress_stage"),
            row.get("operation_run_id"),
            row.get("diagnostic_revision"),
            row.get("diagnostic_state"),
            row.get("slot_retry_count"),
        )
        for row in rows
    ]


_SUB2API_ID_SQL = """
COALESCE(NULLIF(BTRIM(CASE
    WHEN jsonb_typeof(a.data->'extra_json') = 'object'
        THEN (a.data->'extra_json')->>'sub2api_account_id'
    WHEN jsonb_typeof(a.data->'extra_json') = 'string'
         AND LEFT(BTRIM(a.data->>'extra_json'), 1) = '{'
        THEN ((a.data->>'extra_json')::jsonb)->>'sub2api_account_id'
    ELSE NULL
END), ''), NULLIF(BTRIM(c.data->>'sub2api_account_id'), ''))
"""

# 沿用历史导出语义：下载、已确认上传或远端关联任一事实成立即计入。
_CODEX_EXPORTED_SQL = f"""
(
    c.exported_count > 0
    OR COALESCE(NULLIF(c.data->>'sub2_uploaded_count', '')::BIGINT, 0) > 0
    OR NULLIF(BTRIM({_SUB2API_ID_SQL}), '') IS NOT NULL
)
"""


def _facet_dict(rows: list[dict]) -> dict[str, list[dict]]:
    # 需改密是附加事实，本地已保存/未保存的原筛选与计数继续保留。
    expanded = []
    for row in rows:
        if row.get("facet") == "password":
            expanded.extend({**row, "value": value} for value in str(row.get("value") or "").split(","))
        else:
            expanded.append(row)
    grouped: dict[str, dict[str, dict]] = {}
    for row in expanded:
        facet = str(row.get("facet") or "")
        value = str(row.get("value") or "").strip().lower()
        if not facet or not value:
            continue
        item = grouped.setdefault(facet, {}).setdefault(
            value, {"value": value, "count": 0},
        )
        item["count"] += int(row.get("count") or 0)
        if facet == "promotion" and value.startswith("offer_v1_"):
            offer_row = {
                "plan": row.get("offer_plan") or row.get("plan"),
                "kind": row.get("offer_kind") or row.get("kind"),
                "discount_percentage": row.get("offer_percentage"),
                "duration_num_periods": row.get("offer_periods"),
                "duration_period": row.get("offer_period"),
            }
            from core.storage.accounts import promotion_offers
            item["label"] = promotion_offers.offer_label(offer_row)
            item["group"] = str(offer_row.get("plan") or "").strip().lower()
    result = {}
    for facet, values in grouped.items():
        items = list(values.values())
        items.sort(key=lambda item: (-int(item["count"]), str(item["value"])))
        result[facet] = items
    return result


def _revision(total: int, latest: Any, visible_state: Any = None) -> str:
    """生成不会漏掉同一秒内连续更新的列表版本号。

    业务表里的 ``updated_at`` 仍有一部分历史写法只有秒级精度。只使用
    ``COUNT + MAX(updated_at)`` 时，queued -> running -> success 如果发生在同一秒，
    前端会误判为没有变化。当前页本来就已经读进内存，顺手对可见状态做短签名，
    不增加 SQL，也不随全表规模增长。
    """
    base = f"{int(total)}:{str(latest or '')}"
    if visible_state is None:
        return base
    payload = json.dumps(
        visible_state,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return f"{base}:{hashlib.sha1(payload.encode('utf-8')).hexdigest()[:12]}"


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
    aliases = {
        "eligible": ["free_trial"],
        "ineligible": ["none"],
        "discount": ["half_price", "other_discount"],
    }
    return list(dict.fromkeys(item for value in raw for item in aliases.get(value, [value])))


def _promotion_offer_values(filters: dict[str, str]) -> list[str]:
    from core.accounts.query import is_promotion_offer_key

    return [
        value for value in _promotion_filter_values(filters)
        if is_promotion_offer_key(value) or value in _offer_legacy_values()
    ]


def _dynamic_offer_filter_values(filters: dict[str, str]) -> list[str]:
    from core.accounts.query import is_promotion_offer_key

    return [
        value for value in _promotion_filter_values(filters)
        if is_promotion_offer_key(value)
    ]


def _offer_legacy_values() -> frozenset[str]:
    from core.accounts.query import PROMOTION_OFFER_VALUES

    return frozenset(PROMOTION_OFFER_VALUES)


def _promotion_offer_predicate(
    values: list[str], account_ref: str,
) -> tuple[str, list[Any]]:
    """按投影列匹配动态 key 和兼容的旧套餐细项。"""
    from core.accounts.query import is_promotion_offer_key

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
    return f"""CASE {_account_registration_driver_sql(fallback_driver_sql=fallback_driver_sql)}
        WHEN 'roxy' THEN 'roxy'
        WHEN 'roxy_oss' THEN 'roxy_oss'
        WHEN 'protocol' THEN 'protocol'
        WHEN 'protocol_oss' THEN 'protocol_oss'
        WHEN 'protocol_oss_2' THEN 'protocol_oss_2'
        WHEN 'sentinel_rs' THEN 'sentinel_rs'
        WHEN 'cloakbrowser' THEN 'cloakbrowser'
        ELSE 'unknown'
    END"""


# 额度类型取自界面正在展示的窗口；查询失败时仍使用保留的成功快照。
# 仅在没有窗口时按单元格的优先级区分查询状态，不依赖可能残留的 quota_type。
def _account_quota_value_sql(metadata_ref: str | None = None) -> str:
    """额度元数据一次解包，分面基集可复用同一次密码元数据读取。"""
    ref = metadata_ref or "quota_meta"
    expression = f"""COALESCE((
    SELECT string_agg(q.kind, '+' ORDER BY CASE q.kind
        WHEN 'five_hour' THEN 0 WHEN 'daily' THEN 1 WHEN 'weekly' THEN 2
        WHEN 'monthly' THEN 3 WHEN 'custom' THEN 4 ELSE 5 END)
    FROM (
        SELECT DISTINCT CASE LOWER(w.value->>'kind')
            WHEN 'five_hour' THEN 'five_hour' WHEN 'daily' THEN 'daily'
            WHEN 'weekly' THEN 'weekly' WHEN 'monthly' THEN 'monthly'
            WHEN 'custom' THEN 'custom' ELSE 'other' END AS kind
        FROM jsonb_array_elements(CASE
            WHEN jsonb_typeof({ref}.quota_windows) = 'array'
                THEN {ref}.quota_windows ELSE '[]'::jsonb END) AS w(value)
        WHERE w.value NOT IN ('null'::jsonb, 'false'::jsonb, '0'::jsonb, '\"\"'::jsonb)
    ) q
), CASE
    WHEN LOWER(COALESCE({ref}.quota_status, '')) IN ('queued', 'running')
        OR LOWER(COALESCE(a.plan_check_status, '')) IN ('queued', 'running') THEN 'pending'
    WHEN LOWER(COALESCE({ref}.quota_status, '')) = 'failed' THEN 'failed'
    WHEN LOWER(COALESCE({ref}.quota_status, '')) = 'success' THEN 'empty'
    ELSE 'unqueried' END)"""
    if metadata_ref:
        return expression
    return (f"(SELECT {expression} FROM jsonb_to_record(a.data) AS {ref}("
            "quota_windows jsonb, quota_status text))")


_ACCOUNT_QUOTA_VALUE = _account_quota_value_sql()


def _account_password_change_required_sql(metadata_ref: str | None = None) -> str:
    """与密码结果展示使用相同历史兼容规则，避免筛选和单元格不一致。"""
    codes = ", ".join(f"'{code}'" for code in PASSWORD_CHANGE_CODES)
    ref = metadata_ref or "password_meta"
    def required(field: str) -> str:
        value = f"COALESCE({ref}.{field}, '')"
        return f"(LOWER(BTRIM({value})) IN ({codes}) OR strpos({value}, '{PASSWORD_CHANGE_MESSAGE}') > 0)"
    # data 可含较大的会话与历史记录；一次解包三个字段，避免每次 ->> 都重复解压 TOAST。
    expression = f"""(COALESCE({ref}.last_password_auth_status, '') = 'change_required'
        OR (NOT (COALESCE({ref}.last_password_auth_status, '') IN ('verified', 'accepted')
                     AND {ref}.last_auth_error_code IS NOT NULL
                     AND {ref}.last_auth_error_code = '')
            AND ({required('last_auth_error_code')} OR {required('live_check_error')})))"""
    if metadata_ref:
        return expression
    return f"""(SELECT {expression} FROM jsonb_to_record(a.data) AS {ref}(
        last_password_auth_status text, last_auth_error_code text, live_check_error text))"""


def _account_facet_metadata_join_sql() -> str:
    return """ CROSS JOIN LATERAL jsonb_to_record(a.data) AS __account_meta(
        last_password_auth_status text, last_auth_error_code text, live_check_error text,
        quota_windows jsonb, quota_status text)"""


def _account_facet_expressions(*, fallback_driver_sql: str | None = None,
                               metadata_ref: str | None = None) -> dict[str, str]:
    """列表筛选和选项统计共用同一组账号状态投影。"""
    return {
        "source": "LOWER(COALESCE(a.email_source, ''))",
        "registration_driver": _account_registration_driver_filter_sql(
            fallback_driver_sql=fallback_driver_sql,
        ),
        "token": _ACCOUNT_TOKEN_STATE,
        "password": (f"(CASE WHEN {_ACCOUNT_PASSWORD_PRESENT} THEN 'has' ELSE 'none' END"
                     f" || CASE WHEN {_account_password_change_required_sql(metadata_ref)} THEN ',change_required' ELSE '' END)"),
        "plan": _ACCOUNT_PLAN_VALUE,
        "quota": _account_quota_value_sql(metadata_ref) if metadata_ref else _ACCOUNT_QUOTA_VALUE,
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


def _compile_account_predicates(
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
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s)", (sales_items,))
            sales_available = cur.fetchone()[0] is not None
        if sales_available:
            where.append(
                f"NOT EXISTS (SELECT 1 FROM {sales_items} sale_item"
                " WHERE sale_item.source_id='local' AND sale_item.account_id=a.id"
                " AND sale_item.sync_status<>'released')"
            )
    if plus_scope != "all":
        plus = _plus_plan_predicate(_ACCOUNT_PLAN_VALUE)
        where.append(plus if plus_scope == "plus" else f"NOT {plus}")
    if team_scope != "all":
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s)", (postgres_store.qualified("team_members"),))
            available = cur.fetchone()[0] is not None
        joined = (
            f"EXISTS (SELECT 1 FROM {postgres_store.qualified('team_members')} team_member"
            " WHERE team_member.membership_state='joined' AND (team_member.account_id=a.id OR ("
            "team_member.account_id IS NULL AND btrim(COALESCE(a.email,''))<>''"
            " AND lower(btrim(COALESCE(team_member.email,'')))=lower(btrim(COALESCE(a.email,'')))"
            f" AND NOT EXISTS (SELECT 1 FROM {_q(record_store.ACCOUNTS)} duplicate"
            " WHERE duplicate.id<>a.id"
            " AND lower(btrim(COALESCE(duplicate.email,'')))=lower(btrim(COALESCE(a.email,'')))))))"
            if available else "FALSE"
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
    for _key, predicate, values in _account_facet_predicates(plan, filters, _account_facet_expressions()):
        where.append(predicate)
        params.extend(values)
    return where, params


def _account_where(archived, plan, q, date_from, date_to, filters, *, team_scope="all", plus_scope="all"):
    """旧 URL 参数与批量选择统一到同一个查询契约。"""
    from core.accounts.query import compile_query, from_legacy
    spec = from_legacy(archived=archived, team_scope=team_scope, plus_scope=plus_scope, plan=plan, q=q, date_from=date_from,
                       date_to=date_to, filters=filters)
    sql, params = compile_query(spec, strict=False)
    return [sql], params


def _account_page_sql(
    accounts: str,
    selected: str,
    clause: str,
    request: PageRequest,
    *,
    total: int,
    plan: str,
    q: str,
    date_from: str,
    date_to: str,
) -> str:
    # 仅大集合的无业务筛选深页使用窄 ID；过滤首页等场景保留原查询计划。
    # total 复用本次精确统计，归档范围由原 clause 保留，不增加查询或缓存。
    narrow_page = (
        total >= 100000
        and request.offset > 0
        and request.offset * 10 >= total
        and not any((plan, q, date_from, date_to))
        and not any(_text(value) for value in request.filters.values())
    )
    if narrow_page:
        # MATERIALIZED 保证宽 JSON/历史注册信息只在 LIMIT 后投影。
        return (
            f"WITH account_page_ids AS MATERIALIZED (SELECT a.id FROM {accounts} a{clause}"
            " ORDER BY a.id DESC LIMIT %s OFFSET %s) "
            f"SELECT {selected} FROM {accounts} a"
            " JOIN account_page_ids AS page_ids ON page_ids.id = a.id ORDER BY a.id DESC"
        )
    return f"SELECT {selected} FROM {accounts} a{clause} ORDER BY a.id DESC LIMIT %s OFFSET %s"


def account_query_facets(spec: dict, *, exclude_sales: bool = False) -> dict:
    """批量创建页按需读取窄列选项，共用列表的自排除列语义。"""
    from core.accounts.query import normalize_query
    normalized = normalize_query(spec)
    filters = {key: ",".join(value) if isinstance(value, list) else value for key, value in normalized["filters"].items()}
    where, params = _compile_account_predicates(normalized["archived"], "", normalized["q"],
        normalized["date_from"], normalized["date_to"], {key: filters.get(key, "") for key in ("id", "email")},
        team_scope=normalized["team_scope"], plus_scope=normalized["plus_scope"], exclude_sales=exclude_sales)
    use_driver_cte = not (normalized["q"] or filters.get("id") or filters.get("email"))
    expressions = _account_facet_expressions(
        fallback_driver_sql="__lad.driver" if use_driver_cte else None,
        metadata_ref="__account_meta",
    )
    predicates = ["NULLIF(f.value, '') IS NOT NULL"]
    predicate_specs = _account_facet_predicates(
        ",".join(normalized["plan"]), filters, {key: f"b.{key}" for key in expressions},
        account_ref="b.__account_id",
        snapshot_presence_ref="b.__snapshot_presence",
    )
    for key, predicate, values in predicate_specs:
        if key == "promotion":
            predicates.append("(f.facet = %s OR b.__promotion_matches)")
            params.append(key)
        else:
            predicates.append(f"(f.facet = %s OR ({predicate}))")
            params.extend((key, *values))
    promotion_match, promotion_params = _selected_promotion_match(
        filters, expressions, "a.id",
    )
    columns = ", ".join(f"{expression} AS {key}" for key, expression in expressions.items())
    columns += f", ({promotion_match}) AS __promotion_matches"
    columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
    facet_values = ", ".join(f"('{key}',b.{key})" for key in expressions)
    dynamic_predicates = [
        predicate for key, predicate, _values in predicate_specs if key != "promotion"
    ]
    dynamic_params = [
        value for key, _predicate, values in predicate_specs if key != "promotion" for value in values
    ]
    dynamic_sql, dynamic_offer_params = _promotion_dynamic_facet_sql(
        selected_values=_dynamic_offer_filter_values(filters),
        selected_legacy_values=[
            value for value in _promotion_offer_values(filters)
            if value in _offer_legacy_values()
        ],
        other_predicates=dynamic_predicates,
        other_params=dynamic_params,
    )
    static_columns = (
        "NULL::text AS offer_plan, NULL::text AS offer_kind, "
        "NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods, "
        "NULL::text AS offer_period"
    )
    driver_cte_prefix = f"{_latest_account_drivers_cte_sql()}, " if use_driver_cte else ""
    driver_join = " LEFT JOIN __latest_account_drivers __lad ON __lad.account_id = a.id" if use_driver_cte else ""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL jit = off")
        cur.execute(f"""WITH {driver_cte_prefix}base AS MATERIALIZED (SELECT {columns}
            FROM {_q(record_store.ACCOUNTS)} a{driver_join}{_account_facet_metadata_join_sql()}
            WHERE {' AND '.join(where) or 'TRUE'})
            SELECT f.facet,f.value,COUNT(*) AS count,{static_columns} FROM base b
            CROSS JOIN LATERAL (VALUES {facet_values}) AS f(facet,value)
            WHERE {' AND '.join(predicates)} GROUP BY f.facet,f.value
            {dynamic_sql}""", (*promotion_params, *params, *dynamic_offer_params))
        return _facet_dict(cur.fetchall())


def account_query_count(spec: dict, *, exclude_sales: bool = False) -> int:
    """与列表同一套谓词，只返回命中总数，供批量创建页显示实时范围。"""
    from core.accounts.query import compile_query
    try:
        sql, params = compile_query(spec, strict=False, exclude_sales=exclude_sales)
    except Exception:
        return 0
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS count FROM {_q(record_store.ACCOUNTS)} a WHERE {sql}", params)
        row = cur.fetchone()
        if not row:
            return 0
        value = row.get("count") if isinstance(row, dict) else row[0]
        return int(value or 0)


def _account_list_grouped_facets_eligible(
    *, archived: str, plan: str, q: str, date_from: str, date_to: str,
    filters: dict[str, str],
) -> bool:
    """Use the measured shape only for canonical unfiltered list scopes."""
    return (
        archived in {"0", "all"}
        and not any((plan, q, date_from, date_to))
        and not any(filters.values())
    )


def _account_list_grouped_facets_sql(
    accounts: str, base_clause: str, base_params: list[Any],
) -> tuple[str, list[Any]]:
    """Aggregate unchanged unfiltered facet projections without VALUES fanout."""
    expressions = _account_facet_expressions(
        fallback_driver_sql="__lad.driver", metadata_ref="__account_meta",
    )
    dimensions = tuple(expressions)
    columns = ", ".join(
        f"{expression} AS {key}" for key, expression in expressions.items()
    )
    columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
    gated = ", ".join(
        f"CASE WHEN TRUE THEN NULLIF(m.{dimension}, '') END AS __a2_dim_{index}"
        for index, dimension in enumerate(dimensions)
    )
    facet_cases = " ".join(
        f"WHEN GROUPING(__a2_dim_{index}) = 0 THEN '{dimension}'::text"
        for index, dimension in enumerate(dimensions)
    )
    value_cases = " ".join(
        f"WHEN GROUPING(__a2_dim_{index}) = 0 THEN __a2_dim_{index}"
        for index in range(len(dimensions))
    )
    grouping_sets = ", ".join(
        f"(__a2_dim_{index})" for index in range(len(dimensions))
    )
    sql = f"""WITH {_latest_account_drivers_cte_sql()}, base AS MATERIALIZED (
        SELECT {columns} FROM {accounts} a
          LEFT JOIN __latest_account_drivers __lad ON __lad.account_id = a.id
          {_account_facet_metadata_join_sql()}{base_clause}
    ), __a2_matches AS NOT MATERIALIZED (
        SELECT b.* FROM base b
    ), __a2_gated AS NOT MATERIALIZED (
        SELECT {gated} FROM __a2_matches m
    ), __a2_grouped AS (
        SELECT CASE {facet_cases} END AS facet,
               CASE {value_cases} END AS value,
               COUNT(*) AS count
          FROM __a2_gated
         GROUP BY GROUPING SETS ({grouping_sets})
    )
    SELECT facet, value, count FROM __a2_grouped WHERE value IS NOT NULL"""
    sql = sql.replace(
        "SELECT facet, value, count FROM __a2_grouped WHERE value IS NOT NULL",
        """SELECT facet, value, count,
                      NULL::text AS offer_plan, NULL::text AS offer_kind,
                      NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods,
                      NULL::text AS offer_period
                 FROM __a2_grouped WHERE value IS NOT NULL""",
    )
    dynamic_sql, dynamic_params = _promotion_dynamic_facet_sql(
        selected_values=[],
        selected_legacy_values=[],
        other_predicates=[],
        other_params=[],
    )
    return sql + dynamic_sql, [*base_params, *dynamic_params]


def _list_account_facet_query(
    accounts: str, request: PageRequest, *, archived: str, plan: str, q: str,
    date_from: str, date_to: str, clause: str, params: list[Any],
    page_projection: str = "",
    team_scope: str = "all",
    plus_scope: str = "all",
) -> tuple[str, list[Any], bool]:
    base_where, facet_params = _account_where(
        archived, "", q, date_from, date_to,
        {key: request.filters.get(key, "") for key in ("id", "email")},
        team_scope=team_scope, plus_scope=plus_scope,
    )
    base_clause = f" WHERE {' AND '.join(base_where)}" if base_where else ""
    if page_projection and _account_password_combined_facets_eligible(
        request, plan=plan, q=q, date_from=date_from, date_to=date_to,
    ):
        sql, values = _account_password_combined_facets_sql(
            accounts, request, base_clause, facet_params, page_projection,
        )
        return sql, values, True
    # 搜索结果与分面基集相同时，共用已物化的匹配账号，避免再次运行搜索谓词。
    share_search_scope = bool(q) and clause == base_clause and params == facet_params
    if _account_list_grouped_facets_eligible(
        archived=archived, plan=plan, q=q, date_from=date_from, date_to=date_to,
        filters=request.filters,
    ):
        facet_sql, facet_params = _account_list_grouped_facets_sql(
            accounts, base_clause, facet_params,
        )
    else:
        use_driver_cte = not (q or request.filters.get("id") or request.filters.get("email"))
        expressions = _account_facet_expressions(
            fallback_driver_sql="__lad.driver" if use_driver_cte else None,
            metadata_ref="__account_meta",
        )
        facet_columns = ", ".join(f"{expression} AS {key}" for key, expression in expressions.items())
        promotion_match, promotion_params = _selected_promotion_match(
            request.filters, expressions, "a.id",
        )
        facet_columns += f", ({promotion_match}) AS __promotion_matches"
        facet_columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
        latest_column = ""
        if share_search_scope:
            facet_columns += ", a.updated_at"
            latest_column = ", NULL::text AS latest"
            if page_projection:
                facet_columns += ", a.id"
        facet_values = ", ".join(f"('{key}', b.{key})" for key in expressions)
        facet_where = ["NULLIF(f.value, '') IS NOT NULL"]
        predicate_specs = _account_facet_predicates(
            plan, request.filters, {key: f"b.{key}" for key in expressions},
            account_ref="b.__account_id",
            snapshot_presence_ref="b.__snapshot_presence",
        )
        for key, predicate, values in predicate_specs:
            if key == "promotion":
                facet_where.append("(f.facet = %s OR b.__promotion_matches)")
                facet_params.append(key)
            else:
                facet_where.append(f"(f.facet = %s OR ({predicate}))")
                facet_params.extend((key, *values))
        dynamic_predicates = [
            predicate for key, predicate, _values in predicate_specs if key != "promotion"
        ]
        dynamic_params = [
            value for key, _predicate, values in predicate_specs if key != "promotion"
            for value in values
        ]
        dynamic_sql, dynamic_offer_params = _promotion_dynamic_facet_sql(
            selected_values=_dynamic_offer_filter_values(request.filters),
            selected_legacy_values=[
                value for value in _promotion_offer_values(request.filters)
                if value in _offer_legacy_values()
            ],
            other_predicates=dynamic_predicates,
            other_params=dynamic_params,
            include_latest=share_search_scope,
        )
        facet_params[:0] = promotion_params
        facet_params.extend(dynamic_offer_params)
        # 旧写法用 9 段 UNION ALL 重复扫描账号表，生产数据里的 extra_json 较大时，
        # facets 一项就要约 200 ms。这里先物化一次轻量投影，再展开各个维度聚合；
        # 复杂 JSON/正则表达式只计算一遍。每列统计保留其他列条件，仅忽略自身筛选；
        # 搜索、日期、ID、邮箱与归档范围始终生效，且不受当前页限制。
        driver_cte_prefix = f"{_latest_account_drivers_cte_sql()}, " if use_driver_cte else ""
        driver_join = " LEFT JOIN __latest_account_drivers __lad ON __lad.account_id = a.id" if use_driver_cte else ""
        facet_base = f"""WITH {driver_cte_prefix}base AS MATERIALIZED (
            SELECT {facet_columns} FROM {accounts} a{driver_join}
            {_account_facet_metadata_join_sql()}{base_clause}
        )"""
        facet_summary = f"""
            SELECT f.facet, f.value, COUNT(*) AS count{latest_column},
                   NULL::text AS offer_plan, NULL::text AS offer_kind,
                   NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods,
                   NULL::text AS offer_period
              FROM base b
              CROSS JOIN LATERAL (VALUES {facet_values}) AS f(facet, value)
             WHERE {' AND '.join(facet_where)}
             GROUP BY f.facet, f.value
        """
        if share_search_scope:
            facet_summary += (
                " UNION ALL SELECT NULL, NULL, COUNT(*), MAX(updated_at), "
                "NULL::text, NULL::text, NULL::numeric, NULL::numeric, NULL::text FROM base"
            )
        facet_summary += dynamic_sql
        facet_sql = f"{facet_base} {facet_summary}"
        if share_search_scope and page_projection:
            # 分页先从基集选取 ID，再读取宽字段和列表展示的历史注册驱动。
            # FULL JOIN 同时保留分页行与统计行，越界页也能收到完整统计。
            facet_sql = f"""{facet_base}, summary AS ({facet_summary}),
            page_ids AS MATERIALIZED (
                SELECT id FROM base ORDER BY id DESC LIMIT %s OFFSET %s
            )
            SELECT page.*, summary.*
              FROM (
                SELECT {page_projection}
                  FROM page_ids JOIN {accounts} a ON a.id = page_ids.id
              ) page
              FULL JOIN summary ON FALSE
             ORDER BY page.id DESC NULLS LAST
            """
            facet_params.extend((request.limit, request.offset))
    return facet_sql, facet_params, share_search_scope


def _read_account_memberships(account_ids, *, conn):
    """只读当前确认关系；尚未部署 Team 表时保持旧列表可读。"""
    from core.storage.teams.repository import get_account_memberships
    return get_account_memberships(account_ids, conn=conn)


def _attach_account_memberships(rows, *, conn):
    memberships = _read_account_memberships([row["id"] for row in rows], conn=conn)
    for row in rows:
        row["team_memberships"] = memberships.get(int(row["id"]), [])


def _account_password_shared_page_eligible(request: PageRequest, *, plan: str, q: str,
                                  date_from: str, date_to: str) -> bool:
    """仅密码列筛选复用匹配基集，不改变其他筛选的分页计划。"""
    return (
        not any((plan, q, date_from, date_to))
        and bool(_text(request.filters.get("password")))
        and all(key == "password" or not _text(value)
                for key, value in request.filters.items())
    )


def _account_password_combined_facets_eligible(request: PageRequest, **scope) -> bool:
    """仅需改密单列复用全范围密码事实，避免扩大高命中率筛选的投影。"""
    return (_filter_values(request.filters.get("password")) == ["change_required"]
            and _account_password_shared_page_eligible(request, **scope))


def _account_password_combined_facets_sql(
    accounts: str, request: PageRequest, base_clause: str, base_params: list[Any],
    page_projection: str,
) -> tuple[str, list[Any]]:
    """密码自排除统计读取全范围，其余分面只投影已匹配账号。"""
    password = _account_facet_expressions(metadata_ref="password_meta")["password"]
    expressions = {
        key: value for key, value in _account_facet_expressions(metadata_ref="quota_meta").items()
        if key != "password"
    }
    columns = ", ".join(f"{value} AS {key}" for key, value in expressions.items())
    columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
    values = ", ".join(f"('{key}', b.{key})" for key in expressions)
    static = ("NULL::text AS latest, NULL::text AS offer_plan, NULL::text AS offer_kind, "
              "NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods, NULL::text AS offer_period")
    dynamic, dynamic_params = _promotion_dynamic_facet_sql(
        selected_values=[], selected_legacy_values=[], other_predicates=[],
        other_params=[], include_latest=True,
    )
    sql = f"""WITH password_seed AS MATERIALIZED (
        SELECT a.id, a.updated_at, {password} AS password FROM {accounts} a
        CROSS JOIN LATERAL jsonb_to_record(a.data) AS password_meta(
            last_password_auth_status text, last_auth_error_code text, live_check_error text)
        {base_clause}
    ), matched AS MATERIALIZED (
        SELECT id, updated_at FROM password_seed
         WHERE string_to_array(password, ',') && %s::text[]
    ), base AS MATERIALIZED (
        SELECT {columns} FROM matched m JOIN {accounts} a ON a.id=m.id
        CROSS JOIN LATERAL jsonb_to_record(a.data) AS quota_meta(quota_windows jsonb, quota_status text)
    ), summary AS (
        SELECT 'password'::text AS facet, password AS value, COUNT(*) AS count, {static}
          FROM password_seed GROUP BY password
        UNION ALL
        SELECT f.facet, f.value, COUNT(*) AS count, {static} FROM base b
        CROSS JOIN LATERAL (VALUES {values}) AS f(facet,value)
         WHERE NULLIF(f.value, '') IS NOT NULL GROUP BY f.facet, f.value
        {dynamic}
        UNION ALL SELECT NULL, NULL, COUNT(*), MAX(updated_at),
                         NULL, NULL, NULL::numeric, NULL::numeric, NULL FROM matched
    ), page_ids AS MATERIALIZED (
        SELECT id FROM matched ORDER BY id DESC LIMIT %s OFFSET %s
    )
    SELECT page.*, summary.* FROM (
        SELECT {page_projection} FROM page_ids JOIN {accounts} a ON a.id=page_ids.id
    ) page FULL JOIN summary ON FALSE ORDER BY page.id DESC NULLS LAST"""
    return sql, [*base_params, ["change_required"], *dynamic_params, request.limit, request.offset]


def _account_password_page_sql(accounts: str, selected: str, clause: str) -> str:
    return f"""WITH matched AS MATERIALIZED (
        SELECT a.id, a.updated_at FROM {accounts} a{clause}
    ), summary AS (
        SELECT COUNT(*) AS __matched_total, MAX(updated_at) AS __matched_latest FROM matched
    ), page_ids AS MATERIALIZED (
        SELECT id FROM matched ORDER BY id DESC LIMIT %s OFFSET %s
    )
    SELECT page.*, summary.__matched_total, summary.__matched_latest
      FROM summary LEFT JOIN (
        SELECT {selected} FROM page_ids JOIN {accounts} a ON a.id=page_ids.id
      ) page ON TRUE ORDER BY page.id DESC NULLS LAST"""


def _account_password_page_result(result_rows: list[dict]) -> tuple[dict, list[dict]]:
    summary = result_rows[0]
    aggregate = {"total": summary["__matched_total"], "latest": summary["__matched_latest"]}
    rows = [{key: value for key, value in row.items()
             if key not in {"__matched_total", "__matched_latest"}}
            for row in result_rows if row["id"] is not None]
    return aggregate, rows


def list_accounts(
    request: PageRequest,
    *,
    archived: str = "0",
    team_scope: str = "all",
    plus_scope: str = "all",
    plan: str = "",
    q: str = "",
    date_from: str = "",
    date_to: str = "",
    include_facets: bool = True,
) -> dict:
    from core import db

    accounts = _q(record_store.ACCOUNTS)
    where, params = _account_where(archived, plan, q, date_from, date_to, request.filters,
                                 team_scope=team_scope, plus_scope=plus_scope)
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    # chatgpt_session 是恢复用的敏感完整响应，不进入管理列表查询。
    promoted = [
        "id",
        *(column for column in record_store.ACCOUNTS.promoted if column != "chatgpt_session"),
    ]
    selected = ", ".join(f"a.{postgres_store.quote_identifier(column)}" for column in promoted)
    safe_data = (
        "a.data - ARRAY['access_token','id_token','refresh_token','password','login_password',"
        "'registration_password','totp_secret','extra_json','copy_line','original_email_line']::text[] "
        f"|| jsonb_build_object('has_access_token', {_ACCOUNT_ACCESS_TOKEN_PRESENT}, "
        f"'has_account_password', {_ACCOUNT_PASSWORD_PRESENT}, 'totp_enabled', {_ACCOUNT_TOTP_PRESENT}, "
        f"'registration_driver', {_account_registration_driver_sql()})"
    )
    page_projection = f"{selected}, ({safe_data}) AS data"
    facets = {}
    if include_facets:
        facet_sql, facet_params, share_search_scope = _list_account_facet_query(
            accounts, request, archived=archived, plan=plan, q=q, date_from=date_from,
            date_to=date_to, clause=clause, params=params, page_projection=page_projection,
            team_scope=team_scope, plus_scope=plus_scope,
        )
    else:
        share_search_scope = False
    with _connect() as conn, conn.cursor() as cur:
        # 复杂投影的 JIT 编译成本较高，仅关闭当前账号读取事务的 JIT。
        cur.execute("SET LOCAL jit = off")
        if share_search_scope:
            cur.execute(facet_sql, facet_params)
            result_rows = cur.fetchall()
            page_rows = [row for row in result_rows if row["id"] is not None]
            summary_rows = [row for row in result_rows if row["id"] is None]
            aggregate = next(row for row in summary_rows if row["facet"] is None)
            total = int(aggregate["count"])
            facets = _facet_dict(summary_rows)
        elif _account_password_shared_page_eligible(
            request, plan=plan, q=q, date_from=date_from, date_to=date_to,
        ):
            cur.execute(_account_password_page_sql(accounts, page_projection, clause),
                        (*params, request.limit, request.offset))
            aggregate, page_rows = _account_password_page_result(cur.fetchall())
            total = int(aggregate["total"] or 0)
        else:
            cur.execute(f"SELECT COUNT(*) AS total, MAX(a.updated_at) AS latest, "
                        f"SUM(a.xmin::text::bigint) AS version FROM {accounts} a{clause}", params)
            aggregate = cur.fetchone()
            total = int(aggregate["total"] or 0)
            page_rows = []
            if total:
                cur.execute(
                    _account_page_sql(
                        accounts, page_projection, clause, request,
                        total=total, plan=plan, q=q, date_from=date_from, date_to=date_to,
                    ),
                    (*params, request.limit, request.offset),
                )
                page_rows = cur.fetchall()
        rows = [db.decorate_account(record_store.merge_row(record_store.ACCOUNTS, row)) for row in page_rows]
        _attach_account_memberships(rows, conn=conn)
        if include_facets and not share_search_scope:
            facet_cache_key = (
                postgres_store.schema_name(),
                str(archived),
                str(team_scope),
                str(plus_scope),
                str(plan or ""),
                str(q or ""),
                str(date_from or ""),
                str(date_to or ""),
                tuple(sorted(
                    (str(k), str(v))
                    for k, v in (request.filters or {}).items()
                    if str(v or "").strip()
                )),
            )
            # 自排除统计包括未命中当前列的账号；基础范围变化也必须失效。
            # xmin 版本合计覆盖同秒写入以及显式保留 updated_at 的修改。
            scope = aggregate
            if plan or any(_text(value) for key, value in request.filters.items()
                           if key not in {"id", "email"}):
                base_where, base_params = _account_where(
                    archived, "", q, date_from, date_to,
                    {key: request.filters.get(key, "") for key in ("id", "email")},
                    team_scope=team_scope, plus_scope=plus_scope,
                )
                base_clause = f" WHERE {' AND '.join(base_where)}" if base_where else ""
                cur.execute(f"SELECT COUNT(*) AS total, MAX(a.updated_at) AS latest, "
                            f"SUM(a.xmin::text::bigint) AS version FROM {accounts} a{base_clause}", base_params)
                scope = cur.fetchone()
            # 自然过期不写账号，仍需用当前匹配总数和时间戳识别筛选结果变化。
            watermark = (
                total, str(aggregate["latest"] or ""),
                int(scope["total"] or 0), str(scope["latest"] or ""), str(scope.get("version") or ""),
            )
            now_mono = time.monotonic()
            cached_facets = None
            with _ACCOUNT_FACET_CACHE_LOCK:
                entry = _ACCOUNT_FACET_CACHE.get(facet_cache_key)
                if entry and entry[1] == watermark and (now_mono - entry[0]) < _ACCOUNT_FACET_CACHE_TTL:
                    cached_facets = deepcopy(entry[2])
            if cached_facets is not None:
                facets = cached_facets
            else:
                cur.execute(facet_sql, facet_params)
                facets = _facet_dict(cur.fetchall())
                with _ACCOUNT_FACET_CACHE_LOCK:
                    if len(_ACCOUNT_FACET_CACHE) >= _ACCOUNT_FACET_CACHE_MAX:
                        _ACCOUNT_FACET_CACHE.pop(next(iter(_ACCOUNT_FACET_CACHE)))
                    _ACCOUNT_FACET_CACHE[facet_cache_key] = (now_mono, watermark, deepcopy(facets))
    return {
        "ok": True,
        "items": rows,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(total, aggregate["latest"], rows),
        "facets": facets,
    }


def list_account_statuses(
    request: PageRequest,
    *,
    compact: bool = False,
    archived: str = "0",
    team_scope: str = "all",
    plus_scope: str = "all",
    plan: str = "",
    q: str = "",
    date_from: str = "",
    date_to: str = "",
) -> dict:
    from core import db
    accounts = _q(record_store.ACCOUNTS)
    where, params = _account_where(
        archived,
        plan,
        q,
        date_from,
        date_to,
        request.filters,
        team_scope=team_scope, plus_scope=plus_scope,
    )
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    fields = (
        "id", "email", "archived", "email_invalid", "plan_type", "current_plan_type", "plus_trial_eligible",
        "plus_promo_eligible", "plus_promo_kind", "plus_discount_eligible",
        "plus_promo_campaign_id", "plus_promo_title", "plus_promo_summary",
        "plus_promo_discount_percentage", "plus_promo_duration_num_periods",
        "plus_promo_duration_period", "plus_promo_promotion_type",
        "plus_promo_promotion_type_label", "plan_check_ok", "plan_last_success_at",
        "codex_status", "codex_credential_state", "codex_execution_status",
        "codex_last_run_status", "codex_active_run_id",
        "plan_check_status", "extract_link_status", "updated_at",
    )
    selected = ", ".join(f"a.{postgres_store.quote_identifier(name)}" for name in fields)
    selected += (
        ", (a.data - ARRAY['access_token','id_token','refresh_token','password','login_password',"
        "'registration_password','totp_secret','extra_json']::text[] "
        "|| jsonb_build_object('has_access_token', "
        f"{_ACCOUNT_ACCESS_TOKEN_PRESENT}, 'has_account_password', {_ACCOUNT_PASSWORD_PRESENT})) AS data"
    )
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL jit = off")
        if _account_password_shared_page_eligible(
            request, plan=plan, q=q, date_from=date_from, date_to=date_to,
        ):
            cur.execute(_account_password_page_sql(accounts, selected, clause),
                        (*params, request.limit, request.offset))
            aggregate, raw_rows = _account_password_page_result(cur.fetchall())
            total = int(aggregate["total"] or 0)
        else:
            cur.execute(f"SELECT COUNT(*) AS total, MAX(a.updated_at) AS latest FROM {accounts} a{clause}", params)
            aggregate = cur.fetchone()
            total = int(aggregate["total"] or 0)
            raw_rows = []
            if total:
                cur.execute(
                    _account_page_sql(
                        accounts, selected, clause, request,
                        total=total, plan=plan, q=q, date_from=date_from, date_to=date_to,
                    ),
                    (*params, request.limit, request.offset),
                )
                raw_rows = cur.fetchall()
        memberships = _read_account_memberships([row["id"] for row in raw_rows], conn=conn)
    wanted = {
        "plan_check_status", "plan_check_ok", "plan_check_error", "plan_check_trigger",
        "plan_check_queued_at", "plan_check_started_at", "plan_check_completed_at", "plan_checked_at",
        "plan_last_success_at", "plan_check_network_route", "plan_check_proxy_used",
        "plan_check_proxy_fallback_reason", "expires_at", "plan_expires_at", "plan_renews_at", "renews_at",
        "quota_status", "quota_checked_at", "quota_http_status", "quota_error",
        "quota_type", "quota_windows", "quota_last_success_at",
        "billing_period", "billing_currency", "discount_amount", "discount_type", "discount_expires_at",
        "discount_promo_campaign_id", "extract_link_status", "extract_link_ok", "extract_link_type",
        "plus_promo_eligible", "plus_promo_kind", "plus_discount_eligible",
        "plus_promo_campaign_id", "plus_promo_title", "plus_promo_summary",
        "plus_promo_discount_percentage", "plus_promo_duration_num_periods",
        "plus_promo_duration_period", "plus_promo_promotion_type",
        "plus_promo_promotion_type_label", "plus_trial_campaign_id", "plus_trial_title",
        "plus_trial_discount_percentage", "plus_trial_duration_num_periods",
        "plus_trial_duration_period", "plus_trial_promotion_type_label",
        "account_promotions", "promotion_query_snapshot", "plan_check_countries", "plan_check_country_results", "plan_check_partial",
        "extract_link_message", "extract_link_error", "extract_link_long_url", "extract_link_copy_paste",
        "extract_link_failed_types", "extract_link_last_failed_type", "extract_link_last_failed_at",
        "extract_link_image_url_png", "extract_link_image_url_svg", "extract_link_expires_at", "codex_status",
        "codex_credential_state", "codex_execution_status", "codex_last_run_status", "codex_active_run_id",
        "codex_error", "access_token", "account_status", "account_status_reason", "account_status_at",
        "updated_at",
        "last_password_auth_status", "last_auth_method", "live_checked_at",
    }
    items = []
    for raw in raw_rows:
        row = db.decorate_account(record_store.merge_row(record_store.ACCOUNTS, raw))
        item = {key: value for key, value in row.items() if key in wanted | {"id", "email", "archived", "plan_type", "current_plan_type", "plus_trial_eligible"} and value not in (None, "")}
        item["team_memberships"] = memberships.get(int(row["id"]), [])
        item["has_access_token"] = bool(_text(row.get("has_access_token")))
        item["has_account_password"] = row.get("has_account_password") is True
        item["last_password_auth_status"] = password_auth_status(row)
        item["email_invalid"] = row.get("email_invalid") is True
        # 显式清除值，确保轮询合并不会残留旧邮箱失效原因和时间。
        for key in ("email_invalid_reason", "email_invalid_at", "email_invalid_source"):
            item[key] = row.get(key) if item["email_invalid"] else None
        if "plan_check_country_results" in item:
            from core.accounts.plans.countries import public_country_results
            item["plan_check_country_results"] = public_country_results(item["plan_check_country_results"])
        from core.accounts.plans.countries import promotion_country_from_row
        promotion_country = promotion_country_from_row(row)
        # 轮询结果必须显式返回 null，前端 Object.assign 才能清除旧单国投影。
        item["plan_promotion_country"] = promotion_country
        if compact:
            details = {key: item.pop(key, None) for key in (
                "account_promotions", "promotion_query_snapshot", "plan_check_country_results",
            )}
            item["plan_details_revision"] = hashlib.sha256(
                json.dumps(details, sort_keys=True, default=str).encode()
            ).hexdigest()[:16]
            # 列表摘要保留三套餐身份，活动证据与结账信息继续按需读取。
            def promotions(rows):
                fields = {"plan", "kind", "country", "stale", "discount_percentage", "duration_num_periods", "duration_period"}
                return [{key: value for key, value in row.items() if key in fields}
                        for row in rows if isinstance(row, dict) and row.get("plan") in ("go", "plus", "team")] if isinstance(rows, list) else None
            countries = []
            for country in details["plan_check_country_results"] or []:
                summary = {key: value for key, value in country.items() if key in {
                    "country", "status", "checked_at", "last_success_at", "http_status", "error"}}
                result = country.get("result")
                if isinstance(result, dict):
                    summary["promotions"] = promotions(result.get("account_promotions"))
                    if summary["promotions"] is None:
                        # 历史快照可能仅有 plus_* 投影，不能将其误显示为未知优惠。
                        summary["result"] = {key: value for key, value in result.items()
                            if key.startswith("plus_") or key in {"plan_type", "current_plan_type"}}
                countries.append(summary)
            item["plan_summary"] = {"promotions": promotions(details["account_promotions"]), "countries": countries}
            # 可清空字段必须显式返回，不能让上一轮错误/状态留在页面。
            for key in ("plan_check_error", "extract_link_error", "extract_link_message", "codex_error"):
                item[key] = row.get(key)
        items.append(item)
    return {
        "ok": True,
        "items": items,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "revision": _revision(total, aggregate["latest"], items),
        **({"status_fields": sorted((wanted | {"plan_type", "current_plan_type", "plus_trial_eligible", "team_memberships"}) - {"account_promotions", "promotion_query_snapshot", "plan_check_country_results"})} if compact else {}),
    }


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


def list_jobs(request: PageRequest, *, progress_batch_id: str = "", view: str = "", include_facets: bool = True,
              public_status: bool = False, progress_detail: bool = True) -> dict:
    from core.registration import service as service

    jobs = _q(record_store.JOBS)
    accounts = _q(record_store.ACCOUNTS)
    display_status_sql = (
        public_result_status_sql(_JOB_DISPLAY_STATUS, requested_status_expression="j.job_requested_status")
        if public_status else _JOB_DISPLAY_STATUS
    )
    batch_status_sql = (
        public_result_status_sql("j.status", requested_status_expression="j.job_requested_status")
        if public_status else "j.status"
    )
    where, params = _job_where(request.filters, public_status=public_status)
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    from_sql = f" FROM {jobs} j LEFT JOIN {accounts} a ON a.id = j.account_id"
    raw_page = []
    facets = {}
    progress_rows = []
    progress_batches = []
    operation_runs_relation = f"{postgres_store.schema_name()}.operation_runs"
    with _connect() as conn, conn.cursor() as cur:
        if view == "batch":
            # 新建批次确认使用全局未完成数，不受表格筛选或所选批次影响。
            cur.execute(
                f"SELECT COUNT(*) AS total, MAX(updated_at) AS latest, "
                f"COUNT(*) FILTER (WHERE status IN ('pending','running','stopping')) AS active, "
                f"(SELECT to_regclass(%s)) AS operation_runs_relation FROM {jobs}",
                (operation_runs_relation,),
            )
            aggregate = cur.fetchone()
        else:
            cur.execute(
                f"SELECT COUNT(*) AS total, MAX(j.updated_at) AS latest, "
                f"(SELECT to_regclass(%s)) AS operation_runs_relation{from_sql}{clause}",
                (operation_runs_relation, *params),
            )
            aggregate = cur.fetchone()
            page_select = (
                f"{_PROGRESS_JOB_COLUMNS}, ({_JOB_TABLE_DATA_SQL}) AS data, "
                f"({display_status_sql}) AS projected_display_status"
                if view == "table"
                else f"j.*, ({display_status_sql}) AS projected_display_status"
            )
            cur.execute(
                f"SELECT {page_select}{from_sql}{clause} "
                "ORDER BY j.id DESC LIMIT %s OFFSET %s",
                (*params, request.limit, request.offset),
            )
            raw_page = cur.fetchall()
            if include_facets:
                facet_where, facet_params = _job_where(
                    {key: value for key, value in request.filters.items() if key != "status"}, public_status=public_status)
                facet_clause = f" WHERE {' AND '.join(facet_where)}" if facet_where else ""
                cur.execute(
                    f"""
                    SELECT CASE WHEN GROUPING(status_value) = 0 THEN 'status' ELSE 'email_source' END AS facet,
                           COALESCE(status_value, source_value) AS value, COUNT(*) AS count
                      FROM (
                          SELECT ({display_status_sql}) AS status_value,
                                 LOWER(COALESCE(j.job_email_source, '')) AS source_value
                            {from_sql}{facet_clause}
                      ) AS candidates
                     GROUP BY GROUPING SETS ((status_value), (source_value))
                    """,
                    facet_params,
                )
                facets = _facet_dict(cur.fetchall())
        if view != "table":
            has_operation_runs = bool(aggregate.get("operation_runs_relation"))
            progress_data = _progress_data_sql(has_operation_runs) if progress_detail else _PROGRESS_SUMMARY_DATA_SQL
            progress_stage_columns = "" if progress_detail else _PROGRESS_SUMMARY_STAGE_COLUMNS
            selected_batch_id = _text(progress_batch_id)
            if selected_batch_id:
                selected_batch_sql = "SELECT %s::text"
                selected_batch_params = (selected_batch_id,)
            else:
                selected_batch_sql = f"""
                    SELECT COALESCE(latest_root.batch_id, latest.batch_id)
                      FROM {jobs} latest
                      LEFT JOIN {jobs} latest_root ON latest_root.id = COALESCE(latest.root_job_id, latest.id)
                     WHERE NULLIF(COALESCE(latest_root.batch_id, latest.batch_id), '') IS NOT NULL
                     ORDER BY latest.id DESC LIMIT 1
                """
                selected_batch_params = ()
            # 先按现有批次和根任务索引确定候选行，再读取候选任务的进度 JSON。
            # 仅当显式根任务的批次为 NULL 或根任务缺失时才使用当前任务的批次。
            batch_candidates = f"""
                    SELECT j.id, selected.batch_id, COALESCE(root.created_at, j.created_at) AS slot_created_at
                      FROM selected_batch selected
                      JOIN {jobs} root ON root.batch_id = selected.batch_id
                      JOIN {jobs} j ON j.root_job_id = root.id
                    UNION ALL
                    SELECT j.id, selected.batch_id, COALESCE(root.created_at, j.created_at) AS slot_created_at
                      FROM selected_batch selected
                      JOIN {jobs} j ON j.batch_id = selected.batch_id
                      LEFT JOIN {jobs} root ON root.id = j.root_job_id
                     WHERE root.batch_id IS NULL
            """
            if view == "batch" and not progress_detail:
                cur.execute(
                    f"""
                    WITH selected_batch(batch_id) AS ({selected_batch_sql}),
                    candidates AS MATERIALIZED ({batch_candidates}),
                    slot_summary AS (
                        SELECT COALESCE(j.root_job_id, j.id) AS slot_root_id,
                               candidate.batch_id AS effective_batch_id,
                               MIN(j.created_at) AS slot_min_created_at,
                               MAX(COALESCE(j.job_retry_attempt, 0)) AS slot_max_retry_attempt,
                               MIN(j.job_batch_index) FILTER (WHERE j.root_job_id IS NULL) AS root_batch_index
                          FROM candidates candidate
                          JOIN {jobs} j ON j.id = candidate.id
                         GROUP BY 1, 2
                    ),
                    current_slot AS (
                        SELECT DISTINCT ON (COALESCE(j.root_job_id, j.id))
                               j.id,
                               COALESCE(j.root_job_id, j.id) AS slot_root_id,
                               candidate.batch_id AS effective_batch_id
                          FROM candidates candidate
                          JOIN {jobs} j ON j.id = candidate.id
                         ORDER BY COALESCE(j.root_job_id, j.id),
                                  COALESCE(j.job_retry_attempt, 0) DESC,
                                  j.id DESC
                    )
                    SELECT {_PROGRESS_JOB_COLUMNS},
                           ({progress_data}) AS data,
                           cs.effective_batch_id,
                           ss.slot_min_created_at,
                           ss.slot_max_retry_attempt,
                           ss.root_batch_index
                           {progress_stage_columns}
                      FROM current_slot cs
                      JOIN slot_summary ss
                        ON ss.slot_root_id = cs.slot_root_id
                       AND ss.effective_batch_id = cs.effective_batch_id
                      JOIN {jobs} j ON j.id = cs.id
                     ORDER BY COALESCE(ss.root_batch_index, j.job_batch_index, 0), j.id
                    """,
                    selected_batch_params,
                )
            else:
                cur.execute(
                    f"""
                    WITH selected_batch(batch_id) AS ({selected_batch_sql}),
                    candidates AS MATERIALIZED ({batch_candidates})
                    SELECT {_PROGRESS_JOB_COLUMNS},
                           ({progress_data}) AS data,
                           candidate.batch_id AS effective_batch_id
                           {progress_stage_columns}
                      FROM candidates candidate
                      JOIN {jobs} j ON j.id = candidate.id
                     ORDER BY COALESCE(j.job_batch_index, 0), j.id
                    """,
                    selected_batch_params,
                )
            progress_rows = []
            for raw_progress in cur.fetchall():
                merged_progress = record_store.merge_row(record_store.JOBS, raw_progress)
                if raw_progress.get("effective_batch_id"):
                    merged_progress["effective_batch_id"] = str(raw_progress.get("effective_batch_id"))
                if not progress_detail:
                    merged_progress["recorded_progress"] = raw_progress["recorded_progress"]
                if "slot_min_created_at" in raw_progress and raw_progress.get("slot_min_created_at") is not None:
                    merged_progress["slot_min_created_at"] = raw_progress["slot_min_created_at"]
                if "slot_max_retry_attempt" in raw_progress and raw_progress.get("slot_max_retry_attempt") is not None:
                    merged_progress["slot_retry_count"] = int(raw_progress["slot_max_retry_attempt"] or 0)
                if "root_batch_index" in raw_progress and raw_progress.get("root_batch_index") is not None:
                    merged_progress["slot_batch_index"] = int(raw_progress["root_batch_index"])
                progress_rows.append(merged_progress)
            # 先用窄列取得最近批次，仅给进入目录的批次归并状态和重试。
            batches_sql = f"""
                WITH selected_batch AS MATERIALIZED (
                    SELECT COALESCE(root.batch_id, j.batch_id) AS batch_id, MAX(j.id) AS latest_job_id
                      FROM {jobs} j
                      LEFT JOIN {jobs} root ON root.id = j.root_job_id
                     WHERE NULLIF(COALESCE(root.batch_id, j.batch_id), '') IS NOT NULL
                     GROUP BY 1
                     ORDER BY MAX(j.id) DESC
                     LIMIT 30
                ), candidates AS ({batch_candidates}), mapped AS (
                    SELECT j.id, {batch_status_sql} AS status,
                           COALESCE(j.job_retry_attempt, 0) AS retry_attempt,
                           candidate.batch_id AS effective_batch_id,
                           BOOL_OR(j.parent_job_id IS NOT NULL) OVER (PARTITION BY candidate.batch_id) AS batch_has_retries,
                           COALESCE(j.root_job_id, j.id) AS slot_root_id,
                           candidate.slot_created_at
                      FROM candidates candidate
                      JOIN {jobs} j ON j.id = candidate.id
                ), current_slot AS (
                    SELECT DISTINCT ON (effective_batch_id, slot_root_id) *
                      FROM mapped
                     ORDER BY effective_batch_id, slot_root_id,
                              retry_attempt DESC, id DESC
                )
                SELECT effective_batch_id AS batch_id,
                       selected.latest_job_id,
                       MIN(slot_created_at) AS created_at,
                       COUNT(*) AS total,
                       COUNT(*) FILTER (WHERE status = 'success') AS success,
                       COUNT(*) FILTER (WHERE status = 'failed') AS failed,
                       COUNT(*) FILTER (WHERE status = 'partial_success') AS partial_success,
                       COUNT(*) FILTER (WHERE status = 'request_unknown') AS request_unknown,
                       COUNT(*) FILTER (WHERE status = 'manual_reconcile') AS manual_reconcile,
                       COUNT(*) FILTER (WHERE status = 'stopped') AS stopped,
                       COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled,
                       COUNT(*) FILTER (WHERE status = 'running') AS running,
                       COUNT(*) FILTER (WHERE status = 'stopping') AS stopping,
                       COUNT(*) FILTER (WHERE status = 'pending') AS pending,
                       BOOL_OR(batch_has_retries) AS is_retry
                  FROM current_slot
                  JOIN selected_batch selected ON selected.batch_id = current_slot.effective_batch_id
                 GROUP BY effective_batch_id, selected.latest_job_id
                 ORDER BY selected.latest_job_id DESC
                """
            cached_batches = None
            batches_cache_key = None
            batches_watermark = None
            if view == "batch":
                batches_cache_key = (postgres_store.schema_name(), bool(public_status))
                batches_watermark = (
                    int(aggregate["total"] or 0),
                    str(aggregate["latest"] or ""),
                    int(aggregate.get("active") or 0),
                )
                now_mono = time.monotonic()
                with _PROGRESS_BATCHES_CACHE_LOCK:
                    entry = _PROGRESS_BATCHES_CACHE.get(batches_cache_key)
                    if entry and entry[1] == batches_watermark and (now_mono - entry[0]) < _PROGRESS_BATCHES_CACHE_TTL:
                        cached_batches = deepcopy(entry[2])
            if cached_batches is not None:
                progress_batches = cached_batches
            else:
                cur.execute(batches_sql)
                progress_batches = []
                for batch in cur.fetchall():
                    counts = {
                        key: int(batch.get(key) or 0)
                        for key in ("success", "failed", "partial_success", "request_unknown", "manual_reconcile", "stopped", "cancelled", "running", "stopping", "pending")
                    }
                    if public_status:
                        counts.pop("request_unknown", None)
                        counts.pop("manual_reconcile", None)
                    counts["active"] = sum(counts[key] for key in ("running", "stopping", "pending"))
                    progress_batches.append({
                        "batch_id": str(batch.get("batch_id") or ""),
                        "latest_job_id": int(batch.get("latest_job_id") or 0),
                        "created_at": str(batch.get("created_at") or ""),
                        "total": int(batch.get("total") or 0),
                        "kind": "registration",
                        "has_retries": bool(batch.get("is_retry")),
                        "status_counts": counts,
                    })
                if view == "batch" and batches_cache_key is not None and batches_watermark is not None:
                    now_mono = time.monotonic()
                    with _PROGRESS_BATCHES_CACHE_LOCK:
                        if len(_PROGRESS_BATCHES_CACHE) >= _PROGRESS_BATCHES_CACHE_MAX:
                            _PROGRESS_BATCHES_CACHE.pop(next(iter(_PROGRESS_BATCHES_CACHE)))
                        _PROGRESS_BATCHES_CACHE[batches_cache_key] = (
                            now_mono, batches_watermark, deepcopy(progress_batches),
                        )
    page_rows = [record_store.merge_row(record_store.JOBS, row) for row in raw_page]
    projected = {int(raw["id"]): str(raw.get("projected_display_status") or "") for raw in raw_page}
    # 批次里同一个 root 可能有多次重试；重试按钮只属于当前 slot。历史
    # attempt 只需要紧凑元数据，不能为 400+ 行全部读取账号和 Attempt。
    slot_rows: dict[int, list[dict]] = {}
    for row in progress_rows:
        root_id = int(row.get("root_job_id") or row.get("id") or 0)
        slot_rows.setdefault(root_id, []).append(row)
    current_progress_rows: list[dict] = []
    for attempts in slot_rows.values():
        attempts.sort(key=lambda row: (int(row.get("retry_attempt") or 0), int(row.get("id") or 0)))
        current_progress_rows.append(attempts[-1])
    retry_rows = {
        int(row.get("id") or 0): row
        for row in [*page_rows, *current_progress_rows]
    }
    retry = service.get_retry_info_bulk(list(retry_rows.values()))
    # 列表和批次可能各有同一任务的独立字典；统一计算后更新两处展示对象。
    for row in [*page_rows, *progress_rows]:
        info = retry.get(int(row.get("id") or 0), {})
        row.update(info)
        if not info.get("display_status"):
            row["display_status"] = projected.get(int(row.get("id") or 0), row.get("status"))
    if public_status:
        # 恢复资格始终使用上面的原始记录计算，公开状态只在返回前收口。
        for row in page_rows:
            row["status"] = projected.get(int(row.get("id") or 0)) or public_result_status(row.get("status"), row)
            row["display_status"] = row["status"]
        for row in progress_rows:
            row["status"] = public_result_status(row.get("status"), row)
            row["display_status"] = public_result_status(row.get("display_status"), row)
    total = int(aggregate["total"] or 0)
    status_counts = {item["value"]: int(item["count"]) for item in facets.get("status", [])}
    status_counts["active"] = (
        int(aggregate["active"] or 0) if view == "batch"
        else sum(status_counts.get(key, 0) for key in ("pending", "running", "stopping"))
    )
    if view in {'table', 'batch'} or not progress_detail:
        binding_rows = page_rows if view == "table" else current_progress_rows
        if view == 'batch' and progress_detail:
            # 活动卡片会读取完整进度；其余可见的终态卡片只需当前诊断。
            binding_rows = [row for row in binding_rows if row.get('status') not in {
                'pending', 'running', 'stopping', 'cancelling', 'settling', 'waiting',
            }]
        # 折叠批次轮询对已成功卡片只保留日志入口，跳过冗长诊断树，展开详情时再读完整诊断。
        diag_ids = (
            {int(row["id"]) for row in binding_rows if str(row.get("status") or "").lower() != "success"}
            if view == "batch" and not progress_detail
            else None
        )
        bindings = registration_log_bindings([row["id"] for row in binding_rows], diagnostic_ids=diag_ids)
        for row in binding_rows:
            row.update(bindings.get(int(row["id"]), {}))
    return {
        "ok": True,
        "items": page_rows,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(
            total,
            aggregate["latest"],
            _job_revision_fingerprint([*page_rows, *progress_rows]),
        ),
        **({"facets": facets, "status_counts": status_counts} if include_facets or view == "batch" else {}),
        "progress_rows": progress_rows,
        "progress_batches": progress_batches,
    }


def registration_progress_history(job_id: int) -> tuple[dict | None, list[dict]]:
    """读取指定执行及同一批次根任务的历史摘要。"""
    jobs = _q(record_store.JOBS)
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"""
            WITH selected AS (
                SELECT j.id, COALESCE(j.root_job_id, j.id) AS root_id,
                       COALESCE(root.batch_id, j.batch_id) AS batch_id
                  FROM {jobs} j
                  LEFT JOIN {jobs} root ON root.id = j.root_job_id
                 WHERE j.id = %s
            )
            SELECT {_PROGRESS_JOB_COLUMNS}, selected.batch_id AS effective_batch_id,
                   CASE WHEN j.id = selected.id THEN j.data ELSE ({_PROGRESS_SUMMARY_DATA_SQL}) END AS data
              FROM selected
              JOIN {jobs} j ON j.id = selected.id OR j.root_job_id = selected.root_id
                            OR (j.id = selected.root_id AND j.root_job_id IS NULL)
              LEFT JOIN {jobs} root ON root.id = j.root_job_id
             WHERE COALESCE(root.batch_id, j.batch_id) IS NOT DISTINCT FROM selected.batch_id
             ORDER BY COALESCE(j.job_retry_attempt, 0), j.id
            """, (job_id,))
        attempts = []
        selected_job = None
        for raw in cur.fetchall():
            row = record_store.merge_row(record_store.JOBS, raw)
            row["effective_batch_id"] = raw["effective_batch_id"]
            attempts.append(row)
            if row["id"] == job_id:
                selected_job = row
        return selected_job, attempts


def registration_log_bindings(
    job_ids: list[int],
    *,
    diagnostic_ids: set[int] | None = None,
) -> dict[int, dict]:
    """批量返回日志入口及已保存的规范诊断，不在页面读取时核验证据。"""
    from core import operation_task_store
    from core.storage.operations.diagnostic_reads import apply_read_state, stored_diagnostic_sql

    ids = sorted({str(int(job_id)) for job_id in job_ids if int(job_id) > 0})
    if not ids or not postgres_store.enabled():
        return {}
    runs = operation_task_store._table("operation_runs")
    tasks = operation_task_store._table("operation_tasks")
    try:
        with _connect() as conn, conn.cursor() as cur:
            if diagnostic_ids is None:
                cur.execute(
                    f"SELECT DISTINCT ON (r.source_id) r.source_id, r.task_id AS operation_task_id, r.id AS operation_run_id, "
                    f"r.diagnostic_revision, r.diagnostic, {stored_diagnostic_sql(run_alias='r')} AS diagnostic_check FROM {runs} r "
                    f"JOIN {tasks} t ON t.id = r.task_id "
                    "WHERE r.source_system = 'registration_jobs' AND r.source_id = ANY(%s) "
                    "AND COALESCE(t.data->>'deleted_by_user', 'false') <> 'true' "
                    "ORDER BY r.source_id, r.id DESC",
                    (ids,),
                )
                bindings = {}
                for row in cur.fetchall():
                    bindings[int(row.pop('source_id'))] = apply_read_state(dict(row))
                return bindings
            diag_str_ids = sorted({str(int(job_id)) for job_id in diagnostic_ids if int(job_id) > 0})
            if not diag_str_ids:
                cur.execute(
                    f"SELECT DISTINCT ON (r.source_id) r.source_id, r.task_id AS operation_task_id, r.id AS operation_run_id "
                    f"FROM {runs} r "
                    f"JOIN {tasks} t ON t.id = r.task_id "
                    "WHERE r.source_system = 'registration_jobs' AND r.source_id = ANY(%s) "
                    "AND COALESCE(t.data->>'deleted_by_user', 'false') <> 'true' "
                    "ORDER BY r.source_id, r.id DESC",
                    (ids,),
                )
                return {int(row.pop('source_id')): dict(row) for row in cur.fetchall()}
            cur.execute(
                f"SELECT DISTINCT ON (r.source_id) r.source_id, r.task_id AS operation_task_id, r.id AS operation_run_id, "
                f"CASE WHEN r.source_id = ANY(%s) THEN r.diagnostic_revision END AS diagnostic_revision, "
                f"CASE WHEN r.source_id = ANY(%s) THEN r.diagnostic END AS diagnostic, "
                f"CASE WHEN r.source_id = ANY(%s) THEN ({stored_diagnostic_sql(run_alias='r')}) END AS diagnostic_check "
                f"FROM {runs} r "
                f"JOIN {tasks} t ON t.id = r.task_id "
                "WHERE r.source_system = 'registration_jobs' AND r.source_id = ANY(%s) "
                "AND COALESCE(t.data->>'deleted_by_user', 'false') <> 'true' "
                "ORDER BY r.source_id, r.id DESC",
                (diag_str_ids, diag_str_ids, diag_str_ids, ids),
            )
            diag_set = set(diag_str_ids)
            bindings = {}
            for row in cur.fetchall():
                sid = str(row.pop('source_id'))
                payload = dict(row)
                if sid in diag_set:
                    bindings[int(sid)] = apply_read_state(payload)
                else:
                    bindings[int(sid)] = {
                        "operation_task_id": payload.get("operation_task_id"),
                        "operation_run_id": payload.get("operation_run_id"),
                    }
            return bindings
    except MISSING_SCHEMA_ERRORS:
        return {}


_POOL_SPECS = {
    "outlook": record_store.OUTLOOK_POOL,
    "generic_api": record_store.GENERIC_API_POOL,
    "cloudflare_domain": record_store.DOMAIN_POOL,
    "icloud_hide": record_store.ICLOUD_HIDE_POOL,
    "email_butler": record_store.EMAIL_BUTLER_POOL,
}


def _pool_union(source: str = "") -> str:
    if source and source in _POOL_SPECS:
        spec = _POOL_SPECS[source]
        return (
            f"SELECT '{source}'::text AS source, id, email, created_at, updated_at, status, used_at, "
            f"registered_account_id, data FROM {_q(spec)}"
        )
    parts = []
    for source_name, spec in _POOL_SPECS.items():
        parts.append(
            f"SELECT '{source_name}'::text AS source, id, email, created_at, updated_at, status, used_at, "
            f"registered_account_id, data FROM {_q(spec)}"
        )
    return " UNION ALL ".join(parts)


def email_pool_existing_emails(source: str, emails: list[str] | set[str]) -> set[str]:
    """Preview the same cross-source and historical conflicts as explicit import."""
    source_key = _text(source).lower()
    spec = _POOL_SPECS.get(source_key)
    if spec is None:
        raise ValueError("邮箱来源非法")
    normalized = sorted({str(email or "").strip().lower() for email in emails if str(email or "").strip()})
    if not normalized:
        return set()
    parts = [f"SELECT lower(email) AS email FROM {_q(table)}" for table in _POOL_SPECS.values()]
    parts += [f"SELECT lower(email) AS email FROM {_q(record_store.ACCOUNTS)}",
              f"SELECT address_norm AS email FROM {_q(record_store.EMAIL_ADDRESS_ALLOCATIONS)}",
              f"SELECT address_norm AS email FROM {_q(record_store.LOCAL_EMAIL_CLAIMS)}",
              f"SELECT lower(COALESCE(address_norm, data->'mailbox'->>'email', '')) AS email "
              f"FROM {_q(record_store.EMAIL_BUTLER_CLAIM_INTENTS)} WHERE status NOT IN ('prepared','rejected')"]
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT DISTINCT email FROM ({' UNION ALL '.join(parts)}) known WHERE email = ANY(%s)",
            (normalized,),
        )
        return {str(row["email"]).lower() for row in cur.fetchall()}


def _compute_email_usage_state(
    status: Any,
    has_pool_access_token: bool,
    ownership: dict[str, Any] | None,
) -> str:
    """与 ownership_queries.usage_state_sql() 保持完全一致的使用状态推导。"""
    if ownership and ownership.get("registered_account_id") is not None:
        return "bound" if ownership.get("current_match") else "replaced"
    if ownership and ownership.get("account_deleted"):
        return "account_deleted"
    if (ownership and ownership.get("has_success")) or has_pool_access_token:
        return "registered_unbound"
    pool_status = str(status or "")
    if pool_status == "used":
        return "used_unbound"
    return pool_status or "available"


def list_email_pool(request: PageRequest) -> dict:
    from core.storage.email.ownership_queries import (
        listing_ctes,
        lookup_address_ownership,
        normalized_sql,
        usage_state_sql,
    )

    filters = request.filters
    source = _text(filters.get("source")).lower()
    pool = _pool_union()
    scoped_pool = _pool_union(source) if (source and source in _POOL_SPECS) else pool
    visible = "COALESCE(p.status,'')<>'tombstone' AND COALESCE(p.data->>'pool_deleted_at','')=''"
    where: list[str] = [visible]
    params: list[Any] = []
    if source and source != "all" and source not in _POOL_SPECS:
        where.append("p.source = %s")
        params.append(source)
    status = _text(filters.get("status")).lower()
    if status:
        where.append("LOWER(COALESCE(p.status, '')) = %s")
        params.append(status)
    q = _text(filters.get("q"))
    if q:
        needle = f"%{q}%"
        where.append(
            "(p.email ILIKE %s OR COALESCE(p.status,'') ILIKE %s "
            "OR COALESCE(p.data->>'note','') ILIKE %s OR COALESCE(p.data->>'label','') ILIKE %s "
            "OR COALESCE(p.data->>'provider','') ILIKE %s OR COALESCE(p.data->>'import_batch_id','') ILIKE %s "
            "OR COALESCE(p.data->>'error','') ILIKE %s)"
        )
        params.extend((needle, needle, needle, needle, needle, needle, needle))
    imported = _text(filters.get("imported_date"))
    if imported:
        where.append("LEFT(COALESCE(p.data->>'imported_at', p.created_at), 10) = %s")
        params.append(imported[:10])
    used = _text(filters.get("used_date"))
    if used:
        where.append("LEFT(COALESCE(p.used_at, ''), 10) = %s")
        params.append(used[:10])
    address_sql = normalized_sql("p.email")
    usage_sql = usage_state_sql()
    usage = _text(filters.get("usage")).lower()
    has_usage_filter = usage in {"bound", "replaced", "account_deleted", "registered_unbound", "used_unbound"}
    if has_usage_filter:
        where.append(f"({usage_sql}) = %s")
        params.append(usage)
    clause = f" WHERE {' AND '.join(where)}"
    safe_pool_data = (
        "p.data - ARRAY['password','client_id','refresh_token','access_token','totp_secret','proxy_used',"
        "'code_url','copy_line','account_copy_line','original_line','api_key','api_base',"
        "'credential_ref','inbox_profile_id','inbox_locator','mailbox','mailbox_id','lease_id',"
        "'local_inbox_profile_id','local_acquisition_id','local_owner_kind','local_owner_id','butler_handoff']::text[] "
        "|| jsonb_build_object("
        "'has_password', NULLIF(BTRIM(COALESCE(p.data->>'password', '')), '') IS NOT NULL, "
        "'has_client_id', NULLIF(BTRIM(COALESCE(p.data->>'client_id', '')), '') IS NOT NULL, "
        "'has_refresh_token', NULLIF(BTRIM(COALESCE(p.data->>'refresh_token', '')), '') IS NOT NULL, "
        "'has_code_url', NULLIF(BTRIM(COALESCE(p.data->>'code_url', '')), '') IS NOT NULL)"
    )
    order_sql = "ORDER BY COALESCE(p.data->>'imported_at', p.created_at, p.used_at, '') DESC, p.id DESC LIMIT %s OFFSET %s"
    with _connect() as conn, conn.cursor() as cur:
        if has_usage_filter:
            from_sql = (
                f" FROM ({scoped_pool}) p LEFT JOIN selected_accounts a ON a.address={address_sql} "
                f"LEFT JOIN address_history h ON h.address={address_sql}"
            )
            ctes = listing_ctes(conn)
            cur.execute(f"{ctes} SELECT COUNT(*) AS total, MAX(p.updated_at) AS latest{from_sql}{clause}", params)
            aggregate = cur.fetchone()
            cur.execute(
                f"{ctes} SELECT p.source, p.id, p.email, p.created_at, p.updated_at, p.status, p.used_at, "
                f"a.id AS registered_account_id, ({safe_pool_data}) AS data, "
                f"a.account_status AS joined_account_status, ({usage_sql}) AS computed_usage_state"
                f"{from_sql}{clause} {order_sql}",
                (*params, request.limit, request.offset),
            )
            raw_rows = cur.fetchall()
        else:
            # 快路径：先对邮箱池分页，再仅按当页地址集合查账号与历史归属，避免全表扫描与 Nested Loop。
            cur.execute(f"SELECT COUNT(*) AS total, MAX(p.updated_at) AS latest FROM ({scoped_pool}) p{clause}", params)
            aggregate = cur.fetchone()
            cur.execute(
                f"SELECT p.source, p.id, p.email, p.created_at, p.updated_at, p.status, p.used_at, "
                f"NULL::bigint AS registered_account_id, ({safe_pool_data}) AS data, "
                f"(NULLIF(BTRIM(p.data->>'access_token'), '') IS NOT NULL) AS has_pool_access_token "
                f"FROM ({scoped_pool}) p{clause} {order_sql}",
                (*params, request.limit, request.offset),
            )
            raw_rows = [dict(row) for row in cur.fetchall()]
            if raw_rows:
                ownership = lookup_address_ownership(
                    conn, [str(row.get("email") or "").strip().lower() for row in raw_rows],
                )
                for row in raw_rows:
                    addr = str(row.get("email") or "").strip().lower()
                    own = ownership.get(addr)
                    has_pool_token = bool(row.pop("has_pool_access_token", False))
                    row["registered_account_id"] = own["registered_account_id"] if own else None
                    row["joined_account_status"] = own["joined_account_status"] if own else None
                    row["computed_usage_state"] = _compute_email_usage_state(
                        row.get("status"), has_pool_token, own,
                    )
        cur.execute(
            f"""
            SELECT 'source' AS facet, p.source AS value, COUNT(*) AS count FROM ({pool}) p WHERE {visible} GROUP BY p.source
            UNION ALL
            SELECT 'status', LOWER(COALESCE(p.status, '')), COUNT(*) FROM ({pool}) p WHERE {visible} GROUP BY 2
            """
        )
        facets = _facet_dict(cur.fetchall())
    sensitive = {
        "password", "client_id", "refresh_token", "access_token", "totp_secret", "proxy_used",
        "code_url", "copy_line", "account_copy_line", "original_line",
        "api_key", "api_base", "credential_ref", "inbox_profile_id", "inbox_locator", "mailbox", "mailbox_id", "lease_id",
        "local_inbox_profile_id", "local_acquisition_id", "local_owner_kind", "local_owner_id", "butler_handoff",
    }
    items = []
    for raw in raw_rows:
        source = str(raw["source"])
        spec = _POOL_SPECS[source]
        payload = dict(raw)
        usage_state = payload.pop("computed_usage_state")
        joined_status = payload.pop("joined_account_status")
        payload.pop("source", None)
        item = record_store.merge_row(spec, payload)
        item["source"] = source
        item["linked_account_status"] = joined_status or None
        item["usage_state"] = usage_state
        usage_details = {
            "bound": "该完整地址当前关联本地账号",
            "replaced": "该地址是现存账号的旧邮箱，账号当前使用其他地址",
            "account_deleted": "该完整地址曾保存账号，对应账号已不在本地",
            "registered_unbound": "该完整地址有注册历史，当前没有可关联的本地账号",
            "used_unbound": "已领取或尝试使用，尚未确认该完整地址注册成功",
        }
        if usage_state in usage_details:
            item["usage_detail"] = usage_details[usage_state]
        item["resource_meta"] = {
            "password": bool(item.get("has_password")),
            "client_id": bool(item.get("has_client_id")),
            "refresh_token": bool(item.get("has_refresh_token")),
            "code_url": bool(item.get("has_code_url")),
        }
        item["last_activity_at"] = item.get("used_at") or item.get("updated_at") or item.get("created_at")
        if source == "icloud_hide":
            remote_active = item.get("remote_active")
            item["remote_active"] = None if remote_active is None else str(remote_active).lower() not in {"false", "0", "no"}
            item["remote_label"] = item.get("label") or None
            item["synced_at"] = item.get("synced_at") or None
        for key in sensitive:
            item.pop(key, None)
        items.append(item)
    total = int(aggregate["total"] or 0)
    return {
        "ok": True,
        "items": items,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(total, aggregate["latest"], items),
        "facets": facets,
        "compact": True,
    }


def _codex_item(row: dict) -> dict:
    from core.codex.token_refresh_service import oauth_metadata, refresh_error_requires_reauth, sub2api_status_requires_reauth

    merged = record_store.merge_row(record_store.CODEX_CREDENTIALS, row)
    # 列表查询刻意不取 content（里面含完整 token）。用写入时保存的生命周期元数据
    # 重新计算时间状态，过期倒计时仍准确，又不会让秘密进入普通 GET 的内存/日志。
    synthetic = {
        "expired": merged.get("expired") or merged.get("oauth_expires_at") or "",
        "access_token": "present" if merged.get("access_token_preview") else "",
        "refresh_token": "present" if merged.get("oauth_refreshable") else "",
    }
    oauth = oauth_metadata(synthetic)
    oauth["oauth_reauth_required"] = (
        refresh_error_requires_reauth(merged.get("oauth_refresh_error"))
        or sub2api_status_requires_reauth(merged.get("sub2api_http_status"))
    )
    if str(merged.get("oauth_account_status") or "").strip().lower() == "deactivated":
        oauth["oauth_status"] = "deactivated"
        oauth["oauth_reauth_required"] = True
    sub2api_account_id = row.get("sub2api_account_id")
    if sub2api_account_id not in (None, "") and str(sub2api_account_id).strip():
        try:
            sub2api_account_id = int(sub2api_account_id)
        except (TypeError, ValueError):
            sub2api_account_id = str(sub2api_account_id)
    else:
        sub2api_account_id = None
    exported_count = int(merged.get("exported_count") or 0)
    sub2_uploaded_count = int(merged.get("sub2_uploaded_count") or 0)
    return {
        "filename": merged.get("filename"),
        "email": merged.get("email") or "",
        "plan": merged.get("plan") or "",
        "account_id": merged.get("account_id") or "",
        "sub2api_account_id": sub2api_account_id,
        "type": merged.get("type") or "codex",
        "last_refresh": merged.get("last_refresh") or "",
        "expired": merged.get("expired") or "",
        # 普通列表只表达“已保存”，不返回 token 前缀；短 token 的所谓 preview
        # 很可能就是完整秘密。
        "access_token_preview": "已保存" if merged.get("access_token_preview") else "",
        "size": int(merged.get("size") or 0),
        "mtime": merged.get("mtime") or merged.get("updated_at"),
        "exported_at": merged.get("exported_at"),
        "exported_count": exported_count,
        "exported": exported_count > 0 or sub2_uploaded_count > 0 or sub2api_account_id is not None,
        "sub2_uploaded_at": merged.get("sub2_uploaded_at"),
        "sub2_uploaded_count": sub2_uploaded_count,
        "sub2_sync_error": merged.get("sub2_sync_error"),
        "sub2api_status": merged.get("sub2api_status"),
        "sub2api_http_status": merged.get("sub2api_http_status"),
        "oauth_refresh_attempted_at": merged.get("oauth_refresh_attempted_at"),
        "oauth_refresh_error": merged.get("oauth_refresh_error"),
        "oauth_account_status": merged.get("oauth_account_status"),
        "oauth_account_status_reason": merged.get("oauth_account_status_reason"),
        "oauth_account_status_at": merged.get("oauth_account_status_at"),
        "archived": bool(merged.get("archived")),
        "archived_at": merged.get("archived_at"),
        **oauth,
    }


def _decode_codex_statistics(rows: list[dict]) -> tuple[dict, dict]:
    """保留各原始分组，只接受完整的全局统计结果。"""
    groups = {3: ("plan", "plan_value"), 5: ("status", "status_value"),
              6: ("oauth_status", "oauth_value")}
    facet_rows = []
    summary = None
    for row in rows:
        mask = row["grouping_mask"]
        if mask == 7:
            if summary is not None:
                raise RuntimeError("Codex 全局统计返回了重复总计")
            summary = {"total": row["active_total"], "exported": row["active_exported"]}
        elif mask in groups:
            facet, column = groups[mask]
            facet_rows.append({"facet": facet, "value": row[column], "count": row["count"]})
        else:
            raise RuntimeError("Codex 全局统计返回了未知分组")
    if summary is None:
        raise RuntimeError("Codex 全局统计缺少总计")
    return _facet_dict(facet_rows), summary


def list_codex(request: PageRequest) -> dict:
    table = _q(record_store.CODEX_CREDENTIALS)
    accounts_table = _q(record_store.ACCOUNTS)
    from_clause = (
        f"{table} c LEFT JOIN {accounts_table} a "
        "ON LOWER(BTRIM(COALESCE(c.email, ''))) = LOWER(BTRIM(COALESCE(a.email, '')))"
    )
    filters = request.filters
    where: list[str] = []
    params: list[Any] = []
    archived = _text(filters.get("archived")).lower()
    if archived in {"1", "true", "yes", "only"}:
        where.append("c.archived IS TRUE")
    elif archived not in {"all", "include"}:
        where.append("c.archived IS FALSE")
    q = _text(filters.get("q"))
    if q:
        where.append(
            "(c.filename ILIKE %s OR COALESCE(c.email, '') ILIKE %s "
            f"OR COALESCE(c.account_id, '') ILIKE %s OR COALESCE({_SUB2API_ID_SQL}, '') ILIKE %s)"
        )
        params.extend((f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"))
    for key, column in (("plan", "plan"), ("oauth_status", "oauth_status")):
        value = _text(filters.get(key)).lower()
        if value:
            where.append(f"LOWER(COALESCE(c.{column}, '')) = %s")
            params.append(value)
    status = _text(filters.get("status")).lower()
    if status == "exported":
        where.append(_CODEX_EXPORTED_SQL)
    elif status == "unexported":
        where.append(f"NOT {_CODEX_EXPORTED_SQL}")
    account_id = _text(filters.get("account_id"))
    if account_id:
        where.append("COALESCE(c.account_id, '') ILIKE %s")
        params.append(f"%{account_id}%")
    sub2api_id = _text(filters.get("sub2api_id"))
    if sub2api_id:
        where.append(f"COALESCE({_SUB2API_ID_SQL}, '') = %s")
        params.append(sub2api_id)
    expired = _text(filters.get("expired_date"))
    if expired:
        where.append("LEFT(COALESCE(c.oauth_expires_at, c.data->>'expired', ''), 10) = %s")
        params.append(expired[:10])
    date_from = _text(filters.get("date_from"))
    if date_from:
        where.append("LEFT(COALESCE(c.mtime, c.updated_at), 10) >= %s")
        params.append(date_from[:10])
    date_to = _text(filters.get("date_to"))
    if date_to:
        where.append("LEFT(COALESCE(c.mtime, c.updated_at), 10) <= %s")
        params.append(date_to[:10])
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    promoted = ["id", *record_store.CODEX_CREDENTIALS.promoted]
    selected = ", ".join(f"c.{postgres_store.quote_identifier(column)}" for column in promoted)
    selected += f", c.data - 'content' AS data, {_SUB2API_ID_SQL} AS sub2api_account_id"
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS total, MAX(c.updated_at) AS latest FROM {from_clause}{clause}", params)
        aggregate = cur.fetchone()
        cur.execute(f"SELECT {selected} FROM {from_clause}{clause} ORDER BY COALESCE(c.mtime, c.updated_at) DESC, c.id DESC LIMIT %s OFFSET %s", (*params, request.limit, request.offset))
        rows = [_codex_item(row) for row in cur.fetchall()]
        cur.execute(
            f"""
            WITH joined AS (
                SELECT LOWER(COALESCE(c.plan, '')) AS plan_value,
                    CASE WHEN c.archived THEN 'archived' WHEN {_CODEX_EXPORTED_SQL}
                         THEN 'exported' ELSE 'unexported' END AS status_value,
                    LOWER(COALESCE(c.oauth_status, 'unknown')) AS oauth_value, c.archived
                FROM {from_clause}
            )
            SELECT GROUPING(plan_value, status_value, oauth_value) AS grouping_mask,
                plan_value, status_value, oauth_value, COUNT(*) AS count,
                COUNT(*) FILTER (WHERE archived IS FALSE) AS active_total,
                COUNT(*) FILTER (WHERE archived IS FALSE AND status_value = 'exported') AS active_exported
            FROM joined GROUP BY GROUPING SETS ((plan_value), (status_value), (oauth_value), ())
            """
        )
        facets, summary_row = _decode_codex_statistics(cur.fetchall())
    total = int(aggregate["total"] or 0)
    summary_total = int(summary_row["total"] or 0)
    summary_exported = int(summary_row["exported"] or 0)
    return {
        "ok": True,
        "accounts": rows,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(total, aggregate["latest"], rows),
        "facets": facets,
        "summary": {"total": summary_total, "exported": summary_exported, "pending": summary_total - summary_exported},
    }


def dashboard_aggregates(*, public_status: bool = False, include_email_status: bool = True) -> dict:
    accounts = _q(record_store.ACCOUNTS)
    jobs = _q(record_store.JOBS)
    codex = _q(record_store.CODEX_CREDENTIALS)
    codex_from_clause = (
        f"{codex} c LEFT JOIN {accounts} a "
        "ON LOWER(BTRIM(COALESCE(c.email, ''))) = LOWER(BTRIM(COALESCE(a.email, '')))"
    )
    email_statistics = {}
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE archived IS FALSE) AS active,
                   COUNT(*) FILTER (WHERE archived IS TRUE) AS archived,
                   COUNT(*) FILTER (WHERE archived IS FALSE AND codex_status = 'success') AS codex_ready
              FROM {accounts}
            """
        )
        account_counts = dict(cur.fetchone())
        cur.execute(
            f"""
            SELECT CASE
                     WHEN LOWER(COALESCE(a.current_plan_type, a.plan_type, '')) = 'free'
                          AND ({_ACCOUNT_PROMO_KIND}) = 'free_trial' THEN 'free_trial_eligible'
                     WHEN LOWER(COALESCE(a.current_plan_type, a.plan_type, '')) = 'free'
                          AND ({_ACCOUNT_PROMO_KIND}) = 'discount'
                          AND a.plus_promo_discount_percentage = 50 THEN 'free_half_price_eligible'
                     WHEN LOWER(COALESCE(a.current_plan_type, a.plan_type, '')) = 'free'
                          AND ({_ACCOUNT_PROMO_KIND}) = 'discount' THEN 'free_discount_eligible'
                     WHEN LOWER(COALESCE(a.current_plan_type, a.plan_type, '')) = 'free'
                          AND ({_ACCOUNT_PROMO_KIND}) IN ('other_promo', 'unknown') THEN 'free_promo_unknown'
                     ELSE COALESCE(NULLIF(LOWER(COALESCE(a.current_plan_type, a.plan_type, '')), ''), 'unknown')
                   END AS plan,
                   COUNT(*) AS count
              FROM {accounts} a
             WHERE a.archived IS FALSE
             GROUP BY 1
            """
        )
        plans = {str(row["plan"]): int(row["count"]) for row in cur.fetchall()}
        status_sql = (
            public_result_status_sql("p.display_status", requested_status_expression="p.job_requested_status")
            if public_status else "p.display_status"
        )
        cur.execute(
            f"""WITH dashboard_jobs AS MATERIALIZED (
                SELECT j.id AS job_id, j.status, j.created_at, j.account_id,
                       j.job_requested_status,
                       j.job_config_password_enabled, j.job_config_plan_check_enabled,
                       j.job_config_twofa_enabled, j.job_config_codex_enabled
                  FROM {jobs} j
            ),
            displayed_jobs AS MATERIALIZED (
                SELECT j.job_id, j.created_at, j.job_requested_status,
                       {_JOB_DISPLAY_STATUS} AS display_status
                  FROM dashboard_jobs j
                  LEFT JOIN {accounts} a ON a.id = j.account_id
            ),
            folded_jobs AS MATERIALIZED (
                SELECT p.created_at, {status_sql} AS status FROM displayed_jobs p
            )
            SELECT COALESCE(status, 'unknown') AS status, COUNT(*) AS count,
                   COUNT(*) FILTER (
                       WHERE LEFT(created_at, 10) = TO_CHAR(CURRENT_DATE, 'YYYY-MM-DD')
                   ) AS today_count
              FROM folded_jobs GROUP BY 1"""
        )
        job_rows = cur.fetchall()
        job_counts = {str(row["status"]): int(row["count"]) for row in job_rows}
        today_counts = {
            str(row["status"]): int(row["today_count"])
            for row in job_rows if row["today_count"]
        }
        if include_email_status:
            pool = _pool_union()
            cur.execute(f"SELECT source, COALESCE(status, 'available') AS status, COUNT(*) AS count FROM ({pool}) p GROUP BY source, status")
            email_statistics["email_status_rows"] = [dict(row) for row in cur.fetchall()]
        cur.execute(
            f"SELECT COUNT(*) FILTER (WHERE c.archived IS FALSE) AS total, "
            f"COUNT(*) FILTER (WHERE c.archived IS FALSE AND {_CODEX_EXPORTED_SQL}) AS exported FROM {codex_from_clause}"
        )
        codex_row = dict(cur.fetchone())
    return {
        "accounts": {key: int(value or 0) for key, value in account_counts.items()} | {"plans": plans},
        "jobs": {"total": sum(job_counts.values()), "counts": job_counts, "today_counts": today_counts},
        **email_statistics,
        "codex": {
            "total": int(codex_row.get("total") or 0),
            "exported": int(codex_row.get("exported") or 0),
            "pending": int(codex_row.get("total") or 0) - int(codex_row.get("exported") or 0),
        },
    }
