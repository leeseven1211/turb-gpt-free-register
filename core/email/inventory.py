"""本地库存是新邮箱领取的唯一事实；收件连接仍由原来源固定保存。"""
from __future__ import annotations

import uuid

from core.email.inventory_errors import LocalEmailInventoryError
from core.email.resource_lifetime import require_usable
from core.storage.email.inventory_work import inventory_scope
from core.storage.email import local_inventory
from core.storage.email.local_inventory import sources

# 历史调用只使用键的顺序与成员关系；不再向业务暴露 TableSpec。
TABLES = sources()
from core.storage.email.local_inventory import availability as availability, find_local_email as find_local_email
from core.storage.email.local_inventory import has_claim as has_claim, import_conflict as import_conflict, summary as summary


def record_outcome(address: str, *, source: str | None = None, status='used', note=None) -> bool:
    """本地领取只更新本地结果；未知结果与 available 回收请求仍保留原占用。"""
    address = str(address or '').strip().lower()
    with inventory_scope() as work:
        target = work.lock_outcome_target(address, source)
        if target is None:
            return False
        source, previous, row = target
        if previous and not row:
            return True
        work.lock_registered_address(address)
        normalized = str(status or '').strip().lower()
        if normalized in {'request_unknown', 'unknown', 'running', 'reserved', 'available'}:
            return True
        normalized = {'success': 'used', 'succeeded': 'used', 'registered': 'used'}.get(normalized, normalized)
        if normalized not in {'used', 'failed', 'disabled', 'replaced', 'retired'}:
            raise LocalEmailInventoryError('local_email_status_invalid', '不支持的本地邮箱结果状态')
        from core.email.email_butler.usage_reports import enqueue, has_success
        cursor = work.usage()
        if normalized != 'used' and has_success(address, cursor=cursor):
            return True
        enqueue(address, status=normalized, source=source, row=row, claim=previous, cursor=cursor)
        work.save_outcome(source, row, previous, normalized, note)
        return True


def claim(source: str, *, owner_kind=None, owner_id=None, acquisition_id=None,
          batch_id=None, job_id=None) -> dict | None:
    """同事务领取本地行并保存业务意图；重入只恢复原完整地址。"""
    local_inventory.validate_source(source)
    stable_id = str(acquisition_id or (f'local-job:{job_id}' if job_id is not None else 'local:' + uuid.uuid4().hex))
    owner_kind = str(owner_kind or ('registration_job' if job_id is not None else 'local'))
    owner_id = str(owner_id if owner_id is not None else job_id if job_id is not None else stable_id)
    batch = str(batch_id or '').strip()
    with inventory_scope() as work:
        remote, previous = work.lock_claim_intent(stable_id)
        if remote:
            if source not in {'icloud_hide', 'email_butler'}:
                raise LocalEmailInventoryError('email_derivation_identity_conflict', '原 Butler 意图不能切换本地来源')
            if (remote['owner_kind'], str(remote['owner_id'])) != (owner_kind, owner_id):
                raise LocalEmailInventoryError('email_derivation_identity_conflict', '原远端意图属于其他业务')
            if remote['status'] == 'claimed' and remote.get('mailbox'):
                return {**remote['mailbox'], 'status': 'used', '_legacy_butler_intent': remote}
            raise LocalEmailInventoryError('request_unknown', '原 Butler 领取意图尚未明确，保留原意图，不能换领本地邮箱')
        if previous:
            if (previous['source'], previous['owner_kind'], str(previous['owner_id'])) != (source, owner_kind, owner_id):
                raise LocalEmailInventoryError('email_derivation_identity_conflict', '原本地领取意图的来源或归属不一致')
            row = work.lock_claimed_pool_row(source, int(previous['pool_id']))
            if (not row or str(row['email']).lower() != previous['address_norm']
                    or row.get('status') == 'tombstone' or row.get('pool_deleted_at')):
                raise LocalEmailInventoryError('local_email_identity_unavailable', '原本地完整邮箱已删除或变更，不能改领其他地址')
            require_usable(row)
            work.bind_job(row, source, previous['id'], batch, job_id)
            return row
        candidate = work.lock_available_pool_row(source, batch=batch)
        if not candidate:
            return None
        pool_id, original, address = candidate
        require_usable(original)
        claim_id, row = work.save_claim(source, pool_id, original, address,
            stable_id=stable_id, owner_kind=owner_kind, owner_id=owner_id)
        work.bind_job(row, source, claim_id, batch, job_id)
        return row
