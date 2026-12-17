"""Rust AT 刷新的账号、设备和原生进程编排。"""
from __future__ import annotations

import logging
from copy import deepcopy

logger = logging.getLogger(__name__)


def run_refresh_at(
    email: str, *, proxy=None, proxy_supplier=None, identity=None,
    context_recorder=None, on_remote_request_started=None,
    on_authenticated=None, account_id: int | None = None, country: str | None = None,
    persist_session: bool = True, reuse_session: bool = True,
) -> dict:
    """Rust 内核刷新 AT；会话复用与保存独立控制。"""
    from datetime import datetime, timezone
    from core.kernels.rust import sentinel_rs as facade

    from core.accounts.credentials import get_account_login_credentials
    from core.kernels.rust.sentinel_rs.bridge import (
        RefreshBridgeRequest, log_level, resolve_binary, resolve_refresh_binary, run_refresh_protocol, timeout_seconds,
    )
    from core.storage import accounts as db
    from core.storage.accounts import device_profiles, protocol_sessions
    from core.kernels.rust.sentinel_rs.device_bridge import native_replay_input

    email = str(email or "").strip()
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    target = (db.get_account(int(account_id)) if account_id else db.get_account_by_email(email)) or {}
    actual_id = int(account_id or target.get("id") or 0) or None
    cached = {}
    remembered = {}
    if actual_id:
        if reuse_session:
            try:
                cached = protocol_sessions.load_session(actual_id, email) or {}
            except Exception:
                logger.warning("Rust 刷新：私有会话读取不可用，改用凭据重登")
        try:
            # 设备画像不带过期时间，会话过期后仍能沿用同一台设备。
            remembered = device_profiles.load_profile(actual_id, email) or {}
        except Exception:
            remembered = {}
    if not str(country or "").strip():
        # 未显式指定时跟随账号刷新区域，避免 JP 线路配 UTC/en-US 画像。
        from config import account as account_config

        country = str(getattr(account_config, "ACCOUNT_AT_REFRESH_COUNTRY", "") or "")
    password, secret = get_account_login_credentials(email)
    identity_payload = identity if isinstance(identity, dict) else {}
    replay = native_replay_input(identity_payload)
    replay_snapshot = identity_payload.get("device_snapshot") if replay else None
    replay_marker = None
    if isinstance(replay_snapshot, dict) and all(
        replay_snapshot.get(field) for field in ("id", "digest", "binding")
    ):
        # Storage validates this loader reference against the checkpoint and
        # immutable source row. Native result fields cannot replace its origin.
        replay_marker = {
            "profile_driver": replay_snapshot["profile_driver"],
            "registration_snapshot_id": replay_snapshot["id"],
            "snapshot_digest": replay_snapshot["digest"],
            "kernel_build": deepcopy(replay_snapshot["kernel_build"]),
            "device_id": replay_snapshot["device_id"],
            "generator_version": deepcopy(replay_snapshot.get("generator_version")),
            "emulation": replay_snapshot.get("emulation"),
            "binding": deepcopy(replay_snapshot["binding"]),
        }
    rust_slot = None
    ordinary_device_id = None
    fingerprint = replay.get("fingerprint")
    rust_fallback_profile = cached or remembered
    if replay:
        device_id = replay["device_id"]
        # Cookie sessions are identity-bearing too; an unrelated cache cannot
        # be mixed with the original snapshot's native fingerprint.
        cookies = tuple(
            item for item in (cached.get("cookies") or []) if isinstance(item, dict)
        ) if reuse_session and str(cached.get("device_id") or "") == device_id else ()
    else:
        from core.kernels.rust.sentinel_rs.profile_routing import resolve_rust_refresh_route

        rust_slot, rust_fallback_profile, device_id, cookies = resolve_rust_refresh_route(
            actual_id=actual_id,
            email=email,
            reuse_session=reuse_session,
            cached=cached,
            remembered=remembered,
            identity_payload=identity_payload,
            persist_session=persist_session,
        )
        from core.accounts.device_profile_service import profile_status

        has_existing_rust = rust_slot in {"primary", "secondary_rust"} or (
            rust_slot == "secondary_rust_missing" and profile_status(rust_fallback_profile) == "complete"
        )
        if has_existing_rust:
            from .refresh_profile import resolve_refresh_fingerprint

            fingerprint = resolve_refresh_fingerprint(
                actual_id=actual_id, email=email, device_id=device_id,
                selected=rust_fallback_profile,
            )
            from .refresh_identity import seed_identity_cookies

            cookies = seed_identity_cookies(cookies, device_id)
            ordinary_device_id = device_id
    selected_proxy = None
    if proxy_supplier is not None:
        try:
            selected_proxy = proxy_supplier(1)
        except Exception:
            selected_proxy = proxy
    else:
        selected_proxy = proxy

    remote = {"started": False}

    def note_remote():
        remote["started"] = True
        if callable(on_remote_request_started):
            on_remote_request_started()

    def on_progress(stage: str, state: str, detail: str | None) -> None:
        # 快路径只读 /api/auth/session，不算远端认证提交；重登阶段才算。
        if stage in {"authenticate", "password", "email_otp", "mfa_challenge", "workspace"}:
            remote["started"] = True

    request = RefreshBridgeRequest(
        email=email,
        # 严格回放仍绑定原产物与构建证据，普通刷新才使用可选的新产物。
        binary=resolve_binary() if replay else resolve_refresh_binary(),
        password=str(password or ""),
        totp_secret=str(secret or ""),
        device_id=device_id,
        user_id=str(target.get("user_id") or ""),
        account_id=str(target.get("chatgpt_account_id") or ""),
        proxy=str(selected_proxy or ""),
        country=str(country or ""),
        cookies=cookies,
        timeout_seconds=timeout_seconds(),
        log_level=log_level(),
        fingerprint=fingerprint,
        strict_replay=bool(replay),
        strict_vm=replay.get("strict_vm"),
        strict_kernel_build=replay.get("strict_kernel_build"),
    )
    payload = run_refresh_protocol(request, on_progress=on_progress)
    if replay and payload.get("ok"):
        from core.kernels.rust.sentinel_rs.bridge import SentinelRsResultInvalid

        observed_device_id = payload.get("device_id")
        if not isinstance(observed_device_id, str) or not observed_device_id:
            raise SentinelRsResultInvalid("sentinel_rs_replay_result_device_id_missing")
        if observed_device_id != replay["device_id"]:
            raise SentinelRsResultInvalid("sentinel_rs_replay_result_device_id_mismatch")
    if ordinary_device_id and payload.get("ok"):
        from .refresh_identity import verify_refresh_identity

        verify_refresh_identity(payload, ordinary_device_id)

    remote_started = bool(payload.get("remote_request_started") or remote["started"])
    if remote_started and payload.get("ok") and callable(on_remote_request_started):
        # 与 v3 对齐：真实发出远端请求后，让外层记录请求边界。
        note_remote()
    result = facade._rust_refresh_result(
        email=email, checked_at=checked_at, payload=payload, remote_started=remote_started,
    )
    device_snapshot = payload.get("device_snapshot")
    if isinstance(device_snapshot, dict):
        result["_device_snapshot"] = device_snapshot
        if actual_id and persist_session:
            from core.accounts.device_capture import persist_captured_snapshot

            evidence = dict(device_snapshot)
            evidence["registration_driver"] = str(target.get("registration_driver") or "")
            saved_snapshot = persist_captured_snapshot(actual_id, email, evidence)
            if not saved_snapshot.get("ok"):
                result["device_snapshot_diagnostic"] = saved_snapshot.get("diagnostic")

    private_session = None
    if result["ok"]:
        session = result.get("session") or {}
        private_session = {
            "cookies": list(payload.get("cookies") or []),
            "device_id": str(payload.get("device_id") or device_id),
            "browser_profile": (
                deepcopy(replay["fingerprint"]) if replay
                else facade._rust_profile(payload, rust_fallback_profile or {})
            ),
            "user_id": str((session.get("user") or {}).get("id") or ""),
            "chatgpt_account_id": str((session.get("account") or {}).get("id") or ""),
            "device_snapshot": device_snapshot if isinstance(device_snapshot, dict) else None,
        }
        if replay_marker is not None:
            private_session["_registration_replay"] = replay_marker
        if not persist_session:
            result["_protocol_session"] = private_session

    if result["ok"] and actual_id and persist_session:
        try:
            saved = protocol_sessions.save_session(actual_id, email, private_session)
            result["session_cache_status"] = "saved" if saved is not False else "unavailable"
            if replay:
                device_profiles.remember_session(actual_id, email, {
                    "device_id": str(payload.get("device_id") or device_id),
                    "browser_profile": private_session["browser_profile"],
                }, origin="refresh_at_rust")
            else:
                from core.kernels.rust.sentinel_rs.profile_routing import record_rust_refresh_profile

                record_rust_refresh_profile(
                    slot=rust_slot,
                    actual_id=actual_id,
                    email=email,
                    persist_session=persist_session,
                    device_id=str(payload.get("device_id") or device_id),
                    browser_profile=private_session["browser_profile"],
                )
        except Exception:
            result["session_cache_status"] = "unavailable"
            logger.warning("Rust 刷新：AT 已取得，私有会话缓存未保存")

    if callable(on_authenticated):
        return on_authenticated(result, None)
    return result
