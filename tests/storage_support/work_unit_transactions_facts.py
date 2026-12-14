"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def counts_facts():
    require_isolated()
    names = ('team_binding_probes', 'operation_tasks', 'operation_runs',
             'team_outbox', 'team_request_receipts')
    with postgres.connect() as connection:
        return [connection.execute(f'SELECT count(*) FROM {postgres.qualified(name)}').fetchone()[0]
                for name in names]
