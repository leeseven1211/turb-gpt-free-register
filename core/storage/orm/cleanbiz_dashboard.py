"""仪表盘普通账号与 Codex 汇总的映射表达式。"""
from sqlalchemy import and_, case, func, select

from core.storage.orm.domain_commands import one, all_rows
from core.storage.orm.record_entities import AccountIdentity as Account, MODELS
from core.storage.orm.cleanbiz_codex import exported

Credential = MODELS["codex_credentials"]


def account_counts(connection):
    return one(connection, select(func.count().label("total"),
        func.count().filter(Account.archived.is_(False)).label("active"),
        func.count().filter(Account.archived.is_(True)).label("archived"),
        func.count().filter(Account.archived.is_(False), Account.codex_status == "success").label("codex_ready")))


def plans(connection):
    plan = func.lower(func.coalesce(Account.current_plan_type, Account.plan_type, ""))
    promo = case(
        (func.lower(func.coalesce(Account.plus_promo_kind, "")).in_(
            ("free_trial", "discount", "other_promo", "none", "unknown")), func.lower(Account.plus_promo_kind)),
        (Account.plus_discount_eligible.is_(True), "discount"),
        (Account.plus_promo_eligible.is_(True) | Account.plus_trial_eligible.is_(True), "unknown"),
        else_="none",
    )
    category = case(
        (and_(plan == "free", promo == "free_trial"), "free_trial_eligible"),
        (and_(plan == "free", promo == "discount", Account.plus_promo_discount_percentage == 50), "free_half_price_eligible"),
        (and_(plan == "free", promo == "discount"), "free_discount_eligible"),
        (and_(plan == "free", promo.in_(("other_promo", "unknown"))), "free_promo_unknown"),
        else_=func.coalesce(func.nullif(plan, ""), "unknown"),
    )
    rows = all_rows(connection, select(category.label("plan"), func.count().label("count"))
        .where(Account.archived.is_(False)).group_by(category))
    return {str(row["plan"]): int(row["count"]) for row in rows}


def codex_counts(connection):
    join = func.lower(func.btrim(func.coalesce(Credential.email, ""))) == func.lower(
        func.btrim(func.coalesce(Account.email, "")))
    return one(connection, select(
        func.count().filter(Credential.archived.is_(False)).label("total"),
        func.count().filter(Credential.archived.is_(False), exported(Credential, Account)).label("exported"),
    ).select_from(Credential).outerjoin(Account, join))
