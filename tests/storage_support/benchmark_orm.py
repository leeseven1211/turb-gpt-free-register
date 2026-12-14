"""基准 ORM 回归使用的小集合与独立数据库事实。"""
from core.storage import postgres
from core.storage.benchmarks.history_statements import history_statements
from core.storage.orm.session import orm_session
from tests.storage_support.isolation import require_isolated


def seed_small_history(batch_id, account_ids):
    require_isolated()
    statements = history_statements(rows=6, token='small-history', batch_id=batch_id, account_ids=account_ids)
    with postgres.connect() as connection, orm_session(connection) as session:
        for statement in statements[:-1]:
            session.execute(statement, execution_options={'synchronize_session': False})
        return tuple(session.execute(statements[-1]).one())


def history_facts(batch_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f'SELECT status,success_count FROM {postgres.qualified("operation_batches")} WHERE id=%s', (batch_id,))
        batch = cursor.fetchone()
        cursor.execute(f'''SELECT COUNT(*), MIN(EXTRACT(EPOCH FROM (now() - created_at))),
            MAX(EXTRACT(EPOCH FROM (now() - created_at))) FROM {postgres.qualified("operation_tasks")}
            WHERE batch_id=%s''', (batch_id,))
        return batch, cursor.fetchone()


def legacy_event_facts(task_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f'SELECT status,result_summary FROM {postgres.qualified("account_action_tasks")} WHERE id=%s', (task_id,))
        task = cursor.fetchone()
        cursor.execute(f'SELECT COUNT(*) FROM {postgres.qualified("account_action_events")} WHERE task_id=%s', (task_id,))
        return task, cursor.fetchone()[0]


def workspace_facts():
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f'SELECT purchased_seats,members_synced_at,invitations_synced_at,last_synced_at FROM {postgres.qualified("team_workspaces")}')
        return cursor.fetchone()
