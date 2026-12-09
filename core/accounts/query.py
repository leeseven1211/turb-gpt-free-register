"""账号列表和批量固定名单共用的版本化查询契约。"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Any, Mapping

from contracts.account_filters import (
    ACCOUNT_FILTER_FIELDS, PLUS_SCOPES, PROMOTION_ALIASES,
    PROMOTION_OFFER_VALUES as PROMOTION_OFFER_VALUES, is_promotion_offer_key,
)

FILTER_FIELDS = tuple(ACCOUNT_FILTER_FIELDS)
STATIC_VALUES = {key: frozenset(item.values) for key, item in ACCOUNT_FILTER_FIELDS.items() if item.values}


class AccountQueryError(ValueError):
    """可定位到字段的查询格式错误。"""

    def __init__(self, message: str, field: str = "query"):
        super().__init__(message)
        self.field = field


def _values(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        value = value.split(",")
    if not isinstance(value, (list, tuple)) or any(not isinstance(item, str) for item in value):
        raise AccountQueryError("列筛选必须为字符串数组。")
    if len(value) > 100:
        raise AccountQueryError("单列筛选值过多。")
    result = {item.strip().lower() for item in value if item.strip()}
    if any(len(item) > 200 for item in result):
        raise AccountQueryError("筛选值过长。")
    return sorted(result)


def normalize_query(raw: Mapping[str, Any] | None, *, strict: bool = True) -> dict:
    """规范化请求；旧列表兼容入口保留既有宽松日期/归档解析。"""
    if raw is None:
        raw = {}
    if not isinstance(raw, Mapping):
        raise AccountQueryError("账号筛选必须是对象。")
    known = {"schema_version", "entity", "archived", "team_scope", "plus_scope", "date_from", "date_to", "q", "plan", "filters", "order", "limit"}
    if strict and set(raw) - known:
        raise AccountQueryError("存在不支持的查询字段。", sorted(set(raw) - known)[0])
    version = raw.get("schema_version", 1)
    if isinstance(version, bool) or not isinstance(version, int) or version != 1 or raw.get("entity", "account") != "account":
        raise AccountQueryError("不支持的账号查询版本或实体。")
    archived = str(raw.get("archived", "0")).lower().strip()
    archived = {"1": "only", "true": "only", "yes": "only", "include": "all"}.get(archived, archived)
    if archived not in {"0", "only", "all"}:
        if strict:
            raise AccountQueryError("归档范围无效。", "archived")
        archived = "0"
    team_scope = raw.get("team_scope", "all")
    if not isinstance(team_scope, str) or team_scope not in {"all", "team", "non_team"}:
        raise AccountQueryError("Team 账号范围无效。", "team_scope")
    plus_scope = raw.get("plus_scope", "all")
    if plus_scope not in PLUS_SCOPES:
        raise AccountQueryError("Plus 账号范围无效。", "plus_scope")
    dates = {}
    for field in ("date_from", "date_to"):
        value = raw.get(field) or ""
        if not isinstance(value, str):
            raise AccountQueryError("日期必须使用 YYYY-MM-DD。", field)
        if value and strict:
            try:
                if date.fromisoformat(value).isoformat() != value:
                    raise ValueError
            except ValueError:
                raise AccountQueryError("日期必须使用 YYYY-MM-DD。", field) from None
        dates[field] = value[:10]
    if strict and dates["date_from"] and dates["date_to"] and dates["date_from"] > dates["date_to"]:
        raise AccountQueryError("开始日期不能晚于结束日期。", "date_to")
    filters = raw.get("filters") or {}
    if not isinstance(filters, Mapping):
        raise AccountQueryError("列筛选必须是对象。", "filters")
    if strict and set(filters) - set(FILTER_FIELDS):
        raise AccountQueryError("存在不支持的列筛选。", "filters")
    clean = {}
    for key, field in ACCOUNT_FILTER_FIELDS.items():
        if field.type == "text":
            value = filters.get(key, "")
            if not isinstance(value, str) or len(value) > 1000:
                raise AccountQueryError("文本筛选格式无效或过长。", key)
            clean[key] = value.strip()
        else:
            clean[key] = _values(filters.get(key))
    clean["promotion"] = sorted({v for old in clean["promotion"] for v in PROMOTION_ALIASES.get(old, (old,))})
    if strict:
        for key, allowed in STATIC_VALUES.items():
            unsupported = set(clean[key]) - allowed
            if key == "promotion":
                unsupported = {value for value in unsupported if not is_promotion_offer_key(value)}
            if unsupported:
                raise AccountQueryError("列筛选包含不支持的值。", key)
    q = raw.get("q") or ""
    if not isinstance(q, str) or len(q) > 1000:
        raise AccountQueryError("搜索内容格式无效或超过 1,000 字符。", "q")
    from core.accounts.search import parse_account_search
    parse_account_search(q)
    order = raw.get("order") or [{"field": "id", "direction": "desc"}]
    if order != [{"field": "id", "direction": "desc"}]:
        raise AccountQueryError("当前支持按账号 ID 倒序选择。", "order")
    limit = raw.get("limit")
    if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100000):
        raise AccountQueryError("账号范围上限必须为 1 至 100,000 的整数。", "limit")
    return {"schema_version": 1, "entity": "account", "archived": archived, "team_scope": team_scope, "plus_scope": plus_scope, **dates,
            "q": q.strip(), "plan": _values(raw.get("plan")), "filters": clean,
            "order": order, "limit": limit}


def from_legacy(*, archived="0", team_scope="all", plus_scope="all", plan="", q="", date_from="", date_to="", filters=None) -> dict:
    values = dict(filters or {})
    if not values.get("promotion") and values.get("trial"):
        values["promotion"] = values["trial"]
    return normalize_query({"archived": archived, "team_scope": team_scope, "plus_scope": plus_scope, "plan": plan, "q": q,
                            "date_from": date_from, "date_to": date_to, "filters": values}, strict=False)


def compile_query(spec: Mapping[str, Any], *, strict: bool = True, exclude_sales: bool = False, scope=None) -> tuple[str, list]:
    """兼容查询入口；可选表能力在调用边界解析，底层只生成 SQL。"""
    spec = normalize_query(spec, strict=strict)
    from core.storage.accounts.query import compile_account_predicates
    from core.storage.accounts.query_scope import resolve_query_scope
    if scope is None:
        scope = resolve_query_scope(spec, exclude_sales=exclude_sales)
    filters = {key: ",".join(value) if isinstance(value, list) else value for key, value in spec["filters"].items()}
    where, params = compile_account_predicates(spec["archived"], ",".join(spec["plan"]), spec["q"],
                                                spec["date_from"], spec["date_to"], filters,
                                                team_scope=spec["team_scope"], plus_scope=spec["plus_scope"],
                                                exclude_sales=exclude_sales, scope=scope)
    return " AND ".join(where) or "TRUE", params


def query_hash(spec: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(normalize_query(spec), sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def query_schema() -> dict:
    return {"version": 1, "entity": "account", "order": [{"field": "id", "direction": "desc"}],
            "team_scope": {"type": "string", "enum": ["all", "team", "non_team"], "default": "all"},
            "plus_scope": {"type": "string", "enum": list(PLUS_SCOPES), "default": "all"},
            "fields": [field.schema() for field in ACCOUNT_FILTER_FIELDS.values()]}
