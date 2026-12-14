"""退役清理内部映射读写，借用原连接并由原入口提交事务。"""
from sqlalchemy import delete, exists, insert, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from core.storage.orm.retired_entities import ArchiveCleanup, ArchiveIdentity
from core.storage.orm.session import orm_session

IDENTITY_FIELDS = ('kind', 'identity', 'uuid', 'task_id', 'task_uuid', 'run_id',
                   'batch_id', 'source_system', 'source_id', 'retired')


def paths(connection, model):
    with orm_session(connection) as session:
        return list(session.scalars(select(model.path).order_by(model.path)))


def schedule(connection, model, values):
    with orm_session(connection) as session:
        session.execute(pg_insert(model).on_conflict_do_nothing(),
                        [{'path': value} for value in values])


def failed(connection, model, path, code):
    with orm_session(connection) as session:
        session.execute(update(model).where(model.path == path).values(
            attempts=model.attempts + 1, last_error_code=code),
            execution_options={'synchronize_session': False})


def remove(connection, model, path):
    with orm_session(connection) as session:
        session.execute(delete(model).where(model.path == path),
                        execution_options={'synchronize_session': False})


def previous_identities(connection, path):
    model = ArchiveIdentity
    with orm_session(connection) as session:
        rows = session.execute(select(*(getattr(model, key) for key in IDENTITY_FIELDS))
                               .where(model.path == str(path)))
        return {tuple(row)[:2]: tuple(row) for row in rows}


def index_identities(connection, path, pending, version):
    with orm_session(connection) as session:
        if pending:
            session.execute(insert(ArchiveIdentity), [dict(path=str(path), **dict(zip(IDENTITY_FIELDS, item)))
                                                       for item in pending],
                            execution_options={'render_nulls': True})
        session.execute(update(ArchiveCleanup).where(ArchiveCleanup.path == str(path))
                        .values(source_version=version), execution_options={'synchronize_session': False})


def source_version(connection, path):
    with orm_session(connection) as session:
        row = session.execute(select(ArchiveCleanup.source_version).where(ArchiveCleanup.path == path)).first()
        return None if row is None else {'source_version': row[0]}


def clear_identities(connection):
    with orm_session(connection) as session:
        session.execute(delete(ArchiveIdentity).where(~exists(select(ArchiveCleanup.path))),
                        execution_options={'synchronize_session': False})


def scoped_identities(connection, values):
    model = ArchiveIdentity
    with orm_session(connection) as session:
        rows = session.execute(select(model.kind, model.identity, model.uuid, model.retired)
                               .where(model.kind.in_(('task', 'run')),
                                      or_(model.identity.in_(values), model.uuid.in_(values))))
        return [dict(row) for row in rows.mappings()]


def source_retirements(connection, system, identifier):
    model = ArchiveIdentity
    with orm_session(connection) as session:
        return list(session.scalars(select(model.retired).where(
            model.kind == 'task', model.source_system == system,
            or_(model.source_id == identifier, model.identity == identifier))))
