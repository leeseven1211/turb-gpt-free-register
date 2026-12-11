"""读取账号已有密码、套餐和两步验证状态。"""




def _account_extra(account: dict | None) -> dict:
    if not account:
        return {}
    raw = account.get("extra_json") or {}
    if isinstance(raw, str):
        try:
            import json

            raw = json.loads(raw)
        except (TypeError, ValueError):
            raw = {}
    return dict(raw) if isinstance(raw, dict) else {}


def _pending_registration_password(account: dict | None) -> str:
    extra = _account_extra(account)
    checkpoint = str(extra.get("registration_checkpoint") or "").strip().lower()
    target_status = str(
        (account or {}).get("registration_target_status")
        or (account or {}).get("target_status")
        or ""
    ).strip().lower()
    if checkpoint != "email_verification_pending" and target_status != "email_verification_pending":
        return ""
    if str((account or {}).get("access_token") or "").strip():
        return ""
    return str(
        extra.get("account_password")
        or extra.get("registration_password")
        or extra.get("login_password")
        or ""
    ).strip()


def _account_login_password(account: dict | None) -> str:
    """读取账号当前密码；旧账号兼容历史字段。"""
    extra = _account_extra(account)
    return str(
        extra.get("account_password")
        or extra.get("login_password")
        or extra.get("registration_password")
        or ""
    ).strip()


def _account_twofa_ready(account: dict | None, twofa_failed: bool = False) -> bool:
    if twofa_failed or not account or not str(account.get("totp_secret") or "").strip():
        return False
    extra = _account_extra(account)
    return not bool(extra.get("totp_setup_pending"))


def _account_plan_ready(account: dict | None) -> bool:
    return bool(account and str(account.get("plan_check_status") or "").strip().lower() == "success")
