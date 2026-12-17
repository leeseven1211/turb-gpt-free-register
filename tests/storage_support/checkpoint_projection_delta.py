"""隔离库内观测检查点的行锁、回读和最新归属查询。"""
from contextlib import contextmanager

from tests.storage_support.account_statement_capture import observe_statements


@contextmanager
def observe_writes():
    operations = []

    def record(sql):
        if 'registration_attempts' in sql:
            if sql.startswith('SELECT') and 'FOR UPDATE' in sql:
                operations.append('wide_lock' if 'private_context' in sql else 'lock')
            elif sql.startswith('UPDATE') and 'RETURNING' in sql:
                operations.append('returning')
            else:
                operations.append('other')
        elif sql.startswith('SELECT') and ('registration_jobs' in sql or 'registration_runs' in sql):
            operations.append('owner')

    with observe_statements(record):
        yield operations
