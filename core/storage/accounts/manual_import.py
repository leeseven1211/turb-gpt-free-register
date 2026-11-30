# -*- coding: utf-8 -*-
"""手动账号导入的解析与私有材料存储。"""
from __future__ import annotations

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
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"""
            SELECT 1 AS present
            FROM {postgres_store.qualified(record_store.ACCOUNTS.name)}
            WHERE lower(btrim(COALESCE(email, ''))) = %s
            LIMIT 1
            """,
            (normalized_email,),
        )
        return cur.fetchone() is not None


def _save_private_material(
    conn,
    *,
    account_id: int,
    material: dict,
    normalized_email: str,
    at: str,
) -> None:
    payload = {
        "version": 1,
        "account_id": int(account_id),
        "email": material["email"],
        "normalized_email": normalized_email,
        "password": material["password"],
        "totp_secret": material["totp_secret"],
        "code_url": material["code_url"],
    }
    encrypted = encrypt_private_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
    table = postgres_store.qualified(TABLE_NAME)
    with conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {table}
                (account_id, normalized_email, encrypted_payload, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (int(account_id), normalized_email, encrypted, at, at),
        )


def import_accounts(text: str) -> dict:
    """导入账号列表，认证材料只写入账号专属加密私有表。"""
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


def read_import_materials(account_id: int) -> dict | None:
    """仅供单条本地人工查看，按导入时邮箱绑定读取四项材料。

    返回键固定为 ``email``、``password``、``totp_secret``、``code_url``。
    解密或私有载荷结构损坏时抛出稳定的 RuntimeConfigStoreError；材料不会
    带入通用接口或账号操作回执。
    """
    init()
    table = postgres_store.qualified(TABLE_NAME)
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT account_id, normalized_email, encrypted_payload
            FROM {table}
            WHERE account_id = %s
            """,
            (int(account_id),),
        )
        row = cur.fetchone()
    if not row:
        return None
    try:
        payload = json.loads(decrypt_private_text(row["encrypted_payload"]))
    except RuntimeConfigStoreError:
        raise
    except (TypeError, ValueError):
        raise RuntimeConfigStoreError("invalid_private_payload") from None
    if not isinstance(payload, dict):
        raise RuntimeConfigStoreError("invalid_private_payload")
    required = {
        "version",
        "account_id",
        "email",
        "normalized_email",
        "password",
        "totp_secret",
        "code_url",
    }
    if not required.issubset(payload):
        raise RuntimeConfigStoreError("invalid_private_payload")
    if (
        type(payload["version"]) is not int
        or payload["version"] != 1
        or type(payload["account_id"]) is not int
        or payload["account_id"] != int(row["account_id"])
        or type(payload["normalized_email"]) is not str
        or payload["normalized_email"] != row["normalized_email"]
        or any(type(payload[key]) is not str for key in ("email", "password", "totp_secret", "code_url"))
    ):
        raise RuntimeConfigStoreError("invalid_private_payload")
    return {
        "email": payload["email"],
        "password": payload["password"],
        "totp_secret": payload["totp_secret"],
        "code_url": payload["code_url"],
    }
