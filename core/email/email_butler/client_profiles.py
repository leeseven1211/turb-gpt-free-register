"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations



def _outcome_for_status(status: str) -> str:
    import core.email.email_butler.client as legacy
    normalized = str(status or "").strip().lower()
    if normalized in {"success", "succeeded", "registered", "used"}:
        return "succeeded"
    if normalized in {"failed", "disabled", "bad", "error"}:
        return "failed"
    return "abandoned"



def _hme_profile_key(email: str) -> str:
    import core.email.email_butler.client as legacy
    return "butler-hme-identity:" + legacy.hashlib.sha256(legacy._cache_key(email).encode()).hexdigest()



def _persist_hme_context(account: legacy.EmailButlerAccount) -> None:
    """完整 HME 身份使用独立固定 profile，密钥仅保存版本引用。"""
    import core.email.email_butler.client as legacy
    from core.email.derivation import _save_profile_secret
    from core.storage.email import address_allocations as store

    try:
        if not account.acquisition_id:
            original = legacy._restore_hme_context(account.email)
            if original:
                account.acquisition_id = original.acquisition_id
                account.api_base, account.api_key = original.api_base, original.api_key
                account.mailbox_email = original.mailbox_email
        base, key = legacy._api_base(account.api_base), legacy._api_key(account.api_key)
        identity = legacy.hashlib.sha256(f"butler:{base}:{account.mailbox_email}".encode()).hexdigest()
        version = legacy.hashlib.sha256(f"{identity}:{key}".encode()).hexdigest()
        reference = f"EMAIL_DERIVATION_BUTLER_SECRET_{version[:20].upper()}"
        _save_profile_secret(reference, key)
        store.create_inbox_profile(inbox_key=legacy._hme_profile_key(account.email), connector="forward_butler",
            credential_ref=reference, inbox_locator={"api_base": base, "mailbox_email": account.mailbox_email},
            data={"require_recipient_evidence": True, "butler_identity": {
                "email": legacy._cache_key(account.email), "provider": "icloud_hme", "acquisition_id": account.acquisition_id,
                "identity_type": account.identity_type, "parent_email": account.parent_email,
                "identity_id": account.identity_id}})
    except Exception as exc:
        raise legacy.EmailButlerClientError(f"email_derivation_profile_unavailable: HME 固定身份保存失败 ({type(exc).__name__})") from exc



def _restore_hme_context(email: str) -> legacy.EmailButlerAccount | None:
    """无进程缓存时只查精确身份 profile，不按共享最终邮箱猜测 provider。"""
    import core.email.email_butler.client as legacy
    from core.email.derivation import _profile_credentials
    from core.storage.email import address_allocations as store

    profiles = store.list_inbox_profiles(inbox_key=legacy._hme_profile_key(email))
    if not profiles:
        return None
    profile = profiles[0]
    identity = profile.get("butler_identity") or {}
    if (profile.get("state") != "active" or profile.get("connector") != "forward_butler"
            or identity.get("provider") != "icloud_hme" or identity.get("email") != legacy._cache_key(email)):
        raise legacy.EmailButlerClientError("email_derivation_profile_unavailable: 原 HME 完整身份的固定配置不可用")
    connection = _profile_credentials(profile)
    return legacy.EmailButlerAccount(email=legacy._cache_key(email), mailbox_id="", provider="icloud_hme",
        mailbox_email=connection["mailbox_email"], recipient_mode=legacy._RECIPIENT_MODE, strict_family=True,
        api_base=connection["api_base"], api_key=connection["api_key"], acquisition_id=str(identity.get("acquisition_id") or ""),
        lease_id=str(identity.get("lease_id") or ""), credential_ref=profile["credential_ref"],
        client_id=str(identity.get("client_id") or ""),
        identity_type=str(identity.get("identity_type") or "primary"), parent_email=str(identity.get("parent_email") or ""),
        identity_id=str(identity.get("identity_id") or ""))



def report_hme_identity(account: legacy.EmailButlerAccount, *, status: str, note: str | None = None) -> None:
    """先持久化结果；网络失败由后台队列重试，不阻塞注册完成。"""
    import core.email.email_butler.client as legacy
    state = str(status or "").strip().lower()
    if state in {"request_unknown", "unknown", "running", "reserved", "available"}:
        return
    from core.email.email_butler import usage_reports as email_usage_reports
    # Existing profiles win over a stale process cache and mutable global config.
    if email_usage_reports.enqueue(account.email, status=state, source="email_butler") is not None:
        return
    if email_usage_reports.has_success(account.email):
        return
    legacy._persist_hme_context(account)
    email_usage_reports.enqueue(account.email, status=state, source="email_butler")



