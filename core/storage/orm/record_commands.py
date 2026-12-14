"""共享实体的原子写表达式；每次写入维持一条 SQL。"""
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import ROW_VERSION, patch_values, row_session


def insert_entity(spec, values, connection):
    model = record_model(spec)
    with row_session(connection) as session:
        entity = model(**values)
        session.add(entity)
        session.flush()
        return int(entity.id)


def conflict_insert(spec, key, values, body, connection, *, ignore=False):
    model = record_model(spec)
    # PostgreSQL ON CONFLICT 由 ORM DML 执行；不做先查后写，不加载冲突实体。
    statement = insert(model).values(**values)
    field = getattr(model, key)
    conflict = {"index_elements": [field], "index_where": field.is_not(None)}
    if ignore:
        statement = statement.on_conflict_do_nothing(**conflict)
    else:
        updates = {}
        for name in values:
            if name in {key, "created_at", "data"}:
                continue
            if name in spec.derived and not any(source in body for source in spec.derived[name][0]):
                continue
            updates[name] = getattr(statement.excluded, name)
        updates["data"] = model.data.op("||")(statement.excluded.data)
        statement = statement.on_conflict_do_update(**conflict, set_=updates)
    with row_session(connection) as session:
        result = session.scalar(statement.returning(model.id))
        return int(result) if result is not None else None


def patch_entity(spec, row_id, changes, connection, *, remove_data_keys=(), expected_version=None):
    model = record_model(spec)
    statement = update(model).where(model.id == int(row_id)).values(
        **patch_values(spec, model, changes, remove_data_keys=remove_data_keys),
    ).execution_options(synchronize_session=False)
    if expected_version is not None:
        statement = statement.where(ROW_VERSION == str(expected_version))
    with row_session(connection) as session:
        return session.execute(statement).rowcount > 0
