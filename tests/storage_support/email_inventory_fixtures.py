"""有限邮箱来源的本地合成库存和查询，不接收表或连接。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated

_TABLES = {
    'outlook': records.OUTLOOK_POOL,
    'generic_api': records.GENERIC_API_POOL,
    'cloudflare_domain': records.DOMAIN_POOL,
    'icloud_hide': records.ICLOUD_HIDE_POOL,
    'email_butler': records.EMAIL_BUTLER_POOL,
}


def create_mailbox(source, payload):
    require_isolated()
    return records.insert_row(_TABLES[source], payload)


def update_mailbox(source, row_id, changes):
    require_isolated()
    return records.patch_row(_TABLES[source], row_id, changes)


def snapshot_mailbox(source, row_id):
    require_isolated()
    return records.get_row(_TABLES[source], row_id)


def apply_pool_mutation(operation, targets, parameters):
    require_isolated()
    from core.storage.email import bulk_mutations

    handler = (bulk_mutations._handle_status_chunk if operation == 'email_pool_status'
               else bulk_mutations._handle_delete_chunk)
    with records.transaction() as conn:
        return handler(targets, parameters, conn=conn)


def allocate_and_abort(profile_id, job_id, assert_bound):
    require_isolated()
    from core.storage.email import address_allocations as allocations

    with records.transaction() as conn:
        row = allocations.allocate_address(source='icloud_hide', acquisition_id='rollback-root',
            owner_kind='registration_root', owner_id='rollback-root', inbox_profile_id=profile_id,
            job_id=job_id, conn=conn)
        job = records.get_row(records.JOBS, job_id, conn=conn)
        assert_bound(job['email_address_id'], row['id'])
        raise RuntimeError('rollback')