def _return_account_context(address: str) -> tuple[legacy.EmailButlerAccount | None, str]:
    """退号只读取原交接编号和固定连接，不申请或续租邮箱。"""
    import core.email.email_butler.client as legacy
    from core.storage.email.local_imports import get_butler_email
    from core.storage.email import butler_identity_reads as identity_reads
    from core.email.derivation import _profile_credentials

    row = get_butler_email(address)
    if row:
        profile_id = row.get('local_inbox_profile_id') or row.get('inbox_profile_id')
        profile = identity_reads.fixed_profile(profile_id)
        if not profile or profile.get('state') != 'active' or profile.get('connector') != 'forward_butler':
            raise legacy.EmailButlerClientError('fixed_route_unavailable: 退号缺少原固定收件配置')
        connection = _profile_credentials(profile)
        identity = profile.get('butler_identity') or {}
        handoff = row.get('butler_handoff') or {}
        # 本地领取意图与 Butler 交接意图不同，必须使用已保存的远端交接编号。
        acquisition = str(handoff.get('acquisition_id') or identity.get('acquisition_id') or '')
        if not acquisition and not handoff.get('lease_id'):
            raise legacy.EmailButlerClientError('acquisition_required: 退号缺少原 Butler 交接编号')
        return legacy.EmailButlerAccount(email=address, mailbox_id='', provider=str(row.get('provider') or 'icloud_hme'),
            acquisition_id=acquisition, lease_id=str(handoff.get('lease_id') or ''),
            credential_ref=profile['credential_ref'], client_id=str(handoff.get('client_id') or ''),
            api_base=connection['api_base'], api_key=connection['api_key']), acquisition
    account = legacy._restore_hme_context(address) or legacy.get_account_context(address)
    return account, str(account.acquisition_id or '') if account else ''



def return_account(email: str, service: str = 'openai', *, api_base: str | None = None,
                   api_key: str | None = None, acquisition_id: str = '', lease_id: str = '',
                   client_id: str = '') -> dict:
    """只结束原操作对应租约；失败交给持久出站队列沿原意图恢复。"""
    import core.email.email_butler.client as legacy
    from core.email.email_butler import v2, lease_bindings
    address = legacy._cache_key(email)
    if '@' not in address or service != 'openai':
        return {'ok': False, 'error_code': 'return_identity_invalid', 'reason': '退租地址或服务无效'}
    try:
        account = None
        if not acquisition_id and not lease_id:
            account, acquisition_id = legacy._return_account_context(address)
            if account:
                api_base, api_key, lease_id = account.api_base, account.api_key, account.lease_id
        connection = {'api_base': legacy._api_base(api_base), 'api_key': legacy._api_key(api_key)}
        binding = lease_bindings.resolve(address, **connection, acquisition_id=acquisition_id,
            lease_id=lease_id, client_id=client_id or (account.client_id if account else ''),
            credential_ref=(account.credential_ref if account else ''), for_release=True)
        result = v2.release(binding['lease_id'], **connection, reason='Turb 显式删除未确认注册成功的邮箱')
        if (legacy._cache_key(result.get('email')) != address or result.get('service') != service
                or result.get('client_id') != binding['client_id']):
            raise v2.ButlerV2Error('lease_identity_mismatch', '退租回执未确认原地址及服务')
        lease_bindings.save(result, api_base=connection['api_base'], credential_ref=binding['credential_ref'],
                            client_id=binding['client_id'], acquisition_id=acquisition_id)
        legacy._CONTEXT_CACHE.pop(address, None)
        return {'ok': True, 'email': address, 'service': service, 'lease_id': result['id'],
                'released': result['status'] == 'released' or result.get('already_inactive', False),
                'removed': int(result.get('service_tag_removed', False)), 'remaining': [],
                'service_tags': [], 'already_inactive': result.get('already_inactive', False)}
    except (v2.ButlerV2Error, legacy.EmailButlerClientError) as exc:
        return {'ok': False, 'error_code': exc.error_code or 'butler_return_unconfirmed',
                'reason': str(exc), 'retryable': getattr(exc, 'retryable', False),
                'request_unknown': getattr(exc, 'request_unknown', False), 'status_code': exc.status_code}



def release_account(email: str, status: str = 'available', note: str | None = None) -> None:
    """任务结果只更新本地业务事实；远端读取权保留到显式删除退租。"""
    import core.email.email_butler.client as legacy
    from core.email.inventory import record_outcome
    if str(status or '').lower() in {'request_unknown', 'unknown', 'running', 'reserved'}:
        return
    if not record_outcome(email, source='email_butler', status=status, note=note):
        from core.email.email_butler import usage_reports
        usage_reports.enqueue(email, status=status, source='email_butler')
    if str(status or '').lower() != 'available':
        legacy._CONTEXT_CACHE.pop(legacy._cache_key(email), None)


# 在函数定义后绑定注解模块，兼容先导入拆分模块及原入口的循环重导出。
from . import client as legacy  # noqa: E402
