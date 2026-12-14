# -*- coding: utf-8 -*-
"""手动账号导入的解析与私有材料存储。"""
from __future__ import annotations
from sqlalchemy import func, select
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session

import json
import re
import threading
from datetime import datetime, timezone

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.email.validity import facts_for_address, lock_email_validity
from core.storage.runtime_config import (
    RuntimeConfigStoreError,
    decrypt_private_text,
    encrypt_private_text,
)


TABLE_NAME = "account_manual_import_materials"
_READY_KEY: tuple[str, str] | None = None
_LOCK = threading.RLock()
_SOURCE = "manual_import"
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ImportCredentialsError(ValueError):
    """历史导入凭据补齐失败，错误信息不包含认证材料。"""

    def __init__(self, code: str, message: str, status: int = 409):
        super().__init__(message)
        self.code = code
        self.status = status


def is_database_error(error: BaseException) -> bool:
    """公开导入入口的存储错误分类，保持历史驱动和池超时捕获范围。"""
    import psycopg
    from psycopg_pool import PoolTimeout
    return isinstance(error, (psycopg.Error, PoolTimeout))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _normalized_emails(conn, addresses: set[str]) -> dict[str, str]:
    """与账号规范邮箱索引共用数据库大小写规则，保留完整地址。"""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT email, lower(btrim(COALESCE(email, ''))) AS normalized_email "
            "FROM unnest(%s::text[]) AS inputs(email)",
            (sorted(addresses),),
        )
        return {row["email"]: row["normalized_email"] for row in cur.fetchall()}


