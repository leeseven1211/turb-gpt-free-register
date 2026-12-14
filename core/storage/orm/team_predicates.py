"""Team 的身份规范化与公开参数等号保持旧 SQL NULL 语义。"""
from sqlalchemy import and_, func, or_
from core.storage.orm.domain_commands import equal


def normalized(field):
    return func.lower(func.btrim(func.coalesce(field, "")))


def identity(model, account_id, email, match_email, *, email_field="email"):
    return or_(equal(model.account_id, account_id), and_(model.account_id.is_(None), match_email,
        normalized(getattr(model, email_field)) == email))
