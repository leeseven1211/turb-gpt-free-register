"""旧注册 Job 邮箱来源的集合映射读取，保留来源优先级及两次查询。"""

from sqlalchemy import Text, func, literal, select, union_all

from core.storage import records
from core.storage.email.order_entities import MailProviderOrder as Order
from core.storage.orm import closing_job_access as mapped
from core.storage.orm.record_entities import record_model


def read_sources(cur, emails: list[str], tables) -> tuple[list[dict], dict[str, str]]:
    allocation = record_model(records.EMAIL_ADDRESS_ALLOCATIONS, schema='record')
    claim = record_model(records.LOCAL_EMAIL_CLAIMS, schema='record')
    account_email = func.lower(mapped.Account.email, type_=Text)
    choices = [
        select(allocation.address_norm.label('email'), allocation.source,
               literal(0).label('priority'), allocation.id).where(
            mapped.any_values(allocation.address_norm, emails),
            func.split_part(allocation.address_norm, '@', 1).like('%+%')),
        select(account_email.label('email'), mapped.Account.email_source.label('source'),
               literal(1).label('priority'), mapped.Account.id).where(mapped.any_values(account_email, emails)),
        select(claim.address_norm.label('email'), claim.source,
               literal(2).label('priority'), claim.id).where(mapped.any_values(claim.address_norm, emails)),
    ]
    for index, (source, spec) in enumerate(tables.items()):
        model = record_model(spec, schema='record')
        email = func.lower(model.email, type_=Text)
        choices.append(select(email.label('email'), literal(source, type_=Text).label('source'),
                              literal(index + 3).label('priority'), model.id)
                       .where(mapped.any_values(email, emails)))
    rows = mapped.registration(cur, union_all(*choices)).fetchall()
    email = func.lower(Order.email, type_=Text)
    durable_rows = mapped.registration(cur, select(email.label('email'), func.min(Order.provider).label('source'))
        .where(mapped.any_values(email, emails)).group_by(email)
        .having(func.count(Order.provider.distinct()) == 1)).fetchall()
    return rows, {row['email']: row['source'] for row in durable_rows}
