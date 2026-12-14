"""邮箱完整地址归属的统一判据。

邮箱池的 ``registered_account_id`` 只是缓存引用，不能单独证明归属。账号当前
``email`` 和 ``original_email_line`` 的地址部分才是身份事实；母邮箱和派生子
邮箱也因此天然保持为两个不同的完整地址。
"""
from __future__ import annotations

import json
from collections.abc import Mapping

from core.storage.orm.array_predicates import array_member
from core.storage import postgres as pg, records as store
from sqlalchemy import Text, func, or_, select
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session


def normalize_address(value) -> str:
    """只做首尾空白和大小写规范化，不去标签、不合并地址。"""
    return str(value or "").strip().lower()


def original_address(value) -> str:
    """从兼容的原邮箱行取完整地址部分。"""
    text = str(value or "").strip()
    if not text:
        return ""
    return normalize_address(text.split("----", 1)[0].split("====", 1)[0])


def account_addresses(account: Mapping) -> set[str]:
    return {
        address
        for address in (
            normalize_address(account.get("email")),
            original_address(account.get("original_email_line")),
        )
        if address
    }


def account_currently_matches_address(account: Mapping, address: str) -> bool:
    return normalize_address(account.get("email")) == normalize_address(address)


def _account_extra(account: Mapping) -> dict:
    extra = account.get("extra_json") or {}
    if isinstance(extra, str):
        try:
            extra = json.loads(extra)
        except (TypeError, ValueError):
            extra = {}
    return extra if isinstance(extra, dict) else {}


def account_registration_confirmed(account: Mapping) -> bool:
    """判断现存账号是否有完成注册证据。"""
    if bool(account.get("account_has_access_token")) or str(account.get("access_token") or "").strip():
        return True
    extra = _account_extra(account)
    return bool(
        extra.get("imported_registered") is True
        or extra.get("registration_checkpoint") in {
            "registered", "token_obtained", "core_persisted", "postprocessing", "completed",
        }
        or str(account.get("email_change_status") or "").strip().lower() == "success"
    )


def account_identity_sql(account_alias: str, address_sql: str) -> str:
    """返回可嵌入 SQL 的完整地址身份条件。"""
    email = f"LOWER(BTRIM(COALESCE({account_alias}.email, '')))"
    original = (
        "LOWER(BTRIM(SPLIT_PART("
        f"SPLIT_PART(COALESCE({account_alias}.data->>'original_email_line', ''), '----', 1), "
        "'====', 1)))"
    )
    return f"({email} = {address_sql} OR {original} = {address_sql})"


def fetch_accounts_for_addresses(addresses, *, conn) -> dict[str, list[dict]]:
    normalized = sorted({normalize_address(value) for value in addresses if normalize_address(value)})
    result: dict[str, list[dict]] = {address: [] for address in normalized}
    if not normalized:
        return result
    model = record_model(store.ACCOUNTS)
    original = func.lower(func.btrim(func.split_part(func.split_part(func.coalesce(
        model.data['original_email_line'].astext, ''), '----', 1), '====', 1)))
    statement = select(model).where(or_(array_member(func.lower(func.btrim(func.coalesce(model.email, ''))), normalized, Text()),
        array_member(original, normalized, Text()))).order_by(model.id)
    with orm_session(conn) as session:
        for raw in session.scalars(statement):
            account = store.merge_row(store.ACCOUNTS, entity_row(store.ACCOUNTS, raw))
            for address in account_addresses(account):
                if address in result:
                    result[address].append(account)
    return result


def _select_account(row: Mapping, address: str, accounts: list[dict]) -> tuple[dict | None, str]:
    if not accounts:
        return None, ""
    linked_id = row.get("registered_account_id")
    account = max(accounts, key=lambda candidate: (
        account_currently_matches_address(candidate, address),
        linked_id is not None and str(candidate.get("id")) == str(linked_id),
        int(candidate.get("id") or 0),
    ))
    return account, "current" if account_currently_matches_address(account, address) else "original"


def linked_account_for_pool(row: Mapping, *, conn) -> tuple[dict | None, str]:
    """按当前邮箱优先选择账号；陈旧池 ID 仅在身份也匹配时参与排序。"""
    address = normalize_address(row.get("email"))
    accounts = fetch_accounts_for_addresses([address], conn=conn).get(address, [])
    return _select_account(row, address, accounts)


def pool_protection(row: Mapping, *, conn) -> tuple[bool, str, dict | None]:
    """返回本地删除保护、reason_code 和精确关联账号。"""
    address = normalize_address(row.get("email"))
    accounts = fetch_accounts_for_addresses([address], conn=conn).get(address, [])
    account, _relation = _select_account(row, address, accounts)
    if account is None:
        return False, "", None
    return (
        True,
        "registration_confirmed" if any(account_registration_confirmed(item) for item in accounts)
        else "email_account_linked",
        account,
    )
