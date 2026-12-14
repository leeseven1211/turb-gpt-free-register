"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations



def retain_email(email: str, *, source: str | None = None, note: str | None = None) -> str:
    """保留邮箱租约，不改变本地池或远端供应商状态。"""
    import core.email.provider as legacy
    address = str(email or "").strip()
    if not address:
        raise ValueError("邮箱不能为空")
    selected = legacy.remember_email_source(address, source) if source else legacy.resolve_email_source(address)
    legacy.logger.warning(
        "[EmailProvider] 保留邮箱租约: source=%s, email=%s, note=%s",
        selected,
        address,
        str(note or "")[:300],
    )
    return selected



def mark_email_permanently_unusable(
    email: str,
    *,
    source: str | None = None,
    note: str | None = None,
) -> str:
    """仅在上游明确确认永久失效时标记 failed，绝不标记 disabled。"""
    import core.email.provider as legacy
    address = str(email or "").strip()
    if not address:
        raise ValueError("邮箱不能为空")
    selected = legacy.remember_email_source(address, source) if source else legacy.resolve_email_source(address, fallback=False)
    if not selected:
        raise RuntimeError("邮箱来源无法确认，不能标记为永久失效")
    from core.email.derivation import release_address

    if release_address(address, status="failed", note=note, permanent=True):
        return selected
    legacy.release_email(address, status="failed", note=note, source=selected)
    legacy.logger.warning(
        "[EmailProvider] 上游确认邮箱永久失效: source=%s, email=%s, note=%s",
        selected,
        address,
        str(note or "")[:300],
    )
    return selected



def email_material_line(email: str, source: str | None = None) -> str:
    """Return the private mailbox material line for an acquired address.

    This is intentionally an on-demand worker helper.  The line is used only
    during the atomic account writeback and is never placed in task events or
    ordinary account responses.
    """
    import core.email.provider as legacy
    address = str(email or "").strip()
    if not address:
        return ""
    from core.email.derivation import material_line

    derived_material = material_line(address)
    if derived_material is not None:
        return derived_material
    selected = legacy.validate_email_source(source) if source else legacy.resolve_email_source(address)
    from core import db

    if selected == "outlook":
        row = db.get_outlook_by_email(address) or {}
        return "----".join([
            str(row.get("email") or address),
            str(row.get("password") or ""),
            str(row.get("client_id") or ""),
            str(row.get("refresh_token") or ""),
        ])
    if selected == "generic_api":
        row = db.get_generic_api_email_by_email(address) or {}
        return "----".join([str(row.get("email") or address), str(row.get("code_url") or "")])
    if selected == "cloudflare_domain":
        row = db.get_domain_email_by_email(address) or {}
        return "----".join([str(row.get("email") or address), str(row.get("password") or "")])
    if selected == "icloud_hide":
        row = db.get_icloud_hide_email_by_email(address) or {}
        return "----".join([str(row.get("email") or address), str(row.get("remote_address") or "")])
    # Remote mailbox providers keep their credentials outside the account row;
    # retain the address as the stable material reference without copying them.
    return address



def release_email(
    email: str,
    status: str = "available",
    note: str | None = None,
    *,
    source: str | None = None,
) -> str:
    """按已确认或解析出的邮箱来源回收状态，返回来源名。"""
    import core.email.provider as legacy
    selected = legacy.remember_email_source(email, source) if source else legacy.resolve_email_source(email)
    from core.email.inventory import record_outcome
    if record_outcome(email, source=selected, status=status, note=note):
        return selected
    from core.email.email_butler import bridge as email_butler_bridge
    if selected == "icloud_hide" and email_butler_bridge.enabled():
        from core.email.icloud_hide.client import release_account
        release_account(email, status=status, note=note)
        return selected
    from core.email.derivation import release_address

    if release_address(email, status=status, note=note):
        return selected
    if selected == "gptmail":
        from core.email.gptmail.client import release_account
        release_account(email, status=status, note=note)
    elif selected == "cloudflare":
        from core.email.cloudflare.client import release_account
        release_account(email, status=status, note=note)
    elif selected == "email_butler":
        from core.email.email_butler.client import release_account
        release_account(email, status=status, note=note)
    elif selected == "cloudflare_domain":
        from core.email.cloudflare_domain.client import release_domain_email
        release_domain_email(email, status=status, note=note)
    elif selected == "generic_api":
        from core.email.generic_api.client import release_account
        release_account(email, status=status, note=note)
    elif selected == "mailnest":
        from core.email.mailnest.client import release_account
        release_account(email, status=status, note=note)
    elif selected == "cloudmail":
        from core.email.cloudmail.client import release_account
        release_account(email, status=status, note=note)
    elif selected == "remail":
        from core.email.remail.client import release_account
        release_account(email, status=status, note=note)
    elif selected in {"mailcode", "xigua"}:
        module = __import__(f"core.email.{selected}.client", fromlist=["release_account"])
        module.release_account(email, status=status, note=note)
    elif selected == "icloud_hide":
        from core.email.icloud_hide.client import release_account
        release_account(email, status=status, note=note)
    else:
        from core.email.outlook.client import release_account
        release_account(email, status=status, note=note)
    return selected



def release_email_if_unconsumed(email: str, note: str | None = None) -> bool:
    """回收仍停留在 used 的任务领取，且绝不覆盖已注册/已判废状态。"""
    import core.email.provider as legacy
    if not (email or "").strip():
        return False

    from core.email.inventory import has_claim
    if has_claim(email):
        return False
    from core.email.derivation import find_binding

    if find_binding(email) is not None:
        # 已生成地址继续属于原业务意图，不放回母资源或其他任务。
        return False

    source = legacy.resolve_email_source(email)
    from core import db

    if source == "outlook":
        changed = db.release_unconsumed_outlook(email, note=note)
    elif source == "generic_api":
        changed = db.release_unconsumed_generic_api_email(email, note=note)
    elif source == "cloudflare_domain":
        changed = db.release_unconsumed_domain_email(email, note=note)
    elif source == "icloud_hide":
        changed = db.release_unconsumed_icloud_hide_email(email, note=note)
    else:
        # 临时邮箱不重新进入本地池，只清理进程上下文；已有本地账号时保留上下文。
        if db.get_account_by_email(email) is not None:
            return False
        legacy.release_email(email, status="available", note=note)
        changed = True

    if changed:
        legacy.logger.info("[EmailProvider] 已回收未消耗邮箱: source=%s, email=%s", source, email)
    return changed
