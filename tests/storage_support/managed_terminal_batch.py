"""集合终态的真实锁、写入故障和有限查询计量。"""
from contextlib import contextmanager
from threading import get_ident
from time import monotonic
from unittest.mock import patch
from uuid import uuid4

from core.storage.operations import managed_terminal_batch as repository, store
from core.storage.orm import runtime_access as entities
from tests.storage_support.isolation import require_isolated


def submit(intents, domain):
    require_isolated()
    return repository.submit_managed_terminals(tuple(intents), domain=domain, deadline=monotonic() + 5)


@contextmanager
def count_queries():
    require_isolated()
    thread, result = get_ident(), {'logical': 0}
    def observe(method):
        def counted(*args, **kwargs):
            if get_ident() == thread:
                result['logical'] += 1
            return method(*args, **kwargs)
        return counted
    with patch.object(entities, 'rows', observe(entities.rows)), \
            patch.object(entities, 'first', observe(entities.first)), \
            patch.object(entities, 'change', observe(entities.change)):
        yield result


@contextmanager
def hold_row(ticket, kind):
    require_isolated()
    if kind == 'target':
        table, key = 'operation_batch_target_rounds', 'id'
        with store._connect() as connection:
            target = connection.execute(f"SELECT target_round_id FROM {store._table('operation_batch_run_links')} "
                'WHERE run_id=%s', (ticket['run_id'],)).fetchone()['target_round_id']
            connection.execute(f'SELECT id FROM {store._table(table)} WHERE {key}=%s FOR UPDATE', (target,))
            yield
    elif kind in {'resource', 'lease'}:
        table = 'operation_resources' if kind == 'resource' else 'account_operation_leases'
        with store._connect() as connection:
            connection.execute(f'SELECT run_id FROM {store._table(table)} WHERE run_id=%s FOR UPDATE',
                               (ticket['run_id'],))
            yield
    else:
        raise ValueError(kind)


def permits_unlocked(tickets):
    require_isolated()
    from core.storage.operations import permits
    with store._connect() as connection:
        rows = connection.execute(f'SELECT permit_id FROM {permits._permit_table()} '
            'WHERE permit_id=ANY(%s) FOR UPDATE NOWAIT', ([ticket['permit_id'] for ticket in tickets],)).fetchall()
    return len(rows) == len(tickets)


@contextmanager
def suppress_sink(table):
    require_isolated()
    actions = {'operation_runs': 'UPDATE', 'operation_tasks': 'UPDATE', 'operation_events': 'INSERT',
        'account_operation_leases': 'DELETE', 'operation_batch_target_rounds': 'UPDATE',
        'operation_projection_outbox': 'INSERT', 'operation_settlement_receipts': 'INSERT',
        'operation_settlement_cleanup': 'INSERT'}
    action = actions[table]
    with store._connect() as connection:
        connection.execute(f"CREATE FUNCTION {store._table('test_skip_terminal_batch')}() RETURNS trigger "
                           "LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END'")
        connection.execute(f'CREATE TRIGGER test_skip_terminal_batch BEFORE {action} ON {store._table(table)} '
                           f'FOR EACH ROW EXECUTE FUNCTION {store._table("test_skip_terminal_batch")}()')
    try:
        yield
    finally:
        with store._connect() as connection:
            connection.execute(f'DROP TRIGGER test_skip_terminal_batch ON {store._table(table)}')
            connection.execute(f'DROP FUNCTION {store._table("test_skip_terminal_batch")}()')


@contextmanager
def insert_resource_from_terminal_trigger(ticket):
    """终态触发器在本事务增添资源，验证写后新快照会拒绝遗漏的集合。"""
    require_isolated()
    run_id, resource_uuid = int(ticket['run_id']), uuid4().hex
    with store._connect() as connection:
        connection.execute(f"CREATE FUNCTION {store._table('test_terminal_resource_insert')}() RETURNS trigger "
            f"LANGUAGE plpgsql AS $$ BEGIN IF NEW.id={run_id} AND NEW.status='success' "
            "AND OLD.status IS DISTINCT FROM NEW.status THEN "
            f"INSERT INTO {store._table('operation_resources')} "
            '(resource_uuid,run_id,resource_type,provider,external_id,detail) '
            f"VALUES ('{resource_uuid}',NEW.id,'proxy_lease','synthetic','trigger-resource','{{}}'::jsonb); "
            'END IF; RETURN NEW; END $$')
        connection.execute(f'CREATE TRIGGER test_terminal_resource_insert AFTER UPDATE ON '
            f'{store._table("operation_runs")} FOR EACH ROW EXECUTE FUNCTION '
            f'{store._table("test_terminal_resource_insert")}()')
    try:
        yield
    finally:
        with store._connect() as connection:
            connection.execute(f'DROP TRIGGER test_terminal_resource_insert ON {store._table("operation_runs")}')
            connection.execute(f'DROP FUNCTION {store._table("test_terminal_resource_insert")}()')


@contextmanager
def commit_same_intent_before_group_lock(intent, domain):
    """初次回执读后由另一真实事务提交，再观察锁后 fresh 读取。"""
    require_isolated()
    from core.storage.operations import settlements
    original_lock, original_read = repository._lock, repository._receipt_rows
    facts = {'initial_empty': False, 'fresh_saw_receipt': False, 'scalar_receipt': None, 'reads': 0}
    def read(connection, candidates, selected_domain):
        rows = original_read(connection, candidates, selected_domain)
        facts['reads'] += 1
        if facts['reads'] == 1:
            facts['initial_empty'] = not any(rows.values())
        elif facts['scalar_receipt'] is not None:
            facts['fresh_saw_receipt'] = any(rows.values())
        return rows
    def lock(connection, candidates, *, domain):
        facts['scalar_receipt'] = settlements.submit_intent(intent, domain=domain)
        return original_lock(connection, candidates, domain=domain)
    with patch.object(repository, '_lock', lock), patch.object(repository, '_receipt_rows', read):
        yield facts


@contextmanager
def hold_second_lease(ticket):
    """原 final 租约可取，另一条同 Run 租约由独立连接持锁。"""
    require_isolated()
    token = uuid4().hex
    with store._connect() as connection:
        connection.execute(f'INSERT INTO {store._table("account_operation_leases")} '
            '(account_id,resource_family,run_id,lease_token,expires_at) '
            f"SELECT account_id,'isolated-busy-second',run_id,%s,expires_at "
            f'FROM {store._table("account_operation_leases")} WHERE run_id=%s', (token, ticket['run_id']))
    try:
        with store._connect() as connection:
            connection.execute(f'SELECT lease_token FROM {store._table("account_operation_leases")} '
                               'WHERE lease_token=%s FOR UPDATE', (token,))
            yield
    finally:
        with store._connect() as connection:
            connection.execute(f'DELETE FROM {store._table("account_operation_leases")} WHERE lease_token=%s', (token,))
