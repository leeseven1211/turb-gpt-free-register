"""连接池复用的独立观测；仅暴露统计、PID 和已关闭标记。"""

from contextlib import ExitStack

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


class PoolReuseProbe:
    def __init__(self, application_name):
        require_isolated()
        self._options = {"application_name": application_name}
        self._pool = postgres._pool_for(postgres.database_url(), self._options)
        self.width = min(8, self._pool.max_size)

    def close(self):
        with postgres._POOL_LOCK:
            for key, value in list(postgres._POOLS.items()):
                if value is self._pool:
                    del postgres._POOLS[key]
        self._pool.close()

    def warm_all(self):
        require_isolated()
        self._pool.resize(min_size=self.width, max_size=self.width)
        self._pool.wait(timeout=10.0)
        with ExitStack() as stack:
            borrowed = [stack.enter_context(postgres.connect(**self._options)) for _ in range(self.width)]
            return {connection.execute("SELECT pg_backend_pid()").fetchone()[0] for connection in borrowed}

    def statistics(self):
        return self._pool.get_stats()

    def borrow_state(self):
        require_isolated()
        with postgres.connect(**self._options) as connection:
            identity = connection.execute("SELECT pg_backend_pid()").fetchone()[0]
        return identity, connection.closed
