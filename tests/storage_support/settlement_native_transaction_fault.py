"""原生结算事务的固定首写、投影、删除与提交回执故障。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated
from tests.storage_support.settlement_fault_matchers import targets


@contextmanager
def native_connection_fault(*, boundary):
    """Inject one driver boundary around the real native transaction.

        BEGIN/SQL/precommit failures roll back through the actual pooled
        connection context. ACK loss is raised only after real commit.
        """
    require_isolated()
    from psycopg import OperationalError
    from psycopg.errors import SerializationFailure
    original=common._connect
    fired=[]
    class CursorProxy:
        def __init__(self,cur,connection):
            self._cur=cur
            self.connection=connection
        def __getattr__(self,name):
            return getattr(self._cur,name)
        def __enter__(self):
            self._cur.__enter__()
            return self
        def __exit__(self,*args):
            return self._cur.__exit__(*args)
        def execute(self,query,params=None,**kwargs):
            normalized=' '.join(str(query).split())
            should_fail=(
                boundary=='first_write' and targets(normalized, 'update', 'operation_runs')
                or boundary=='projection' and targets(normalized, 'update', 'operation_tasks')
                or boundary=='final_delete' and targets(normalized, 'delete', 'account_operation_leases')
            )
            if should_fail and not fired:
                fired.append(boundary)
                raise SerializationFailure('injected_known_rollback')
            self._cur.execute(query,params,**kwargs)
            return self
    class ConnectionProxy:
        def __init__(self,conn):
            self._conn=conn
        def __getattr__(self,name):
            return getattr(self._conn,name)
        def cursor(self,*args,**kwargs):
            return CursorProxy(self._conn.cursor(*args,**kwargs), self)
    @contextmanager
    def connect():
        with original() as conn:
            if boundary=='begin' and not fired:
                with conn.cursor() as cur:
                    cur.execute('BEGIN')
                fired.append(boundary)
                raise SerializationFailure('injected_known_begin_rollback')
            yield ConnectionProxy(conn)
            if boundary=='precommit' and not fired:
                fired.append(boundary)
                raise SerializationFailure('injected_known_precommit_rollback')
        if boundary=='commit_ack_lost' and not fired:
            fired.append(boundary)
            raise OperationalError('injected_commit_ack_lost')
    with patch.object(common,'_connect',side_effect=connect):
        yield fired
