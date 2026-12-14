"""邮箱提供方的库存适配，保持旧入口的动态替换与返回合同。"""
from __future__ import annotations


def get_registered_account(email: str) -> dict | None:
    """恢复邮箱上下文所需的已注册账号；不改变历史读模型。"""
    from core.storage import db_legacy

    return db_legacy.get_account_by_email(email)


def get_outlook_by_email(email: str) -> dict | None:
    from core.storage import db_legacy

    return db_legacy.get_outlook_by_email(email)


def release_outlook(email: str, status: str = "available", note: str | None = None) -> bool:
    from core.storage import db_legacy

    return db_legacy.release_outlook(email, status=status, note=note)


def import_outlook_accounts(records: list[dict]) -> tuple[int, int]:
    from core.storage import db_legacy

    return db_legacy.import_outlook_accounts(records)


def import_generic_api_emails(records: list[dict]) -> tuple[int, int]:
    from core.storage import db_legacy

    return db_legacy.import_generic_api_emails(records)


def get_generic_api_email_by_email(email: str) -> dict | None:
    from core.storage import db_legacy

    return db_legacy.get_generic_api_email_by_email(email)


def release_generic_api_email(email: str, status: str = "available", note: str | None = None) -> bool:
    from core.storage import db_legacy

    return db_legacy.release_generic_api_email(email, status=status, note=note)


def release_domain_email(email: str, status: str = "available", note: str | None = None) -> bool:
    from core.storage import db_legacy

    return db_legacy.release_domain_email(email, status=status, note=note)