def _ensure_schema(conn) -> None:
    table = postgres_store.qualified(TABLE_NAME)
    accounts = postgres_store.qualified(record_store.ACCOUNTS.name)
    with conn.cursor() as cur:
        cur.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {table} (
                account_id BIGINT PRIMARY KEY
                    REFERENCES {accounts}(id) ON DELETE CASCADE,
                normalized_email TEXT NOT NULL,
                encrypted_payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def init() -> None:
    """初始化手动导入私有材料表。"""
    global _READY_KEY
    key = (postgres_store.database_url(), postgres_store.schema_name())
    with _LOCK:
        if _READY_KEY == key:
            return
        record_store.init()
        with postgres_store.connect() as conn:
            record_store.advisory_xact_lock(
                conn,
                f"manual-import-schema:{postgres_store.schema_name()}",
            )
            _ensure_schema(conn)
        _READY_KEY = key


def reset_ready() -> None:
    """测试切换 schema 后强制重新检查私有表。"""
    global _READY_KEY
    with _LOCK:
        _READY_KEY = None


def _parse_line(line: str) -> tuple[dict | None, str]:
    if "\x00" in str(line):
        return None, "导入材料包含非法字符"
    parts = str(line).split("----")
    email = str(parts[0] if parts else "").lstrip("\ufeff").strip()
    if not email:
        return None, "邮箱缺失"
    if not _EMAIL_PATTERN.fullmatch(email):
        return {"email": email}, "邮箱格式无效"
    if len(parts) > 4:
        return {"email": email}, "导入行字段数量不正确"
    password = str(parts[1]) if len(parts) > 1 else ""
    totp_secret = str(parts[2]) if len(parts) > 2 else ""
    missing = []
    if not password.strip():
        missing.append("密码")
    if not totp_secret.strip():
        missing.append("2FA密钥")
    if missing:
        return {"email": email}, "、".join(missing) + "缺失"
    return {
        "email": email,
        "password": password,
        "totp_secret": totp_secret,
        "code_url": str(parts[3]).strip() if len(parts) == 4 else "",
    }, ""


def _find_account(conn, normalized_email: str) -> bool:
    model = record_model(record_store.ACCOUNTS)
    statement = select(model.id).where(func.lower(func.btrim(func.coalesce(model.email, ''))) == normalized_email).limit(1)
    with orm_session(conn) as session:
        return session.scalar(statement) is not None


from core.storage.accounts.manual_import_materials import (
    _save_private_material,
    _read_import_materials,
    read_import_materials,
    restore_account_credentials,
)


def import_accounts(text: str) -> dict:
    """导入正常账号凭据，并在同一事务中保留加密原始资料。"""
    init()
    parsed_lines = []
    addresses = set()
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        if not raw_line.strip():
            continue
        material, parse_reason = _parse_line(raw_line)
        if material and not parse_reason:
            addresses.add(material["email"])
        parsed_lines.append((line_number, material, parse_reason))
    result_rows = []
    imported_count = duplicate_count = invalid_count = 0
    seen = set()

    with record_store.transaction() as conn:
        lock_email_validity(conn, shared=True)
        normalized_emails = _normalized_emails(conn, addresses)
        lock_addresses = set(normalized_emails.values())
        # 兼容已有注册写入口的 Python 小写地址锁，同时固定数据库规范地址锁。
        lock_addresses.update(address.lower() for address in addresses)
        for normalized_email in sorted(lock_addresses):
            record_store.advisory_xact_lock(conn, f"registered-account:{normalized_email}")
        for line_number, material, parse_reason in parsed_lines:
            if parse_reason or material is None:
                invalid_count += 1
                result_rows.append({
                    "line": line_number,
                    "status": "invalid",
                    "reason": parse_reason or "邮箱缺失",
                })
                continue

            email = material["email"]
            normalized_email = normalized_emails[email]
            if normalized_email in seen:
                duplicate_count += 1
                result_rows.append({
                    "line": line_number,
                    "status": "duplicate",
                    "reason": "同批邮箱重复",
                })
                continue

            existing = _find_account(conn, normalized_email)
            if existing:
                duplicate_count += 1
                result_rows.append({
                    "line": line_number,
                    "status": "duplicate",
                    "reason": "账号已存在",
                })
                continue

            seen.add(normalized_email)
            at = _now()
            code_url_missing = not material["code_url"]
            email_facts = facts_for_address(
                email,
                source="",
                conn=conn,
            )
            inherited_invalid = bool(email_facts.get("email_invalid"))
            invalid_reason = "邮箱取码链接缺失" if code_url_missing else (
                str(email_facts.get("email_invalid_reason") or "")
                if inherited_invalid else ""
            )
            receipt_reason = "邮箱取码链接缺失" if code_url_missing else (
                "邮箱已存在失效标记" if inherited_invalid else ""
            )
            email_invalid = bool(code_url_missing or email_facts.get("email_invalid"))
            account_payload = {
                "email": email,
                "created_at": at,
                "updated_at": at,
                "email_source": _SOURCE,
                "email_invalid": email_invalid,
                "email_invalid_reason": invalid_reason or None,
                "email_invalid_source": _SOURCE if code_url_missing else (
                    str(email_facts.get("email_invalid_source") or _SOURCE)
                    if email_invalid else _SOURCE
                ),
                "email_invalid_at": at if code_url_missing else (
                    str(email_facts.get("email_invalid_at") or at)
                    if email_invalid else None
                ),
                "manual_import_line": line_number,
                "manual_imported_at": at,
                "extra_json": json.dumps({
                    "account_password": material["password"].strip(),
                    "account_password_state": "candidate",
                }, ensure_ascii=False),
                "totp_secret": material["totp_secret"].strip(),
            }
            if email_invalid:
                account_payload["email_invalid_email"] = email
            account_id = record_store.insert_row(
                record_store.ACCOUNTS,
                account_payload,
                conn=conn,
            )
            _save_private_material(
                conn,
                account_id=account_id,
                material=material,
                normalized_email=normalized_email,
                at=at,
            )
            imported_count += 1
            result_rows.append({
                "line": line_number,
                "status": "imported",
                "reason": receipt_reason,
            })

    return {
        "imported_count": imported_count,
        "duplicate_count": duplicate_count,
        "invalid_count": invalid_count,
        "rows": result_rows,
    }
