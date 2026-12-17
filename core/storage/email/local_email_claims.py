"""本地邮箱领取、注册关联和结果持久化，均使用调用方事务。"""
from __future__ import annotations

from datetime import datetime
from sqlalchemy import bindparam, func, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import aliased
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.registration_entities import RegistrationFact
from core.storage.orm.session import orm_session

from core.email.inventory_errors import LocalEmailInventoryError
from core.storage import postgres as postgres_store, records as record_store
from core.storage.email.local_inventory import TABLES, inventory_eligibility, table_for_source


def lock_claim_intent(stable_id: str, *, conn) -> tuple[dict | None, dict | None]:
    record_store.advisory_xact_lock(conn, 'local-email-acquisition:' + stable_id)
    remote = record_store.get_row_by(record_store.EMAIL_BUTLER_CLAIM_INTENTS, 'acquisition_id', stable_id, conn=conn)
    if remote:
        return remote, None
    previous = record_store.get_row_by(record_store.LOCAL_EMAIL_CLAIMS, 'acquisition_id', stable_id, conn=conn)
    return None, previous


def lock_claimed_pool_row(source: str, pool_id: int, *, conn) -> dict | None:
    return record_store.get_row(TABLES[source], pool_id, conn=conn, for_update=True)


def lock_available_pool_row(source: str, *, batch: str, conn) -> tuple[int, dict, str] | None:
    """按原顺序锁库存行和完整地址，并在地址锁内重查资格。"""
    spec = table_for_source(source)
    eligible, params = inventory_eligibility(source, batch_id=batch)
    predicate = trusted_clause(eligible, params)
    model = aliased(record_model(spec), name='p')
    while True:
        statement = select(model.id, model.email).where(predicate).order_by(model.id).limit(
            1).with_for_update(of=model, skip_locked=True)
        with orm_session(conn) as session:
            candidate = session.execute(statement).mappings().first()
        if not candidate:
            return None
        address = str(candidate['email']).strip().lower()
        record_store.advisory_xact_lock(conn, 'registered-account:' + address)
        statement = select(model).where(model.id == candidate['id'], predicate)
        with orm_session(conn) as session:
            locked = session.scalar(statement)
            if locked is None:
                continue
            return candidate['id'], record_store.merge_row(spec, entity_row(spec, locked)), address


def save_claim(source: str, pool_id: int, original: dict, address: str, *,
               stable_id: str, owner_kind: str, owner_id: str, conn) -> tuple[int, dict]:
    spec = TABLES[source]
    profile_id = ((original.get('derivation_policy') or {}).get('inbox_profile_id')
                  if source == 'icloud_hide' else original.get('inbox_profile_id'))
    claim_id = record_store.insert_row(record_store.LOCAL_EMAIL_CLAIMS, {
        'acquisition_id': stable_id, 'owner_kind': owner_kind, 'owner_id': owner_id,
        'source': source, 'pool_id': pool_id, 'address_norm': address, 'status': 'claimed',
        'inbox_profile_id': profile_id,
    }, conn=conn)
    rows = record_store.patch_rows_where_returning(spec, where=lambda pool: pool.id == pool_id, changes={
        'status': 'used', 'used_at': datetime.now().isoformat(), 'local_acquisition_id': stable_id,
        'local_owner_kind': owner_kind, 'local_owner_id': owner_id,
        'local_inbox_profile_id': profile_id,
    }, conn=conn)
    if not rows:
        raise LocalEmailInventoryError('local_email_identity_unavailable', '领取时原本地完整邮箱已不存在')
    return claim_id, rows[0]


def _bind_attempt(conn, root_id: int, changes: dict) -> None:
    """保留原 UPDATE 的行锁，同一意图重入时只修复已变化的字段。"""
    model = RegistrationFact
    locked = select(model.id, model.email, model.email_snapshot, model.email_source, model.data).where(
        model.root_job_id == root_id,
    ).with_for_update(key_share=True).cte('locked_attempt')
    values = {
        'email': changes['email'], 'email_snapshot': changes['email'], 'email_source': changes['email_source'],
        'data': locked.c.data.op('||')(bindparam('local_claim_changes', changes, type_=JSONB)),
    }
    changed = or_(*(getattr(locked.c, key).is_distinct_from(value) for key, value in values.items()))
    statement = update(model).where(model.id == locked.c.id, changed).values(
        **values, updated_at=func.now(),
    ).execution_options(synchronize_session=False)
    with orm_session(conn) as session:
        session.execute(statement)


