"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations



def _mailbox_account(mailbox: dict, *, api_base: str | None = None, api_key: str | None = None) -> legacy.EmailButlerAccount:
    """统一核对 HME 租约的严格收件声明，不能用普通邮箱响应代替。"""
    import core.email.email_butler.client as legacy
    account = legacy.EmailButlerAccount(
        email=str(mailbox.get("email") or "").strip(), mailbox_id=str(mailbox.get("id") or "").strip(),
        lease_id=str(mailbox.get("lease_id") or ""), leased_until=str(mailbox.get("leased_until") or ""),
        provider=str(mailbox.get("provider") or ""), mailbox_email=str(mailbox.get("mailbox_email") or mailbox.get("email") or ""),
        recipient_mode=str(mailbox.get("recipient_mode") or ""), strict_family=mailbox.get("strict_family") is True,
        api_base=api_base if api_base is not None else (str(getattr(legacy._email_cfg, "EMAIL_BUTLER_API_BASE", "") or "").strip().rstrip("/") or None),
        api_key=api_key if api_key is not None else (str(getattr(legacy._email_cfg, "EMAIL_BUTLER_API_KEY", "") or "").strip() or None),
        identity_type=str(mailbox.get("identity_type") or "primary"),
        parent_email=str(mailbox.get("parent_email") or "").strip().lower(),
        identity_id=str(mailbox.get("identity_id") or mailbox.get("id") or ""),
    )
    if account.identity_type != "primary":
        if (account.provider != "icloud_hme" or account.recipient_mode != legacy._RECIPIENT_MODE
                or not account.strict_family or not account.parent_email.partition("@")[2]
                or not account.identity_id):
            raise legacy.EmailButlerClientError("recipient_contract_unsupported: 子邮箱缺少已支持的精确收件及持久身份声明")
    if account.provider == "icloud_hme":
        if account.recipient_mode != legacy._RECIPIENT_MODE or not account.strict_family:
            raise legacy.EmailButlerClientError("recipient_contract_unsupported: HME 租约缺少严格收件声明")
        if not str(mailbox.get("mailbox_email") or "").partition("@")[2]:
            raise legacy.EmailButlerClientError("mailbox_mismatch: HME 租约缺少最终收件箱")
    return account



def _account_from_legacy_intent(intent: dict) -> legacy.EmailButlerAccount:
    """只恢复已确认远端结果；不会重新提交旧领取请求。"""
    import core.email.email_butler.client as legacy
    from core.email.derivation import _profile_credentials

    if intent.get("status") != "claimed" or not intent.get("mailbox"):
        raise legacy.EmailButlerClaimUnknown("request_unknown: 原 Butler 领取结果尚未明确，保留原意图")
    connection = _profile_credentials({"connector": "forward_butler", "credential_ref": intent["credential_ref"],
        "inbox_locator": {"api_base": intent["api_base"]}, "id": intent["id"], "inbox_key": "butler-claim", "revision": 1})
    account = legacy._mailbox_account(intent["mailbox"], api_base=connection["api_base"], api_key=connection["api_key"])
    if not legacy._cache_key(account.email) or legacy._cache_key(account.email) != legacy._cache_key(intent.get('address_norm')):
        raise legacy.EmailButlerIntentLocked('recipient_mismatch: 原 Butler 意图保存的完整邮箱不一致')
    account.acquisition_id = intent["acquisition_id"]
    account.credential_ref = intent["credential_ref"]
    account.lease_id = ""
    if account.provider == 'icloud_hme' and not legacy._restore_hme_context(account.email):
        legacy._persist_hme_context(account)
    legacy._CONTEXT_CACHE[legacy._cache_key(account.email)] = account
    return account



def restore_local_account(email_or_row) -> legacy.EmailButlerAccount | None:
    """只恢复已导入库存及固定路由，网络映射在取码前精确核验。"""
    import core.email.email_butler.client as legacy
    from core.storage.email import butler_identity_reads as identity_reads
    from core.email.derivation import _profile_credentials
    row = email_or_row if isinstance(email_or_row, dict) else identity_reads.local_butler_email(legacy._cache_key(email_or_row))
    if not row:
        return None
    if row.get('status') == 'tombstone':
        raise legacy.EmailButlerClientError('local_email_deleted: 邮箱已删除，不能恢复原注册领取',
                                     error_code='local_email_deleted')
    profile_id = row.get('local_inbox_profile_id') or row.get('inbox_profile_id')
    profile = identity_reads.fixed_profile(profile_id)
    if not profile or profile.get('state') != 'active' or profile.get('connector') != 'forward_butler':
        raise legacy.EmailButlerClientError('email_derivation_profile_unavailable: 原邮箱缺少固定收件配置',
                                     error_code='email_derivation_profile_unavailable')
    connection = _profile_credentials(profile)
    handoff, mailbox = row.get('butler_handoff') or {}, row.get('mailbox') or {}
    address = legacy._cache_key(row.get('email'))
    account = legacy.EmailButlerAccount(email=address, mailbox_id=str(row.get('mailbox_id') or mailbox.get('id') or ''),
        lease_id=str(handoff.get('lease_id') or ''), provider=str(row.get('provider') or 'icloud_hme'),
        mailbox_email=legacy._cache_key(connection.get('mailbox_email') or row.get('mailbox_email')),
        recipient_mode=legacy._RECIPIENT_MODE, strict_family=True,
        api_base=connection['api_base'], api_key=connection['api_key'],
        acquisition_id=legacy.original_handoff_acquisition(address, row=row, profile=profile),
        identity_type=str(row.get('identity_type') or ('plus_alias' if '+' in address.partition('@')[0] else 'primary')),
        parent_email=str(row.get('parent_email') or ''), identity_id=str(row.get('identity_id') or ''),
        credential_ref=profile['credential_ref'], client_id=str(handoff.get('client_id') or ''))
    legacy._CONTEXT_CACHE[address] = account
    return account



