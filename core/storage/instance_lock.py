"""实例专用会话锁；验证只检查原连接，绝不重新获取或重加锁。"""
from dataclasses import dataclass
from typing import Callable


class InstanceLockError(RuntimeError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class SessionIdentity:
    backend_pid: int


class InstanceLock:
    """仅提供获取、校验、释放及后端身份，不暴露数据库连接。"""
    def __init__(self, key: tuple[int, int], *, connector: Callable | None = None):
        self._key = key
        self._connector = connector
        self._connection = None
        self._identity = None
        self._attempted = False

    @property
    def identity(self) -> SessionIdentity | None:
        return self._identity

    def acquire(self) -> SessionIdentity:
        if self._attempted:
            raise InstanceLockError('owner_not_restartable')
        self._attempted = True
        from core.storage import postgres
        try:
            self._connection = (self._connector or postgres.connect_dedicated)()
        except Exception:
            raise InstanceLockError('owner_connect_failed') from None
        if self._connection.autocommit is not True or self._connection.closed:
            raise InstanceLockError('owner_connection_invalid')
        row = self._connection.execute(
            'SELECT pg_try_advisory_lock(%s::integer, %s::integer), pg_backend_pid()',
            self._key).fetchone()
        if not row or row[0] is not True:
            raise InstanceLockError('owner_database_busy')
        if len(row) != 2 or type(row[1]) is not int or row[1] <= 0:
            raise InstanceLockError('owner_connection_invalid')
        self._identity = SessionIdentity(row[1])
        return self._identity

    def session_valid(self) -> bool:
        """本地会话可用性，不获取新连接或发出 SQL。"""
        return self._connection is not None and not self._connection.closed and self._identity is not None

    def verify(self) -> str:
        """返回稳定失主原因；SQL/驱动异常沿调用方原兜底路径处理。"""
        if not self.session_valid():
            return 'owner_connection_lost'
        unsigned_key = tuple(value & 0xffffffff for value in self._key)
        row = self._connection.execute('''SELECT EXISTS (
            SELECT 1 FROM pg_catalog.pg_locks
            WHERE locktype = 'advisory' AND pid = pg_backend_pid()
              AND classid = %s::oid AND objid = %s::oid AND objsubid = 2
              AND mode = 'ExclusiveLock' AND granted
        ), pg_backend_pid()''', unsigned_key).fetchone()
        if not row or row[0] is not True:
            return 'owner_lock_lost'
        if len(row) != 2 or type(row[1]) is not int or row[1] != self._identity.backend_pid:
            return 'owner_connection_lost'
        return ''

    def release(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
