"""读取 worker 状态；不创建表、不恢复业务。"""
from core.storage import postgres, runtime_workers, runtime_config


def read_worker_status(instance_id):
    with postgres.connect() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        revision = runtime_config.current_revision(conn=conn)
        record = runtime_workers.read_worker(instance_id, conn=conn)
    return record, revision