def bind_job(conn, row: dict, source: str, claim_id: int, batch_id: str, job_id: int | None) -> None:
    changes = {'email': row['email'], 'email_source': source, 'email_lease_id': f'local:{claim_id}'}
    if job_id is not None:
        job = record_store.get_row(record_store.JOBS, int(job_id), conn=conn, for_update=True)
        if not job:
            raise LocalEmailInventoryError('local_email_job_missing', '领取所属注册任务不存在')
        if job.get('email') and str(job['email']).lower() != str(row['email']).lower():
            raise LocalEmailInventoryError('email_derivation_identity_conflict', '注册任务已绑定其他完整邮箱')
        if any(job.get(key) != value for key, value in changes.items()):
            record_store.patch_row(record_store.JOBS, job['id'], changes, conn=conn)
        root_id = int(job.get('root_job_id') or job['id'])
        if root_id != int(job_id):
            root = record_store.get_row(record_store.JOBS, root_id, conn=conn, for_update=True)
            if root and root.get('email') and str(root['email']).lower() != str(row['email']).lower():
                raise LocalEmailInventoryError('email_derivation_identity_conflict', '根任务已绑定其他完整邮箱')
            if root and any(root.get(key) != value for key, value in changes.items()):
                record_store.patch_row(record_store.JOBS, root_id, changes, conn=conn)
        attempts = postgres_store.qualified('registration_attempts')
        with conn.cursor() as cursor:
            cursor.execute('SELECT to_regclass(%s) AS relation', (attempts,))
            if cursor.fetchone()['relation']:
                _bind_attempt(conn, root_id, changes)
        batch_id = batch_id or str(job.get('batch_id') or '')
    if batch_id:
        key = batch_id + '\x1f' + str(row['email']).lower()
        previous = record_store.get_row_by(record_store.REGISTRATION_BATCH_EMAIL_CLAIMS, 'claim_key', key, conn=conn)
        if previous and previous.get('job_id') != job_id:
            raise LocalEmailInventoryError('email_derivation_identity_conflict', '本批次其他任务已领取该邮箱')
        if not previous:
            record_store.insert_row(record_store.REGISTRATION_BATCH_EMAIL_CLAIMS, {
                'claim_key': key, 'batch_id': batch_id, 'email': str(row['email']).lower(),
                'job_id': job_id, 'email_source': source, 'claimed_at': datetime.now().isoformat(),
            }, conn=conn)


def lock_outcome_target(address: str, source: str | None, *, conn) -> tuple[str, dict | None, dict | None] | None:
    """先锁原库存行，调用方用同一事务提交结果与使用证据。"""
    previous = record_store.get_row_by(record_store.LOCAL_EMAIL_CLAIMS, 'address_norm', address, conn=conn)
    if previous:
        if source and source != previous['source']:
            raise LocalEmailInventoryError('email_derivation_identity_conflict', '本地领取结果来源不一致')
        source = previous['source']
        return source, previous, lock_claimed_pool_row(source, previous['pool_id'], conn=conn)
    # Butler 人工库存只使用本地结果，即使仅做了预览/收码也不远端释放。
    if source not in {'email_butler', 'icloud_hide'}:
        return None
    row = record_store.get_row_by(TABLES[source], 'email', address, lower=True, conn=conn)
    if not row:
        return None
    return source, None, lock_claimed_pool_row(source, row['id'], conn=conn)


def save_outcome(source: str, row: dict, previous: dict | None, status: str, note, *, conn) -> None:
    # 删除只移除列表素材，不抹掉迟到的成功事实，也不复活已删除行。
    changes = {} if row.get('status') == 'tombstone' or row.get('pool_deleted_at') else {'status': status}
    if note is not None:
        changes['note'] = str(note)
    record_store.patch_row(TABLES[source], row['id'], changes, conn=conn)
    if previous:
        record_store.patch_row(record_store.LOCAL_EMAIL_CLAIMS, previous['id'], {'status': status}, conn=conn)
