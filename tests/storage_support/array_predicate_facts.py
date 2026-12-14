"""小型隔离 PostgreSQL 断言：空集合、重复值、NULL 与 BIGINT 边界。"""
from sqlalchemy import BigInteger, Text, literal, select

from core.storage import postgres
from core.storage.orm.array_predicates import array_member
from core.storage.orm.session import orm_session


def membership_results():
    cases = (
        (literal(2**40, BigInteger), [1, 2**40, 2**40], None),
        (literal(1, BigInteger), [], None),
        (literal(1, BigInteger), [None, 2], None),
        (literal('中文', Text), ['中文', '其他', None], Text()),
        (literal(None, Text), [None], Text()),
    )
    with postgres.connect() as conn, orm_session(conn) as session:
        return [session.scalar(select(array_member(expression, values, item_type)))
                for expression, values, item_type in cases]
