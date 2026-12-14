"""邮箱集合事务、提交失败与锁竞争的专用数据库场景。"""
from core.storage import records
from core.storage.email import bulk_mutations, collections, local_imports
from core.email.email_butler import service_facts, usage_reports
from tests.storage_support.email_secret_reads import _CursorCounter
from tests.storage_support.isolation import require_isolated


def import_generic_with_queries(payloads, *, registered=False):
    require_isolated()
    queries = []
    with records.transaction() as conn:
        if registered:
            result = local_imports.import_resources(payloads, source='generic_api', _as_registered=True,
                                                   _conn=_CursorCounter(conn, queries))
        else:
            result = local_imports.import_resources(payloads, source='generic_api',
                                                   _conn=_CursorCounter(conn, queries))
    return result, queries


def import_generic_then_abort(payloads, message="回滚"):
    require_isolated()
    with records.transaction() as conn:
        local_imports.import_resources(payloads, source='generic_api', _conn=conn)
        raise RuntimeError(message)


def enqueue_outlook_imports_then_abort(rows):
    require_isolated()
    with records.transaction() as conn:
        service_facts.enqueue_import_many('outlook', rows, conn=conn)
        raise RuntimeError('回滚')


def enqueue_outlook_imports_twice(rows):
    require_isolated()
    with records.transaction() as conn:
        first = service_facts.enqueue_import_many('outlook', rows, conn=conn)
        second = service_facts.enqueue_import_many('outlook', rows, conn=conn)
    return first, second


def create_butler_return_rows(profile_id, count, prefix, changes):
    require_isolated()
    with records.transaction() as conn:
        return collections.insert_many(conn, records.EMAIL_BUTLER_POOL, [
            {'email': f'{prefix}{number}@example.test', 'status': 'available',
             'inbox_profile_id': profile_id, 'butler_handoff': {
                 'lease_id': f'lease-{prefix}-{number}', 'acquisition_id': f'acq-{prefix}-{number}',
                 'client_id': 'original-client'}, **changes} for number in range(count)])


def delete_butler_with_queries(rows):
    require_isolated()
    queries = []
    with records.transaction() as conn:
        result = bulk_mutations.delete_many([f"email_butler:{row['email']}" for row in rows],
                                           conn=_CursorCounter(conn, queries))
    return result, queries


def delete_butler_then_abort(rows):
    require_isolated()
    with records.transaction() as conn:
        bulk_mutations.delete_many([f"email_butler:{row['email']}" for row in rows], conn=conn)
        raise RuntimeError('before receipt')


def delete_chunk(targets, *, abort=False):
    require_isolated()
    with records.transaction() as conn:
        result = bulk_mutations.delete_many(targets, conn=conn)
        if abort:
            raise RuntimeError('injected failure before block receipt')
        return result


def set_generic_disabled_without_after_commit():
    require_isolated()
    with records.transaction() as conn:
        return bulk_mutations._handle_status_chunk(('generic_api:export@example.test',),
                                                  {'status': 'disabled'}, conn=conn)


def enqueue_butler_return_and_tombstone(pool_id):
    require_isolated()
    with records.transaction() as conn:
        event = service_facts.enqueue_return('email_butler', records.get_row(records.EMAIL_BUTLER_POOL, pool_id),
                                             conn=conn)
        records.patch_row(records.EMAIL_BUTLER_POOL, pool_id, {'status': 'tombstone'}, conn=conn)
        return event


def enqueue_butler_usage_then_abort(row):
    require_isolated()
    with records.transaction() as conn, conn.cursor() as cur:
        usage_reports.enqueue(row['email'], status='used', source='email_butler', row=row, cursor=cur)
        raise RuntimeError('回滚')


def commit_account_under_address_lock(address, success_ready, commit_success, assert_committed):
    require_isolated()
    with records.transaction() as conn:
        records.advisory_xact_lock(conn, 'registered-account:' + address)
        records.insert_row(records.ACCOUNTS, {'email': address, 'access_token': 'concurrent-fixture-at'}, conn=conn)
        success_ready.set()
        assert_committed(commit_success.wait(5))


def probe_connection():
    require_isolated()
    from core.storage import postgres

    with postgres.connect() as conn:
        return conn.execute('SELECT 1').fetchone()


def make_old_allocation_columns_not_null():
    require_isolated()
    from core.storage import postgres

    with records.transaction() as conn:
        for column in ('acquisition_id', 'owner_kind', 'owner_id'):
            conn.execute(f'ALTER TABLE {postgres.qualified(records.EMAIL_ADDRESS_ALLOCATIONS.name)} '
                         f'ALTER COLUMN "{column}" SET NOT NULL')