def original_handoff_acquisition(address: str, *, row=None, profile=None) -> str:
    """读取远端原归属，不把本地任务 acquisition 当作 Butler 的交接编号。"""
    import core.email.email_butler.client as legacy
    if row and legacy._cache_key(row.get('email')) == legacy._cache_key(address):
        acquisition = (row.get('butler_handoff') or {}).get('acquisition_id')
        if acquisition:
            return str(acquisition)
    identity = (profile or {}).get('butler_identity') or {}
    if legacy._cache_key(identity.get('email')) == legacy._cache_key(address):
        return str(identity.get('acquisition_id') or '')
    return ''



def pick_local_account(*, owner_kind=None, owner_id=None, acquisition_id=None, batch_id=None, job_id=None) -> legacy.EmailButlerAccount:
    """只领取已手动导入的本地 Butler 邮箱。"""
    import core.email.email_butler.client as legacy
    from core.email.inventory import claim

    row = claim("email_butler", owner_kind=owner_kind, owner_id=owner_id, acquisition_id=acquisition_id,
                batch_id=batch_id, job_id=job_id)
    if not row:
        raise legacy.EmailButlerClientError("local_email_inventory_empty: 本地 Butler 邮箱库存为空，请先手动导入")
    if row.get("_legacy_butler_intent"):
        return legacy._account_from_legacy_intent(row["_legacy_butler_intent"])
    return legacy.restore_local_account(row)



def pick_account(*, owner_kind=None, owner_id=None, acquisition_id=None, batch_id=None, job_id=None) -> legacy.EmailButlerAccount:
    """兼容公共入口；新领取始终使用本地库存。"""
    import core.email.email_butler.client as legacy
    return legacy.pick_local_account(owner_kind=owner_kind, owner_id=owner_id, acquisition_id=acquisition_id,
                              batch_id=batch_id, job_id=job_id)



def get_account_context(email: str) -> legacy.EmailButlerAccount | None:
    import core.email.email_butler.client as legacy
    return legacy._CONTEXT_CACHE.get(legacy._cache_key(email))



def active_mailbox_leases() -> list[dict]:
    """返回当前 WebUI 进程持有的 Email Butler 租约，不包含 API Key。"""
    import core.email.email_butler.client as legacy
    return [
        {
            "email": account.email,
            "mailbox_id": account.mailbox_id,
            "lease_id": account.lease_id,
            "leased_until": account.leased_until,
            "provider": account.provider,
            "mailbox_email": account.mailbox_email,
        }
        for account in sorted(legacy._CONTEXT_CACHE.values(), key=lambda item: item.email.lower())
        if account.lease_id or account.mailbox_id
    ]



def restore_account_context(email: str, *, purpose: str = "live-check", api_base: str | None = None,
                            api_key: str | None = None) -> legacy.EmailButlerAccount:
    """HME 优先恢复原固定身份，其余邮箱沿用精确租约恢复。"""
    import core.email.email_butler.client as legacy
    key = legacy._cache_key(email)
    local = legacy.restore_local_account(email)
    if local:
        return local
    cached = legacy._CONTEXT_CACHE.get(key)
    cache_matches = cached and (api_base is None or cached.api_base == api_base) and (api_key is None or cached.api_key == api_key)
    if cache_matches and cached.provider != "icloud_hme":
        return cached
    fixed = legacy._restore_hme_context(email)
    if fixed:
        legacy._CONTEXT_CACHE[key] = fixed
        return fixed
    if cache_matches:
        return cached
    from core.storage.email import butler_identity_reads as identity_reads
    from core.storage.email.butler_identity_reads import latest_claimed_intent
    intents = latest_claimed_intent(key)
    if intents:
        return legacy._account_from_legacy_intent(intents[0])
    raise legacy.EmailButlerIntentLocked("lease_restore_required: 缺少原完整邮箱的固定收件或已确认租约，不能重新申请邮箱")


# 在函数定义后绑定注解模块，兼容先导入拆分模块及原入口的循环重导出。
from . import client as legacy  # noqa: E402
