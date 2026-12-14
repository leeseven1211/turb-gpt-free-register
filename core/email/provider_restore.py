"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations



def restore_existing_remail_order(intent: dict):
    """Restore delivered credentials or GET an existing order; never submit one."""
    import core.email.provider as legacy
    from core.email.remail.order_coordinator import RemailOrderCoordinator
    from core.email.remail.client import RemailOrderUncertain

    coordinator = RemailOrderCoordinator()
    account = coordinator._account_from_intent(intent)
    if account is not None:
        coordinator._cache(account)
        return account
    status = str(intent.get('status') or '')
    if status in {'prepared', 'rejected'}:
        raise RuntimeError('remail_original_order_unavailable: 原领取意图没有可恢复订单，恢复不能新购买')
    if not str(intent.get('order_no') or '').strip():
        raise RemailOrderUncertain('原订单结果待核验，禁止恢复时重新购买', operation_phase='reconcile',
                                  cause_code='remail_order_request_unknown')
    if str(intent.get('supplier_identity_ref') or '') != coordinator._supplier_ref():
        raise RuntimeError('原 Remail 订单供应商身份与当前配置不匹配，不能继续')
    return coordinator.verify_original_order(str(intent.get('acquisition_id') or ''))



def require_email_resource_usable(email: str, *, source: str | None = None) -> None:
    """Check an imported receipt before starting an operation with its address."""
    import core.email.provider as legacy
    from core.email.inventory import find_local_email
    from core.email.resource_lifetime import require_usable

    local = find_local_email(email)
    if local:
        if source and local[0] != source:
            raise RuntimeError('原本地邮箱来源不一致，不能切换收件来源')
        require_usable(local[1])



def restore_email_context(
    email: str,
    *,
    source: str,
    purpose: str = "registration_retry",
    acquisition_id: str | None = None,
    legacy_remail_compatibility: bool = False,
) -> str:
    """恢复原邮箱的必要上下文；无法安全恢复时拒绝改领新邮箱。"""
    import core.email.provider as legacy
    address = str(email or "").strip()
    if not address:
        raise RuntimeError("重跑任务缺少原注册邮箱，不能改用其他邮箱")
    selected = legacy.remember_email_source(address, source)
    legacy.require_email_resource_usable(address, source=selected)
    from core.email.email_butler import bridge as email_butler_bridge
    if selected == "icloud_hide" and (email_butler_bridge.fixed_context(address) or email_butler_bridge.enabled()):
        email_butler_bridge.restore_context(address, purpose=purpose)
        return selected
    from core.email.derivation import restore_address

    if restore_address(address, source=selected) is not None:
        return selected
    if legacy._is_configured_manual_email(address):
        return selected

    if selected == "email_butler":
        from core.email.email_butler.client import restore_account_context

        account = restore_account_context(address, purpose=purpose)
        if str(account.email or "").strip().lower() != address.lower():
            raise RuntimeError("Email Butler 未能恢复原注册邮箱，不能改用其他邮箱重跑")
        return selected

    if selected == "outlook":
        from core import db
        from core.email.outlook.client import get_account_context

        if get_account_context(address) is None:
            raise RuntimeError("原 Outlook 注册邮箱上下文不可恢复，不能改用其他邮箱重跑")
        legacy._require_retained_local_email(db.get_outlook_by_email(address), address, selected)
        return selected

    if selected == "generic_api":
        from core import db
        from core.email.generic_api.client import get_account_context

        if get_account_context(address) is None:
            raise RuntimeError("原通用 API 注册邮箱上下文不可恢复，不能改用其他邮箱重跑")
        legacy._require_retained_local_email(db.get_generic_api_email_by_email(address), address, selected)
        return selected

    if selected == "icloud_hide":
        from core import db
        from core.email.icloud_hide.client import get_account_context

        if get_account_context(address) is None:
            raise RuntimeError("原 iCloud 隐藏邮箱上下文不可恢复，不能改用其他邮箱重跑")
        legacy._require_retained_local_email(db.get_icloud_hide_email_by_email(address), address, selected)
        return selected

    if selected == "cloudflare_domain":
        from core import db

        row = db.get_domain_email_by_email(address)
        if row is None:
            raise RuntimeError("原域名注册邮箱不可恢复，不能改用其他邮箱重跑")
        legacy._require_retained_local_email(row, address, selected)
        return selected

    if selected == "remail":
        stable_id = str(acquisition_id or "").strip()
        if not stable_id:
            if not legacy_remail_compatibility:
                raise RuntimeError("原 Remail 恢复缺少稳定 acquisition_id，不能按邮箱猜测订单")
            from core.email.remail.client import restore_account_context

            account = restore_account_context(address, compatibility=True)
            if account is None or str(account.email or "").strip().casefold() != address.casefold():
                raise RuntimeError("原 Remail 订单取件上下文不可恢复，不能改用其他邮箱重跑")
            return selected

        from core.storage.email import remail_orders

        intent = remail_orders.get_intent(stable_id, private=True)
        if not intent:
            raise RuntimeError("原 Remail 领取意图不存在，不能按邮箱猜测订单")
        account = legacy.restore_existing_remail_order(intent)
        if str(account.email or "").strip().casefold() != address.casefold():
            raise RuntimeError("原 Remail 订单邮箱与注册任务不匹配，不能继续")
        return selected

    if selected in {"mailcode", "xigua"}:
        module = __import__(f"core.email.{selected}.client", fromlist=["restore_account_context"])
        account = module.restore_account_context(address, purpose=purpose)
        if str(account.email).strip().casefold() != address.casefold():
            raise RuntimeError("原付费邮箱订单与任务邮箱不一致，不能改领其他邮箱")
        return selected

    # 其余临时邮箱的可用性只存在于进程内上下文。上下文丢失时不能猜测
    # 该地址仍归当前任务链所有，必须让任务明确失败而不是悄悄换邮箱。
    context_getters = {
        "gptmail": ("core.email.gptmail.client", "get_account_context"),
        "cloudflare": ("core.email.cloudflare.client", "get_account_context"),
        "mailnest": ("core.email.mailnest.client", "get_account_context"),
        "cloudmail": ("core.email.cloudmail.client", "get_account_context"),
    }
    module_name, getter_name = context_getters[selected]
    module = __import__(module_name, fromlist=[getter_name])
    if getattr(module, getter_name)(address) is None:
        raise RuntimeError(f"原 {legacy.EMAIL_SOURCE_LABELS[selected]} 上下文不可恢复，不能改用其他邮箱重跑")
    return selected



def _registered_email_source(email: str) -> str | None:
    """Return the source recorded for a completed account, if it is valid.

    A registered account is the durable owner of an address.  OTP fallback must
    not guess a different provider from process-local caches or the current
    ``EMAIL_SOURCE`` ordering after a restart.
    """
    import core.email.provider as legacy
    try:
        from core import db

        account = db.get_account_by_email(email)
    except Exception:
        return None
    raw = str((account or {}).get("email_source") or "").strip()
    if not raw:
        return None
    selected = raw.replace(";", ",").replace("|", ",").split(",", 1)[0].strip()
    try:
        return legacy.validate_email_source(selected)
    except ValueError:
        return None
