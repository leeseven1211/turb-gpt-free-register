"""Worker 状态的实体投影和单语句 fencing 写入。"""
from sqlalchemy import case, extract, func, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.runtime_entities import RuntimeWorker as Worker
from core.storage.orm.session import orm_session


def begin(connection, instance_id, owner_nonce, identity, status):
    statement = insert(Worker).values(
        instance_id=instance_id, owner_nonce=owner_nonce, generation=1,
        **identity, heartbeat_at=func.clock_timestamp(), status=status,
    )
    excluded = statement.excluded
    statement = statement.on_conflict_do_update(
        index_elements=[Worker.instance_id],
        set_={
            'generation': case((Worker.owner_nonce == excluded.owner_nonce, Worker.generation),
                               else_=Worker.generation + 1),
            **{key: getattr(excluded, key) for key in
               ('owner_nonce', 'host', 'pid', 'process_start', 'mode', 'release', 'status')},
            'heartbeat_at': func.clock_timestamp(),
        },
    ).returning(Worker.generation)
    with orm_session(connection) as session:
        return int(session.scalar(statement))


def heartbeat(connection, generation, status):
    statement = update(Worker).where(
        Worker.instance_id == generation.instance_id,
        Worker.owner_nonce == generation.owner_nonce,
        Worker.generation == generation.generation,
    ).values(heartbeat_at=func.clock_timestamp(), status=status).returning(Worker.generation)
    with orm_session(connection) as session:
        return session.scalar(statement) is not None


def read(connection, instance_id):
    columns = [getattr(Worker, key) for key in ('instance_id', 'owner_nonce', 'generation',
               'host', 'pid', 'process_start', 'mode', 'release', 'status')]
    statement = select(*columns, extract('epoch', Worker.heartbeat_at).label('heartbeat_epoch'),
                       extract('epoch', func.clock_timestamp()).label('server_epoch'))
    with orm_session(connection) as session:
        row = session.execute(statement.where(Worker.instance_id == instance_id)).mappings().first()
        return dict(row) if row is not None else None
