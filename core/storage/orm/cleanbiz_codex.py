"""Codex 列表的映射字段与已保存历史 JSON 兼容表达式。"""
from sqlalchemy import BigInteger, case, cast, func, or_
from sqlalchemy.dialects.postgresql import JSONB


def sub2api_id(credential, account):
    extra = account.data["extra_json"]
    extra_text = extra.astext
    value = case(
        (func.jsonb_typeof(extra) == "object", extra["sub2api_account_id"].astext),
        ((func.jsonb_typeof(extra) == "string") & (func.left(func.btrim(extra_text), 1) == "{"),
            cast(extra_text, JSONB)["sub2api_account_id"].astext),
        else_=None,
    )
    return func.coalesce(func.nullif(func.btrim(value), ""),
        func.nullif(func.btrim(credential.data["sub2api_account_id"].astext), ""))


def exported(credential, account):
    return or_(credential.exported_count > 0,
        func.coalesce(cast(func.nullif(credential.data["sub2_uploaded_count"].astext, ""), BigInteger), 0) > 0,
        func.nullif(func.btrim(sub2api_id(credential, account)), "").is_not(None))


def predicates(filters, credential, account):
    def value(name):
        return str(filters.get(name) or "").strip()
    conditions = []
    archived = value("archived").lower()
    if archived in {"1", "true", "yes", "only"}:
        conditions.append(credential.archived.is_(True))
    elif archived not in {"all", "include"}:
        conditions.append(credential.archived.is_(False))
    remote = sub2api_id(credential, account)
    query = value("q")
    if query:
        conditions.append(or_(credential.filename.ilike(f"%{query}%"),
            *(func.coalesce(field, "").ilike(f"%{query}%") for field in (credential.email, credential.account_id, remote))))
    for name in ("plan", "oauth_status"):
        selected = value(name).lower()
        if selected:
            conditions.append(func.lower(func.coalesce(getattr(credential, name), "")) == selected)
    status = value("status").lower()
    if status in {"exported", "unexported"}:
        expression = exported(credential, account)
        conditions.append(expression if status == "exported" else ~expression)
    if value("account_id"):
        conditions.append(func.coalesce(credential.account_id, "").ilike(f"%{value('account_id')}%"))
    if value("sub2api_id"):
        conditions.append(func.coalesce(remote, "") == value("sub2api_id"))
    if value("expired_date"):
        conditions.append(func.left(func.coalesce(credential.oauth_expires_at, credential.data["expired"].astext, ""), 10)
            == value("expired_date")[:10])
    stamp = func.left(func.coalesce(credential.mtime, credential.updated_at), 10)
    if value("date_from"):
        conditions.append(stamp >= value("date_from")[:10])
    if value("date_to"):
        conditions.append(stamp <= value("date_to")[:10])
    return conditions
