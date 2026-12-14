"""兼容投影的映射操作，只使用现有事务及投影 schema。"""
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.operation_commands import columns, operation_session
from core.storage.orm.operation_entities import OperationBatch, OperationTask, OperationRun, OperationEvent, RegistrationAttempt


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
    with operation_session(cur.connection) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def change(cur, model, values, *conditions, returning=False):
    statement = update(model).values(**values).where(*conditions)
    if returning:
        found = execute_rows(cur, statement.returning(*columns(model)))
        return found[0] if found else None
    with operation_session(cur.connection) as session:
        return session.execute(statement, execution_options={'synchronize_session': False}).rowcount


def upsert(cur, model, values, changes, *, returning=True, where=None):
    statement = insert(model).values(**values)
    statement = statement.on_conflict_do_update(
        index_elements=[model.source_system, model.source_id], set_=changes(statement.excluded), where=where)
    if returning:
        return execute_rows(cur, statement.returning(model.id))[0]['id']
    with operation_session(cur.connection) as session:
        session.execute(statement)
