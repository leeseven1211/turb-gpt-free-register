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


def claim_attempt_version(root_id):
    require_isolated()
    from core.storage import postgres

    with postgres.connect() as conn:
        return conn.execute(
            f"SELECT xmin::text FROM {postgres.qualified('registration_attempts')} WHERE root_job_id=%s",
            (root_id,),
        ).fetchone()[0]


def repeated_claim_holds_attempt(root_id, job_id, address):
    """在重入绑定与外层提交之间，用独立连接探测已有 Attempt 的行锁。"""
    require_isolated()
    from psycopg.errors import LockNotAvailable
    from core.storage import postgres
    from core.storage.email import local_email_claims

    with records.transaction() as owner:
        claim = records.get_row_by(records.LOCAL_EMAIL_CLAIMS, 'address_norm', address, conn=owner)
        pool = local_email_claims.lock_claimed_pool_row(claim['source'], claim['pool_id'], conn=owner)
        local_email_claims.bind_job(owner, pool, claim['source'], claim['id'], 'batch', job_id)
        try:
            with postgres.connect() as probe:
                probe.execute(
                    f"SELECT id FROM {postgres.qualified('registration_attempts')} "
                    "WHERE root_job_id=%s FOR NO KEY UPDATE NOWAIT",
                    (root_id,),
                )
        except LockNotAvailable:
            return True
        return False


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
