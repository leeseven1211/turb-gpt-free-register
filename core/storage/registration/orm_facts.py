"""注册事实的有限 ORM 操作，始终借用原游标的连接和外层事务。"""
from sqlalchemy import insert, select, update

from core.storage.orm.operation_commands import columns
from core.storage.orm.session import orm_session


def rows(cur, model, *conditions, fields=None, order=(), limit=None, lock=False):
    statement = select(*(fields or columns(model))).where(*conditions).order_by(*order)
    if limit is not None:
        statement = statement.limit(limit)
    if lock:
        statement = statement.with_for_update()
    return execute_rows(cur, statement)


def first(cur, model, *conditions, **options):
    found = rows(cur, model, *conditions, **options)
    return found[0] if found else None


def execute_rows(cur, statement):
    with orm_session(cur.connection) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def change(cur, model, values, *conditions, returning=False):
    statement = update(model).values(**values).where(*conditions)
    if returning:
        result = execute_rows(cur, statement.returning(*columns(model)))
        return result[0] if result else None
    with orm_session(cur.connection) as session:
        return session.execute(statement, execution_options={'synchronize_session': False}).rowcount


def add(cur, model, values):
    found = execute_rows(cur, insert(model).values(**values).returning(*columns(model)))
    return found[0] if found else None
