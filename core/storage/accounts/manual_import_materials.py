"""手动导入的加密原始资料读写与缺失凭据恢复。"""
from __future__ import annotations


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
    encrypted = owner.encrypt_private_text(
        owner.json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
    table = owner.postgres_store.qualified(owner.TABLE_NAME)
    with conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {table}
                (account_id, normalized_email, encrypted_payload, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (int(account_id), normalized_email, encrypted, at, at),
        )


def _read_import_materials(conn, account_id: int) -> dict | None:
    """在调用方连接内读取并校验原始资料，供复制和历史补齐共用。"""
    table = owner.postgres_store.qualified(owner.TABLE_NAME)
    with conn.cursor(row_factory=owner.dict_row) as cur:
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
        payload = owner.json.loads(owner.decrypt_private_text(row["encrypted_payload"]))
    except owner.RuntimeConfigStoreError:
        raise
    except (TypeError, ValueError):
        raise owner.RuntimeConfigStoreError("invalid_private_payload") from None
    if not isinstance(payload, dict):
        raise owner.RuntimeConfigStoreError("invalid_private_payload")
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
        raise owner.RuntimeConfigStoreError("invalid_private_payload")
    if (
        type(payload["version"]) is not int
        or payload["version"] != 1
        or type(payload["account_id"]) is not int
        or payload["account_id"] != int(row["account_id"])
        or type(payload["normalized_email"]) is not str
        or payload["normalized_email"] != row["normalized_email"]
        or any(type(payload[key]) is not str for key in ("email", "password", "totp_secret", "code_url"))
    ):
        raise owner.RuntimeConfigStoreError("invalid_private_payload")
    return {
        "email": payload["email"],
        "password": payload["password"],
        "totp_secret": payload["totp_secret"],
        "code_url": payload["code_url"],
    }


def read_import_materials(account_id: int) -> dict | None:
    """按需读取加密原始导入资料，不反映后续改密或密钥轮换。"""
    owner.init()
    with owner.postgres_store.connect() as conn:
        return owner._read_import_materials(conn, account_id)


def restore_account_credentials(account_id: int) -> dict:
    """将历史导入资料补入同一账号的缺失凭据，保留后续修改和认证检查点。"""
    owner.init()
    with owner.record_store.transaction() as conn:
        account = owner.record_store.get_row(owner.record_store.ACCOUNTS, account_id, conn=conn, for_update=True)
        if account is None:
            raise owner.ImportCredentialsError("account_missing", "账号不存在", 404)
        material = owner._read_import_materials(conn, account_id)
        if material is None:
            raise owner.ImportCredentialsError("manual_import_materials_missing", "账号没有可补齐的原始导入资料")
        email = account.get("email")
        if account.get("email_source") != owner._SOURCE or not isinstance(email, str) or not email.strip():
            raise owner.ImportCredentialsError("manual_import_identity_mismatch", "账号当前身份与原始导入资料不一致")
        addresses = owner._normalized_emails(conn, {email, material["email"]})
        if addresses[email] != addresses[material["email"]]:
            raise owner.ImportCredentialsError("manual_import_identity_mismatch", "账号当前身份与原始导入资料不一致")
        extra = account.get("extra_json")
        if extra is None or extra == "":
            extra = {}
        try:
            if isinstance(extra, str):
                extra = owner.json.loads(extra)
            if not isinstance(extra, dict):
                raise ValueError
        except (TypeError, ValueError):
            raise owner.ImportCredentialsError("manual_import_account_metadata_invalid", "账号认证资料格式异常，无法补齐") from None
        changes, restored = {}, []
        has_password = any(
            str(values.get(key) or "").strip()
            for values in (extra, account)
            for key in ("account_password", "login_password", "registration_password")
        )
        if not has_password:
            if not material["password"].strip():
                raise owner.RuntimeConfigStoreError("invalid_private_payload")
            extra.update(account_password=material["password"].strip(), account_password_state="candidate")
            changes["extra_json"] = owner.json.dumps(extra, ensure_ascii=False)
            restored.append("password")
            has_password = True
        if (not str(account.get("totp_secret") or "").strip()
                and not any(extra.get(key) for key in (
                    "totp_rotation_disabled", "totp_previous_secret", "totp_pending_secret", "totp_setup_pending",
                ))):
            if not material["totp_secret"].strip():
                raise owner.RuntimeConfigStoreError("invalid_private_payload")
            changes["totp_secret"] = material["totp_secret"].strip()
            restored.append("totp_secret")
        if changes:
            owner.record_store.patch_row(owner.record_store.ACCOUNTS, account_id, {**changes, "updated_at": owner._now()}, conn=conn)
        return {
            "id": account_id, "updated": bool(changes), "restored_fields": restored,
            "has_account_password": has_password,
            "totp_enabled": bool(str(changes.get("totp_secret", account.get("totp_secret")) or "").strip()),
        }


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.accounts.manual_import as owner
