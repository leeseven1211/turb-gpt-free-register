"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations

from core.storage.email.service_fact_work import publication_work



def get_butler_email(email: str) -> dict | None:
    import core.storage.email.local_imports as legacy
    return legacy.record_store.get_row_by(legacy.record_store.EMAIL_BUTLER_POOL, 'email', str(email or '').strip(), lower=True)



def pool_mutation_protected(row: dict | None, *, conn=None) -> bool:
    """现存账号关联完整地址时阻止删除；历史成功本身不阻止本地清理。"""
    import core.storage.email.local_imports as legacy
    if row is None:
        return False
    from core.storage.email.ownership import pool_protection

    def check(current):
        return pool_protection(row, conn=current)[0]

    if conn is not None:
        return check(conn)
    with legacy.record_store.transaction() as current:
        return check(current)



def set_butler_status(email: str, *, status: str, note=None) -> bool:
    import core.storage.email.local_imports as legacy
    address = str(email or '').strip().lower()
    with legacy.record_store.transaction() as conn:
        row = legacy.record_store.get_row_by(legacy.record_store.EMAIL_BUTLER_POOL, 'email', address, lower=True, conn=conn, for_update=True)
        if row is None:
            return False
        if row.get('status') == 'tombstone':
            raise ValueError('local_email_deleted: 邮箱已删除，不能恢复为可用')
        if row.get('status') == 'pending_sync':
            raise ValueError('service_fact_sync_pending: 导入服务事实尚未确认，请重试同步')
        legacy.record_store.advisory_xact_lock(conn, 'registered-account:' + address)
        if status == 'available' and str(row.get('status') or '').strip().lower() == 'replaced':
            raise ValueError('换绑后邮箱不能恢复为可用')
        changes = {'status': status}
        if status == 'available':
            changes['used_at'] = None
        else:
            changes['used_at'] = row.get('used_at') or legacy.datetime.now().isoformat(timespec='seconds')
        if note is not None:
            changes['note'] = note
        return legacy.record_store.patch_row(legacy.record_store.EMAIL_BUTLER_POOL, row['id'], changes, conn=conn)



def delete_butler_email(email: str) -> bool:
    """Preserve a tombstone so a later paste cannot revive removed stock."""
    import core.storage.email.local_imports as legacy
    address = str(email or '').strip().lower()
    with legacy.record_store.transaction() as conn:
        row = legacy.record_store.get_row_by(legacy.record_store.EMAIL_BUTLER_POOL, 'email', address, lower=True, conn=conn, for_update=True)
        legacy.record_store.advisory_xact_lock(conn, 'registered-account:' + address)
        if not row:
            return False
        if row.get('status') == 'tombstone':
            return True
        if legacy.pool_mutation_protected(row, conn=conn):
            return False
        from core.email.email_butler import service_facts
        event = service_facts.enqueue_return('email_butler', row, conn=publication_work(conn))
        changed = legacy.record_store.patch_row(legacy.record_store.EMAIL_BUTLER_POOL, row['id'], {
            'status': 'tombstone', 'service_tags': service_facts.permanent_tags(row.get('service_tags')),
            'deleted_at': legacy.datetime.now().isoformat(timespec='seconds'),
            'pool_deleted_at': legacy.datetime.now().isoformat(timespec='seconds'),
            'return_sync_state': (event or {}).get('state', 'not_required'),
        }, conn=conn)
    return changed



def butler_email_secret(email: str, field: str) -> str:
    import core.storage.email.local_imports as legacy
    row = legacy.get_butler_email(email)
    if row is None:
        raise LookupError('邮箱不存在')
    if field == 'copy_line':
        return row['email']
    raise ValueError('Butler 导入邮箱仅支持复制完整地址，连接凭据不作为邮箱素材导出')
