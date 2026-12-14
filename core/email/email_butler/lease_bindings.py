"""固定地址与 v2 原租约的持久映射；恢复永远不创建替代租约。"""
from __future__ import annotations

from datetime import datetime, timezone

from core.email.email_butler import v2
from core.storage.email.butler_bindings import acquisition_refs, read_address_bindings
from core.storage.email import butler_identity_reads as identity_reads


def _address(value):
    value = str(value or '').strip().lower()
    if not value.partition('@')[0] or not value.partition('@')[2]:
        raise v2.ButlerV2Error('recipient_mismatch', '原租约完整邮箱无效')
    return value


def save(lease, *, api_base, credential_ref, client_id, acquisition_id='', conn=None,
         original_ref_verified=True):
    """验证远端身份后由仓储原子保存原租约与意图引用。"""
    base, address = v2.normalize_base(api_base), _address(lease.get('email'))
    if (not lease.get('id') or lease.get('service') != 'openai'
            or lease.get('client_id') != client_id or not client_id
            or lease.get('status') not in {'active', 'released', 'expired', 'revoked'}):
        raise v2.ButlerV2Error('lease_identity_mismatch', 'Butler 原租约的地址、服务或客户端未确认')
    from core.storage.email.butler_bindings import BindingError, save_binding
    try:
        return save_binding(lease, base=base, address=address, credential_ref=credential_ref,
            client_id=client_id, acquisition_id=acquisition_id, conn=conn,
            original_ref_verified=original_ref_verified)
    except BindingError as error:
        raise v2.ButlerV2Error(error.code, str(error)) from None


def _state(lease):
    state = lease.get('status')
    expiry = lease.get('expires_at')
    if state == 'active' and expiry:
        try:
            parsed = expiry if isinstance(expiry, datetime) else datetime.fromisoformat(str(expiry).replace('Z', '+00:00'))
        except (ValueError, TypeError):
            raise v2.ButlerV2Error('lease_expiry_invalid', '原租约的到期时间无效，不能确认读取权') from None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        if parsed <= datetime.now(timezone.utc):
            state = 'expired'
    return state


def _usable(lease):
    return _state(lease) == 'active'


def resolve(email, *, api_base, api_key, credential_ref='', acquisition_id='', lease_id='',
            client_id='', conn=None, for_release=False):
    """用原客户端及完整地址恢复；退租额外要求原操作映射证据。"""
    base, address = v2.normalize_base(api_base), _address(email)
    connection = {'api_base': base, 'api_key': api_key}
    who = v2.me(**connection)
    owner = who['client_id']
    if client_id and owner != client_id:
        raise v2.ButlerV2Error('lease_client_mismatch', '原收件客户端已经变化，保留原地址与归属')
    saved = read_address_bindings(base, address, conn=conn)
    rows = [row for row in saved if row['client_id'] == owner]
    foreign = [row for row in saved if row['client_id'] != owner]
    if foreign and (not rows or any(
            acquisition_id and acquisition_id in acquisition_refs(row)
            or lease_id and lease_id == row['lease_id'] for row in foreign)):
        raise v2.ButlerV2Error('lease_client_mismatch', '固定原租约属于其他客户端，不能改用当前 Key 恢复')
    if lease_id and str(lease_id).startswith('lse_'):
        pinned_rows = [row for row in rows if row['lease_id'] == lease_id]
    else:
        pinned_rows = [row for row in rows if acquisition_id and acquisition_id in acquisition_refs(row)]
    if len(pinned_rows) > 1:
        raise v2.ButlerV2Error('lease_mapping_ambiguous', '原操作存在多个本地租约映射，不能任取最新记录')
    pinned = pinned_rows[0] if pinned_rows else None
    known_id = lease_id if str(lease_id).startswith('lse_') else (pinned or {}).get('lease_id')
    verified = bool(acquisition_id and acquisition_id in acquisition_refs(pinned, verified=True))
    if known_id:
        lease = v2.get_lease(known_id, **connection)
        verified = (verified or bool(acquisition_id and lease.get('external_ref') == acquisition_id)
                    or bool(lease_id and str(lease_id).startswith('lse_') and not acquisition_id))
    else:
        leases = v2.list_leases(email=address, service='openai', status='all', **connection)
        originals = [r for r in leases if acquisition_id and r.get('external_ref') == acquisition_id]
        if len(originals) > 1:
            raise v2.ButlerV2Error('lease_mapping_ambiguous', '原归属匹配多个租约，不能任取其中一个')
        if originals:
            lease, verified = originals[0], True
        else:
            active = [r for r in leases if _usable(r)]
            if len(active) != 1:
                code = ('lease_mapping_ambiguous' if len(active) > 1 else
                        'lease_' + str(_state(leases[0])) if leases else 'lease_restore_required')
                raise v2.ButlerV2Error(code, '未找到唯一有效的原地址租约，保留原任务供恢复')
            lease = active[0]
            # 合并迁移的 external_ref 可能属于同组 read binding，只能恢复读取；
            # 退租必须等待精确原操作映射，不能结束后来的新租约。
            verified = False
    if (_address(lease.get('email')) != address or lease.get('service') != 'openai'
            or lease.get('client_id') != owner):
        raise v2.ButlerV2Error('lease_identity_mismatch', 'Butler 租约回执不属于原完整邮箱及服务')
    if for_release and not verified:
        raise v2.ButlerV2Error('lease_original_mapping_required', '退租需要原交接到 v2 租约的精确映射')
    if not for_release and not _usable(lease):
        raise v2.ButlerV2Error('lease_' + str(_state(lease)), '原租约已经结束，不能改领其他邮箱')
    return save(lease, **{k: v for k, v in {'api_base': base, 'credential_ref': credential_ref,
        'client_id': owner, 'acquisition_id': acquisition_id, 'conn': conn,
        'original_ref_verified': verified}.items()})
