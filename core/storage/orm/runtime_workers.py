"""Worker 状态的实体投影和单语句 fencing 写入。"""
from contextlib import contextmanager
from sqlalchemy import case, extract, func, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.runtime_entities import RuntimeWorker as Worker
from core.storage.orm.session import _session, orm_read_session, orm_session


@contextmanager
def _worker_write(connection):
    # 仅本模块两个单语句 CAS 入口使用；历史 autocommit 原子性由同一 DBAPI 连接保留。
    # 不向调用方公开 Session，不切连接选项，也不扩展一般写会话的许可。
    if connection.autocommit:
        with _session(connection, allow_autocommit=True) as session:
            yield session
    else:
        with orm_session(connection) as session:
            yield session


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
    with _worker_write(connection) as session:
        return int(session.scalar(statement))


def heartbeat(connection, generation, status):
    statement = update(Worker).where(
        Worker.instance_id == generation.instance_id,
        Worker.owner_nonce == generation.owner_nonce,
        Worker.generation == generation.generation,
    ).values(heartbeat_at=func.clock_timestamp(), status=status).returning(Worker.generation)
    with _worker_write(connection) as session:
        return session.scalar(statement) is not None


def read(connection, instance_id):
    columns = [getattr(Worker, key) for key in ('instance_id', 'owner_nonce', 'generation',
               'host', 'pid', 'process_start', 'mode', 'release', 'status')]
    statement = select(*columns, extract('epoch', Worker.heartbeat_at).label('heartbeat_epoch'),
                       extract('epoch', func.clock_timestamp()).label('server_epoch'))
    with orm_read_session(connection) as session:
        row = session.execute(statement.where(Worker.instance_id == instance_id)).mappings().first()
        return dict(row) if row is not None else None
