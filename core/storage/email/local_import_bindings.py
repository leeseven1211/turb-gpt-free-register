"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations

from core.storage.email.butler_bindings import LeaseBindingWork



def butler_forward_address(value) -> str:
    import core.storage.email.local_imports as legacy
    address = str(value or '').strip().lower()
    if (not legacy._ADDRESS.fullmatch(address) or len(address) > 254
            or len(address.partition('@')[0]) > 64):
        raise ValueError('butler_address_invalid: 请填写完整邮箱地址')
    return address



def _fixed_butler_profile(conn, *, _connection=None) -> dict:
    import core.storage.email.local_imports as legacy
    from config import email as config
    from core.email.derivation import _save_profile_secret
    from core.storage.email.address_allocations import create_inbox_profile

    selected = _connection if _connection is not None else {
        'api_base': getattr(config, 'EMAIL_BUTLER_API_BASE', ''),
        'api_key': getattr(config, 'EMAIL_BUTLER_API_KEY', ''),
        'mailbox_email': getattr(config, 'ICLOUD_HME_FORWARD_IMAP_EMAIL', ''),
    }
    from core.email.email_butler import v2

    base = v2.normalize_base(str(selected.get('api_base') or ''))
    key = str(selected.get('api_key') or '').strip()
    if not key:
        raise ValueError('butler_configuration_required: 导入前请配置 Email Butler 地址和 API Key')
    identity = legacy.hashlib.sha256(f'butler-v2:{base}'.encode()).hexdigest()
    version = legacy.hashlib.sha256(f'{identity}:{key}'.encode()).hexdigest()
    reference = 'EMAIL_DERIVATION_BUTLER_SECRET_' + version[:20].upper()
    _save_profile_secret(reference, key)
    return create_inbox_profile(inbox_key='butler-v2:' + identity, connector='forward_butler',
        credential_ref=reference, inbox_locator={'api_base': base, 'api_version': 2},
        data={'api_version': 2, 'require_recipient_evidence': False}, conn=conn)



def _existing_v2_handoff(email, profile, *, conn=None, client_id='', acquisition_id='', connection=None):
    """粘贴只恢复本人已有租约，不为给定地址随机申请替代邮箱。"""
    import core.storage.email.local_imports as legacy
    from core.email.derivation import _profile_credentials
    from core.email.email_butler import lease_bindings
    from core.storage.email.butler_bindings import LeaseBindingWork

    connection = _profile_credentials(profile) if connection is None else connection
    binding = lease_bindings.resolve(email, api_base=connection['api_base'], api_key=connection['api_key'],
        credential_ref=profile['credential_ref'], client_id=client_id, acquisition_id=acquisition_id, conn=(conn if isinstance(conn, LeaseBindingWork) else LeaseBindingWork(conn)) if conn is not None else None)
    if (str(binding.get('email') or binding.get('address_norm') or '').strip().lower() != email
            or binding.get('status') != 'active' or binding.get('service') != 'openai'
            or client_id and binding.get('client_id') != client_id):
        raise ValueError('handoff_identity_mismatch: 原租约地址、状态、服务或客户端不一致')
    original_ref = acquisition_id or binding.get('acquisition_id') or 'turb-lease:' + binding['lease_id']
    verified_refs = set(binding.get('verified_acquisition_refs') or [])
    exact_ref = (original_ref in verified_refs or binding.get('acquisition_id') == original_ref
                 and binding.get('original_ref_verified'))
    receipt = {'version': 2, 'state': 'issued', 'owner_kind': 'local_inventory',
            'owner_id': binding['client_id'], 'client_id': binding['client_id'],
            'acquisition_id': original_ref, 'original_ref_verified': bool(exact_ref),
            'verified_acquisition_refs': sorted(verified_refs),
            'lease_id': binding['lease_id'], 'email': email, 'provider': binding['provider'],
            'service': 'openai', 'expires_at': binding.get('expires_at')}
    legacy._v2_handoff_payload(email, receipt)
    return receipt



def _v2_handoff_payload(email, handoff):
    """本地发布必须取得原完整地址的有效长期租约回执。"""
    import core.storage.email.local_imports as legacy
    provider = handoff.get('provider')
    if (handoff.get('state') != 'issued' or handoff.get('service') != 'openai'
            or str(handoff.get('email') or '').strip().lower() != email
            or provider not in {'icloud_hme', 'outlook_graph', 'cloudflare', 'mailcom'}
            or not all(str(handoff.get(key) or '').strip() for key in
                       ('lease_id', 'client_id', 'acquisition_id'))
            or handoff.get('expires_at') is not None):
        raise ValueError('handoff_identity_mismatch: 未确认完整邮箱的长期 OpenAI 租约')
    return {'provider': provider, 'butler_handoff': handoff, 'api_version': 2,
            'lease_id': handoff['lease_id'], 'service': 'openai',
            'identity_type': 'plus_alias' if '+' in email.partition('@')[0] else 'primary',
            'service_sync_state': 'local_only', 'service_fact_permanent': False, 'service_fact_scope': 'local'}


def restore_import_handoff(email: str, profile: dict, *, binding_work: LeaseBindingWork | None = None,
                           client_id: str = '', acquisition_id: str = '',
                           credentials: dict | None = None) -> dict:
    """恢复原租约的已加载交接回执；存储反调只携带有限租约工作单元。"""
    from core.storage.email import local_imports

    return local_imports._existing_v2_handoff(email, profile, conn=binding_work, client_id=client_id,
        acquisition_id=acquisition_id, connection=credentials)
