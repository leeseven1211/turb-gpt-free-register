"""历史缝合设备画像的纯 ORM 清单扫描、密文备份、原子修复与按指纹回滚。"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json

from cryptography.fernet import InvalidToken
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from core.storage import postgres
from core.storage.accounts.entities import AccountDeviceProfile, AccountProtocolSession
from core.storage.orm.record_entities import AccountIdentity
from core.storage.orm.session import orm_read_session, orm_session
from . import device_support as shared
from . import repair_stitched_device_payload as payload_mod

Config = shared.Config
BackfillError = shared.BackfillError


def _guard_schema(config: Config) -> None:
    if config.schema != postgres.schema_name():
        raise BackfillError("schema_mismatch")


def _decrypt(encrypted_payload: str, cipher) -> dict | None:
    try:
        value = json.loads(cipher.decrypt(encrypted_payload.encode("ascii")).decode("utf-8"))
        return value if isinstance(value, dict) else None
    except (InvalidToken, ValueError, TypeError, UnicodeError, RecursionError, AttributeError):
        return None


def _bad_unexpired_session(sess_row, *, cipher, now_dt: datetime) -> dict | None:
    if sess_row is None:
        return None
    exp = sess_row["expires_at"]
    exp_utc = None
    if exp is not None:
        exp_utc = exp.replace(tzinfo=timezone.utc) if exp.tzinfo is None else exp.astimezone(timezone.utc)
        if exp_utc <= now_dt:
            return None
    senv = _decrypt(sess_row["encrypted_payload"], cipher)
    if senv is None:
        return None
    spl = senv.get("payload") if isinstance(senv.get("payload"), dict) else senv
    sbp = spl.get("browser_profile") if isinstance(spl, dict) else None
    if not payload_mod.is_invalid_session_profile(sbp):
        return None
    return {
        "encrypted_payload": sess_row["encrypted_payload"],
        "expires_at": shared._utc(exp_utc) if exp_utc is not None else None,
        "updated_at": shared._utc(sess_row["updated_at"]),
        "cipher_sha256": shared._digest(sess_row["encrypted_payload"]),
    }


def scan_manifest(config: Config) -> dict:
    """只读扫描全表历史缝合画像及关联的未过期坏会话，生成固定摘要清单。"""
    cipher = shared._cipher(config)
    _guard_schema(config)
    now_dt = datetime.now(timezone.utc)
    now_iso = shared._utc(now_dt)
    contract = payload_mod.manifest_contract()
    candidates, skipped = [], Counter()
    unarchived, archived_cnt, bad_sess_cnt = 0, 0, 0

    with shared._connect(config, read_only=True) as conn:
        shared._require_tables(conn, config)
        scope = shared._scope(conn, config)
        with orm_read_session(conn) as session:
            prof_stmt = select(
                AccountDeviceProfile.account_id, AccountDeviceProfile.source,
                AccountDeviceProfile.encrypted_payload, AccountIdentity.email, AccountIdentity.archived,
            ).join(AccountIdentity, AccountIdentity.id == AccountDeviceProfile.account_id).order_by(AccountDeviceProfile.account_id)
            rows = session.execute(prof_stmt).mappings().all()
            sess_stmt = select(
                AccountProtocolSession.account_id, AccountProtocolSession.encrypted_payload,
                AccountProtocolSession.expires_at, AccountProtocolSession.updated_at,
            ).where((AccountProtocolSession.expires_at.is_(None)) | (AccountProtocolSession.expires_at > now_dt))
            sess_by_aid = {r["account_id"]: r for r in session.execute(sess_stmt).mappings().all()}

    for row in rows:
        email = str(row["email"] or "").strip().lower()
        if not email:
            skipped["account_email_missing"] += 1
            continue
        env = _decrypt(row["encrypted_payload"], cipher)
        if env is None:
            skipped["source_decryption_failed"] += 1
            continue
        repaired_env, reason, before_pl_sha, after_pl_sha = payload_mod.repair_envelope(
            env, source=row["source"], account_id=int(row["account_id"]), email=email, now_iso=now_iso,
        )
        if reason or repaired_env is None:
            skipped[reason or "projection_failed"] += 1
            continue
        has_bad_sess = _bad_unexpired_session(sess_by_aid.get(row["account_id"]), cipher=cipher, now_dt=now_dt) is not None
        if bool(row["archived"]):
            archived_cnt += 1
        else:
            unarchived += 1
        if has_bad_sess:
            bad_sess_cnt += 1
        candidates.append({
            "account_id": int(row["account_id"]), "email_sha256": shared._digest(email),
            "archived": bool(row["archived"]), "before_cipher_sha256": shared._digest(row["encrypted_payload"]),
            "before_payload_sha256": before_pl_sha, "after_payload_sha256": after_pl_sha,
            "has_unexpired_bad_session": has_bad_sess,
        })

    manifest = {
        "version": 1, "source": contract["source"], "scope_sha256": scope,
        "policy_sha256": contract["policy"], "created_at": now_iso, "candidates": candidates,
    }
    manifest["manifest_sha256"] = shared._digest(manifest)
    return {
        "manifest": manifest, "total_profiles": len(rows), "candidate_count": len(candidates),
        "candidate_unarchived": unarchived, "candidate_archived": archived_cnt,
        "unexpired_bad_session_count": bad_sess_cnt, "skipped": dict(skipped),
    }


def validate_manifest_scope(config: Config, manifest: dict) -> None:
    _guard_schema(config)
    with shared._connect(config, read_only=True) as conn:
        shared._require_tables(conn, config)
        if shared._scope(conn, config) != manifest.get("scope_sha256"):
            raise BackfillError("manifest_scope_mismatch")


def export_backup(config: Config, manifest: dict) -> dict:
    """只读导出候选账号的原密文档案与未过期坏会话密文，不包含明文邮箱。"""
    cipher = shared._cipher(config)
    _guard_schema(config)
    now_dt = datetime.now(timezone.utc)
    contract = payload_mod.manifest_contract()
    candidate_aids = [int(c["account_id"]) for c in manifest.get("candidates", [])]
    items: list[dict] = []

    with shared._connect(config, read_only=True) as conn:
        shared._require_tables(conn, config)
        scope = shared._scope(conn, config)
        if scope != manifest.get("scope_sha256"):
            raise BackfillError("manifest_scope_mismatch")
        prof_rows, sess_by_aid = [], {}
        if candidate_aids:
            with orm_read_session(conn) as session:
                prof_stmt = select(
                    AccountDeviceProfile.account_id, AccountDeviceProfile.source,
                    AccountDeviceProfile.encrypted_payload, AccountDeviceProfile.last_used_at,
                    AccountDeviceProfile.updated_at, AccountIdentity.email,
                ).join(AccountIdentity, AccountIdentity.id == AccountDeviceProfile.account_id).where(
                    AccountDeviceProfile.account_id.in_(candidate_aids),
                ).order_by(AccountDeviceProfile.account_id)
                prof_rows = session.execute(prof_stmt).mappings().all()
                sess_stmt = select(
                    AccountProtocolSession.account_id, AccountProtocolSession.encrypted_payload,
                    AccountProtocolSession.expires_at, AccountProtocolSession.updated_at,
                ).where(AccountProtocolSession.account_id.in_(candidate_aids))
                sess_by_aid = {r["account_id"]: r for r in session.execute(sess_stmt).mappings().all()}

    for row in prof_rows:
        aid = int(row["account_id"])
        email = str(row["email"] or "").strip().lower()
        before_sess = _bad_unexpired_session(sess_by_aid.get(aid), cipher=cipher, now_dt=now_dt)
        items.append({
            "account_id": aid, "email_sha256": shared._digest(email), "source": row["source"],
            "before_encrypted_payload": row["encrypted_payload"],
            "before_last_used_at": shared._utc(row["last_used_at"]),
            "before_updated_at": shared._utc(row["updated_at"]),
            "before_cipher_sha256": shared._digest(row["encrypted_payload"]),
            "before_session": before_sess,
        })

    backup = {
        "version": 1, "source": contract["source"], "scope_sha256": scope,
        "manifest_sha256": manifest.get("manifest_sha256"), "created_at": shared._utc(now_dt), "items": items,
    }
    backup["backup_sha256"] = shared._digest(backup)
    return backup


def _lock_account_and_profile(session, aid: int, email_sha256: str) -> tuple[str | None, dict | None, str | None]:
    acct = session.execute(
        select(AccountIdentity.email).where(AccountIdentity.id == aid).with_for_update(),
    ).mappings().first()
    email = str((acct or {}).get("email") or "").strip().lower()
    if not email or shared._digest(email) != email_sha256:
        return None, None, "account_changed"
    prof = session.execute(
        select(AccountDeviceProfile.source, AccountDeviceProfile.encrypted_payload).where(
            AccountDeviceProfile.account_id == aid).with_for_update(),
    ).mappings().first()
    return email, prof, None


def apply_candidates(config: Config, manifest: dict, cipher) -> list[dict]:
    """在单一原子事务内按锁序修复候选缝合画像，并清理对应的未过期坏会话。"""
    _guard_schema(config)
    active_cipher = cipher or shared._cipher(config)
    apply_now = datetime.now(timezone.utc)
    apply_iso = shared._utc(apply_now)
    items: list[dict] = []

    with shared._connect(config, read_only=False) as conn:
        shared._require_tables(conn, config)
        if shared._scope(conn, config) != manifest.get("scope_sha256"):
            raise BackfillError("manifest_scope_mismatch")
        with orm_session(conn) as session:
            for candidate in manifest["candidates"]:
                aid = int(candidate["account_id"])
                email, prof, lock_err = _lock_account_and_profile(session, aid, candidate["email_sha256"])
                if lock_err:
                    items.append({"account_id": aid, "outcome": lock_err, "session_invalidated": False})
                    continue
                if not prof or prof["source"] != "legacy_extra_json" or shared._digest(prof["encrypted_payload"]) != candidate["before_cipher_sha256"]:
                    items.append({"account_id": aid, "outcome": "profile_changed", "session_invalidated": False})
                    continue
                env = _decrypt(prof["encrypted_payload"], active_cipher)
                if env is None:
                    items.append({"account_id": aid, "outcome": "source_decryption_failed", "session_invalidated": False})
                    continue
                repaired_env, reason, before_pl_sha, after_pl_sha = payload_mod.repair_envelope(
                    env, source=prof["source"], account_id=aid, email=email or "", now_iso=apply_iso,
                )
                if reason or repaired_env is None or before_pl_sha != candidate["before_payload_sha256"] or after_pl_sha != candidate["after_payload_sha256"]:
                    items.append({"account_id": aid, "outcome": reason or "payload_changed", "session_invalidated": False})
                    continue
                after_cipher = active_cipher.encrypt(json.dumps(repaired_env, ensure_ascii=False, allow_nan=False).encode("utf-8")).decode("ascii")
                session.execute(update(AccountDeviceProfile).where(AccountDeviceProfile.account_id == aid).values(
                    encrypted_payload=after_cipher, updated_at=apply_now).execution_options(synchronize_session=False))
                sess = session.execute(select(AccountProtocolSession.encrypted_payload, AccountProtocolSession.expires_at, AccountProtocolSession.updated_at).where(
                    AccountProtocolSession.account_id == aid).with_for_update()).mappings().first()
                invalidated = False
                if _bad_unexpired_session(sess, cipher=active_cipher, now_dt=apply_now) is not None:
                    session.execute(delete(AccountProtocolSession).where(AccountProtocolSession.account_id == aid).execution_options(synchronize_session=False))
                    invalidated = True
                items.append({"account_id": aid, "outcome": "repaired", "session_invalidated": invalidated, "after_cipher_sha256": shared._digest(after_cipher)})
    return items


def rollback_backup(config: Config, backup: dict) -> list[dict]:
    """根据私有备份无损回滚未发生二次改写的修复行，并恢复原未过期会话密文。"""
    _guard_schema(config)
    items: list[dict] = []

    with shared._connect(config, read_only=False) as conn:
        shared._require_tables(conn, config)
        if shared._scope(conn, config) != backup.get("scope_sha256"):
            raise BackfillError("backup_scope_mismatch")
        with orm_session(conn) as session:
            for item in backup.get("items", []):
                aid = int(item["account_id"])
                after_sha = item.get("after_cipher_sha256")
                if not after_sha:
                    items.append({"account_id": aid, "outcome": "skipped_not_applied", "session_restored": False})
                    continue
                email, prof, lock_err = _lock_account_and_profile(session, aid, item["email_sha256"])
                if lock_err:
                    items.append({"account_id": aid, "outcome": lock_err, "session_restored": False})
                    continue
                if not prof or prof["source"] != item["source"] or shared._digest(prof["encrypted_payload"]) != after_sha:
                    items.append({"account_id": aid, "outcome": "profile_changed_after_repair", "session_restored": False})
                    continue
                session.execute(update(AccountDeviceProfile).where(AccountDeviceProfile.account_id == aid).values(
                    encrypted_payload=item["before_encrypted_payload"], updated_at=datetime.fromisoformat(item["before_updated_at"]),
                ).execution_options(synchronize_session=False))
                sess_restored = False
                before_sess = item.get("before_session")
                if isinstance(before_sess, dict):
                    stmt = pg_insert(AccountProtocolSession).values(
                        account_id=aid, normalized_email=email or "", encrypted_payload=before_sess["encrypted_payload"],
                        expires_at=(datetime.fromisoformat(before_sess["expires_at"]) if before_sess.get("expires_at") else None),
                        updated_at=datetime.fromisoformat(before_sess["updated_at"]),
                    ).on_conflict_do_nothing(index_elements=[AccountProtocolSession.account_id]).returning(AccountProtocolSession.account_id)
                    sess_restored = session.scalar(stmt) is not None
                items.append({"account_id": aid, "outcome": "restored", "session_restored": sess_restored})
    return items
