"""Team 事务内的明确领域操作，连接仅在存储层内部持有。"""
from contextlib import contextmanager

from core.storage.teams.unit_reads import TeamReads
from core.storage.teams.unit_writes import TeamWrites
from core.storage.teams.unit_tasks import TeamTasks


class TeamReadUnit(TeamReads):
    def __init__(self, connection):
        self.__connection = connection
        self.__active = True

    @property
    def _db(self):
        if not self.__active:
            raise RuntimeError("Team 工作单元已离开事务范围")
        return self.__connection

    def _invalidate(self):
        self.__active = False
        self.__connection = None


class TeamWorkUnit(TeamReadUnit, TeamWrites, TeamTasks):
    def lock_account(self, account_id):
        from core.storage.teams import repository
        repository._lock_account(self._db, account_id)

    def validate_gateway_fence(self, context):
        from core.storage.teams.execution_tasks import validate_gateway_fence
        validate_gateway_fence(context, self._db)

    def get_account(self, account_id):
        from core.storage import records
        return records.get_row(records.ACCOUNTS, account_id, conn=self._db)

    def submit_operation(self, **values):
        from core.storage.operations.submission import submit_operation
        return submit_operation(conn=self._db, **values)


def unit(value=None):
    """兼容旧 conn= 调用；已有工作单元不重复包装。"""
    return value if isinstance(value, TeamReadUnit) else TeamWorkUnit(value)


@contextmanager
def _scope(connection, *, read_only=False):
    capability = TeamReadUnit(connection) if read_only else TeamWorkUnit(connection)
    try:
        yield capability
    finally:
        capability._invalidate()
