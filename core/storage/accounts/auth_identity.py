"""账号稳定身份的派生和读写。"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import uuid
from dataclasses import dataclass
from typing import Any
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from core.storage.accounts.entities import AccountProtocolIdentity
from core.storage.orm.record_entities import AccountIdentity
from core.storage.orm.session import orm_session

from config.browser import BROWSER_PROFILE_POOL, build_browser_environment
from core.storage import postgres as postgres_store
from core.storage.accounts.auth_schema import AccountAuthStorageError, _qualified, init

_PROFILE_VERSION = 1
# These are the only fields copied into the long-lived identity.  Geo, locale,
# timezone, session IDs, trace IDs, Sentinel state, and request-level values are
# intentionally reconstructed or generated for each BrowserSession.
_STABLE_PROFILE_FIELDS = (
    "device_os",
    "screen_width",
    "screen_height",
    "screen_avail_width",
    "screen_avail_height",
    "outer_width",
    "outer_height",
    "viewport_width",
    "viewport_height",
    "color_depth",
    "device_pixel_ratio",
    "hardware_concurrency",
    "device_memory",
    "js_heap_size_limit",
    "browser_family",
    "browser_os",
    "navigator_platform",
    "navigator_vendor",
    "user_agent_data_platform",
    "safari_version",
    "safari_webkit_version",
    "chrome_major",
    "chrome_full_version",
    "user_agent",
    "send_client_hints",
    "sec_ch_ua",
    "sec_ch_ua_platform",
    "sec_ch_ua_platform_version",
    "sec_ch_ua_arch",
    "sec_ch_ua_bitness",
    "sec_ch_ua_model",
    "sec_ch_ua_full_version_list",
    "sec_ch_ua_mobile",
    "impersonate",
    "navigator_language",
    "navigator_languages",
    "accept_language",
    "timezone_iana",
    "timezone_offset_minutes",
    "timezone_name",
    "locale_profile",
    "webgl_vendor",
    "webgl_renderer",
    "max_touch_points",
    "navigator_proto_samples",
    "document_key_samples",
    "window_key_samples",
    "script_src_samples",
    "window_feature_flags",
    "build_id",
)


@dataclass(frozen=True)
class BrowserIdentity:
    """The safe identity view passed to a BrowserSession.

    ``profile_key`` is intentionally absent.  It is only retained inside the
    private table so a normal service result cannot accidentally serialize it.
    """

    identity_id: int
    account_id: int
    profile_version: int
    profile_ref: str
    device_id: str
    browser_profile: dict[str, Any]

    def session_payload(self) -> dict[str, Any]:
        """Return the minimal immutable fields a BrowserSession needs."""
        return {
            "identity_id": self.identity_id,
            "account_id": self.account_id,
            "profile_version": self.profile_version,
            "profile_ref": self.profile_ref,
            "device_id": self.device_id,
            "browser_profile": json.loads(json.dumps(self.browser_profile, ensure_ascii=False)),
        }


def _material(profile_key: bytes, profile_version: int, label: str) -> bytes:
    message = f"turb-account-auth:v{int(profile_version)}:{label}".encode("utf-8")
    return hmac.new(profile_key, message, hashlib.sha256).digest()


def _choice(material: bytes, candidates: list[Any]) -> Any:
    if not candidates:
        raise AccountAuthStorageError("profile_candidates_empty")
    return candidates[int.from_bytes(material[:8], "big") % len(candidates)]


def _derive_identity(profile_key: str | bytes, profile_version: int = _PROFILE_VERSION) -> dict[str, Any]:
    """Derive one internally consistent, deterministic profile from a key.

    Candidate selection uses separate HMAC domains.  We never use email or
    account ID as a seed, and we do not slice one digest into every field.
    """
    if isinstance(profile_key, str):
        try:
            key_bytes = bytes.fromhex(profile_key)
        except ValueError as exc:
            raise AccountAuthStorageError("profile_key_invalid") from exc
    else:
        key_bytes = bytes(profile_key)
    if len(key_bytes) != 32:
        raise AccountAuthStorageError("profile_key_invalid")

    # Keep the candidate order stable within a profile version.  The current
    # browser implementation is macOS Chrome; the versioned split leaves room
    # for a later algorithm without silently drifting existing accounts.
    candidates = [dict(item) for item in BROWSER_PROFILE_POOL]
    screen = _choice(_material(key_bytes, profile_version, "screen"), candidates)
    cpu = _choice(
        _material(key_bytes, profile_version, "cpu"),
        [int(item["hardware_concurrency"]) for item in candidates],
    )
    memory = _choice(
        _material(key_bytes, profile_version, "memory"),
        [int(item["device_memory"]) for item in candidates],
    )
    heap = _choice(
        _material(key_bytes, profile_version, "heap"),
        [int(item["js_heap_size_limit"]) for item in candidates],
    )
    # OS and UA currently have one supported candidate.  They still have their
    # own domains so adding a second internally compatible candidate in v2 does
    # not couple the selector to another field.
    os_candidate = _choice(_material(key_bytes, profile_version, "os"), ["macOS"])
    ua_candidate = _choice(_material(key_bytes, profile_version, "ua"), ["chrome"])
    if os_candidate != "macOS" or ua_candidate != "chrome":  # pragma: no cover
        raise AccountAuthStorageError("profile_candidate_incompatible")

    base_profile = {
        "screen_width": int(screen["screen_width"]),
        "screen_height": int(screen["screen_height"]),
        "device_pixel_ratio": int(screen["device_pixel_ratio"]),
        "hardware_concurrency": cpu,
        "device_memory": memory,
        "js_heap_size_limit": heap,
    }
    complete = build_browser_environment({}, base_profile=base_profile)
    stable_profile = {
        key: json.loads(json.dumps(complete[key], ensure_ascii=False))
        for key in _STABLE_PROFILE_FIELDS
        if key in complete
    }
    device_bytes = bytearray(_material(key_bytes, profile_version, "device-id")[:16])
    # RFC 4122 UUID version/variant bits make the derived identifier look like
    # the UUID values generated by the existing BrowserSession implementation.
    device_bytes[6] = (device_bytes[6] & 0x0F) | 0x40
    device_bytes[8] = (device_bytes[8] & 0x3F) | 0x80
    return {
        "profile_version": int(profile_version),
        "profile_ref": _material(key_bytes, profile_version, "profile-ref").hex()[:12],
        "device_id": str(uuid.UUID(bytes=bytes(device_bytes))),
        "browser_profile": stable_profile,
    }


def _row_to_identity(row: dict[str, Any]) -> BrowserIdentity:
    try:
        profile = row.get("browser_profile") or {}
        if isinstance(profile, str):
            profile = json.loads(profile)
        if not isinstance(profile, dict):
            raise AccountAuthStorageError("identity_profile_invalid")
        profile = {
            key: json.loads(json.dumps(profile[key], ensure_ascii=False))
            for key in _STABLE_PROFILE_FIELDS
            if key in profile
        }
        required = {
            "screen_width", "screen_height", "device_pixel_ratio",
            "hardware_concurrency", "device_memory", "js_heap_size_limit",
        }
        if not required.issubset(profile):
            raise AccountAuthStorageError("identity_profile_incomplete")
        return BrowserIdentity(
            identity_id=int(row["id"]),
            account_id=int(row["account_id"]),
            profile_version=int(row["profile_version"]),
            profile_ref=str(row["profile_ref"]),
            device_id=str(row["device_id"]),
            browser_profile=profile,
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise AccountAuthStorageError("identity_row_invalid") from exc


def _identity_columns():
    model = AccountProtocolIdentity
    return (model.id, model.account_id, model.profile_version, model.device_id, model.browser_profile, model.profile_ref)


def _active_identity(session, account_id):
    model = AccountProtocolIdentity
    statement = select(*_identity_columns()).where(model.account_id == int(account_id),
        model.retired_at.is_(None)).order_by(model.profile_version.desc()).limit(1)
    row = session.execute(statement).mappings().first()
    return dict(row) if row is not None else None


def get_active_account_protocol_identity(account_id: int) -> BrowserIdentity | None:
    """读取有效身份，私有派生密钥从不进入投影。"""
    init()
    from psycopg.rows import dict_row
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        row = _active_identity(session, account_id)
    return _row_to_identity(row) if row else None


def ensure_account_protocol_identity(
    account_id: int,
    *,
    profile_version: int = _PROFILE_VERSION,
) -> BrowserIdentity:
    """持有账号行锁后读取或创建稳定身份，保持原冲突后防御性回读。"""
    init()
    account_id = int(account_id)
    profile_version = int(profile_version)
    if profile_version < 1:
        raise AccountAuthStorageError("profile_version_invalid")
    from psycopg.rows import dict_row
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        account = select(AccountIdentity.id).where(AccountIdentity.id == account_id).with_for_update()
        if session.scalar(account) is None:
            raise AccountAuthStorageError("account_not_found", f"账号不存在: {account_id}")
        existing = _active_identity(session, account_id)
        if existing:
            return _row_to_identity(existing)
        profile_key = secrets.token_bytes(32)
        derived = _derive_identity(profile_key, profile_version)
        model = AccountProtocolIdentity
        statement = insert(model).values(account_id=account_id, profile_version=derived['profile_version'],
            profile_key=profile_key.hex(), device_id=derived['device_id'], browser_profile=derived['browser_profile'],
            profile_ref=derived['profile_ref']).on_conflict_do_nothing(
                index_elements=[model.account_id, model.profile_version]).returning(*_identity_columns())
        inserted = session.execute(statement).mappings().first()
        if inserted:
            return _row_to_identity(dict(inserted))
        # 兼容未持有账号锁的旧进程：冲突后仍执行原有防御性回读。
        raced = _active_identity(session, account_id)
        if raced:
            return _row_to_identity(raced)
        raise AccountAuthStorageError("identity_create_failed")
