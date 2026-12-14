"""心跳写入的受限事务入口；运行时回调不接触连接。"""
from core.storage import postgres, runtime_workers


def begin_generation(instance_id, owner_nonce, identity, *, require_owner):
    with postgres.connect() as conn:
        runtime_workers.ensure_tables(conn)
        require_owner()
        return runtime_workers.begin_generation(instance_id, owner_nonce, identity, conn=conn)


def write(generation, status, *, prepare):
    with postgres.connect() as conn:
        # 获取池连接可能阻塞；检查必须保留在获取连接之后、同一写事务之前。
        current = prepare(status)
        return runtime_workers.heartbeat(generation, current, conn=conn)
