"""账号只读筛选与分面 SQL，列表和批量选择共同消费。"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping

from psycopg.sql import Literal  # noqa: F401

from contracts.account_filters import (  # noqa: F401
    ACCOUNT_FILTER_FIELDS,
    PROMOTION_ALIASES,
    PROMOTION_OFFER_VALUES,
    is_promotion_offer_key,
)
from core.accounts.search import (
    REGISTRATION_DRIVERS,
    parse_account_search,
    parse_registration_date_range,
)
from core.operations.presentation import UNCONFIRMED_RESULT_STATUSES  # noqa: F401
from core.storage import (
    postgres as postgres_store,
)
from core.storage import (
    records as record_store,
)
from core.storage.accounts.query_facets import (  # noqa: F401
    _account_facet_predicates,
    _selected_promotion_match,
)
from core.storage.accounts.query_fields import (  # noqa: F401
    _ACCOUNT_ACCESS_TOKEN_PRESENT,
    _ACCOUNT_EMAIL_STATUS,
    _ACCOUNT_PASSWORD_CHANGE_REQUIRED,
    _ACCOUNT_PASSWORD_PRESENT,
    _ACCOUNT_PLAN_VALUE,
    _ACCOUNT_PROMO_KIND,
    _ACCOUNT_PROMOTION_FACET_VALUE,
    _ACCOUNT_PROMOTION_VALUE,
    _ACCOUNT_QUOTA_VALUE,
    _ACCOUNT_RISK_VALUE,
    _ACCOUNT_STATUS,
    _ACCOUNT_TOKEN_EXPIRED,
    _ACCOUNT_TOKEN_LIVE_FAILED,
    _ACCOUNT_TOKEN_STATE,
    _ACCOUNT_TOTP_PRESENT,
    _account_facet_expressions,
    _account_registration_driver_filter_sql,
    _account_registration_driver_sql,
    _filter_values,
    _latest_account_drivers_cte_sql,
    _plus_plan_predicate,
    _registration_driver_matches,
)
from core.storage.accounts.query_promotions import (  # noqa: F401
    _dynamic_offer_filter_values,
    _offer_filter_values,
    _offer_legacy_values,
    _promotion_dynamic_facet_sql,
    _promotion_filter_values,
    _promotion_offer_predicate,
    _promotion_offer_values,
    _promotion_table,
)
from core.storage.accounts.query_registration_cohort import _registration_cohort_source_sql
from core.storage.query_support import (
    _q,
    _text,
)


@dataclass(frozen=True)
class AccountQueryScope:
    """调用边界已确认的可选表能力；编译期间不读取数据库。"""
    team_available: bool = True
    sales_available: bool = True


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


def compile_query(spec: Mapping[str, Any], *, strict: bool = True, exclude_sales: bool = False, scope=None) -> tuple[str, list]:
    """兼容查询入口；可选表能力在调用边界解析，底层只生成 SQL。"""
    from core.accounts.query import normalize_query

    spec = normalize_query(spec, strict=strict)
    from core.storage.accounts.query_scope import resolve_query_scope
    if scope is None:
        scope = resolve_query_scope(spec, exclude_sales=exclude_sales)
    filters = {key: ",".join(value) if isinstance(value, list) else value for key, value in spec["filters"].items()}
    where, params = compile_account_predicates(spec["archived"], ",".join(spec["plan"]), spec["q"],
                                                spec["date_from"], spec["date_to"], filters,
                                                team_scope=spec["team_scope"], plus_scope=spec["plus_scope"],
                                                exclude_sales=exclude_sales, scope=scope)
    return " AND ".join(where) or "TRUE", params
