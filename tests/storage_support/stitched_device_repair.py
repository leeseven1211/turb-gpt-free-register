"""隔离库缝合设备画像修复测试专用造数与原生读写核验夹具。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json

from core.kernels.protocol.protocol_oss_2.upstream.fingerprint import generate_fingerprint
from core.storage import postgres
from core.storage.accounts import device_profiles, protocol_sessions
from tests.storage_support import account_record_access, team_registration_records
from tests.storage_support.isolation import require_isolated

STAMP_OLD = datetime(2026, 11, 27, 17, 45, 5, tzinfo=timezone.utc)
STAMP_USED = datetime(2026, 11, 26, 4, 19, 10, tzinfo=timezone.utc)


def _stitched_bp(*, chrome_major_shell: str = "146") -> dict:
    raw = generate_fingerprint(browser_type="chrome")
    raw["impersonate"] = "chrome152"
    raw["timezone"] = "Asia/Kolkata"
    raw["lang"] = "en-IN"
    raw["lang_full"] = "en-IN,en-US;q=0.9,en;q=0.8"
    raw["languages"] = ["en-IN", "en-US", "en"]
    return {
        "device_os": "macOS", "browser_os": "macOS", "user_agent_data_platform": "macOS",
        "chrome_major": chrome_major_shell, "chrome_full_version": f"{chrome_major_shell}.0.0.0",
        "locale_profile": "jp", "timezone_iana": "Asia/Tokyo", "timezone_offset_minutes": 540,
        "timezone_name": "Japan Standard Time", "navigator_language": "en-IN",
        "navigator_languages": ["ja-JP"], "accept_language": raw["lang_full"],
        "send_client_hints": True, "safari_version": "", "safari_webkit_version": "537.36",
        "screen_avail_width": 2056, "screen_avail_height": 1304,
        "outer_width": 2056, "outer_height": 1304,
        "viewport_width": 2056, "viewport_height": 1217,
        "color_depth": 24, "js_heap_size_limit": 4294967296,
        "webgl_vendor": "Google Inc. (Apple)",
        "webgl_renderer": "ANGLE (Apple, ANGLE Metal Renderer: Apple M2 Max, Unspecified Version)",
        **raw,
    }


def _clean_mac_bp() -> dict:
    return {
        "device_os": "macOS", "browser_os": "macOS", "browser_family": "chrome",
        "user_agent_data_platform": "macOS", "navigator_platform": "MacIntel",
        "navigator_vendor": "Google Inc.", "chrome_major": "146", "chrome_full_version": "146.0.0.0",
        "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        "send_client_hints": True, "sec_ch_ua": '"Google Chrome";v="146", "Chromium";v="146", "Not)A;Brand";v="24"',
        "sec_ch_ua_platform": '"macOS"', "sec_ch_ua_platform_version": '"15.7.0"',
        "sec_ch_ua_arch": '"arm"', "sec_ch_ua_bitness": '"64"', "sec_ch_ua_mobile": "?0",
        "screen_width": 1512, "screen_height": 982, "device_pixel_ratio": 2.0,
        "hardware_concurrency": 8, "device_memory": 8, "js_heap_size_limit": 4294967296,
        "navigator_language": "en-US", "navigator_languages": ["en-US", "en"],
        "accept_language": "en-US,en;q=0.9", "impersonate": "chrome146",
    }


def _enc(cipher, payload: dict) -> str:
    return cipher.encrypt(json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")).decode("ascii")


def prepare_stitched_fixture(cipher) -> dict[str, int]:
    """创建 5 类代表性账号与关联会话，供缝合画像修复测试使用。"""
    require_isolated()
    account_record_access.initialize_record_schema()
    device_profiles.init()
    protocol_sessions.init()

    now = datetime.now(timezone.utc)
    specs = [
        ("stitched1@example.test", False, "legacy_extra_json", _stitched_bp(), "expired_bad_sess"),
        ("stitched2@example.test", False, "legacy_extra_json", _stitched_bp(), "active_bad_sess"),
        ("stitched3@example.test", True, "legacy_extra_json", _stitched_bp(), None),
        ("cleanmac@example.test", False, "legacy_extra_json", _clean_mac_bp(), None),
        ("cleanbackfill@example.test", False, "session_backfill", _clean_mac_bp(), "active_clean_sess"),
    ]
    ids: dict[str, int] = {}
    with postgres.connect() as conn:
        for idx, (email, archived, source, bp, sess_kind) in enumerate(specs, start=1):
            aid = int(team_registration_records.create_account({"email": email, "archived": archived}))
            ids[email.split("@", 1)[0]] = aid
            env = {
                "version": 1, "account_id": aid, "email": email, "updated_at": STAMP_USED.isoformat(),
                "payload": {"device_id": f"did-{idx}", "browser_profile": bp, "impersonate": bp.get("impersonate")},
                "provenance": {"source_kind": source, "observed_at": STAMP_OLD.isoformat()},
            }
            conn.execute(
                f"INSERT INTO {postgres.qualified('account_device_profiles')} "
                "(account_id, normalized_email, encrypted_payload, source, last_used_at, updated_at) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (aid, email, _enc(cipher, env), source, STAMP_USED, STAMP_OLD),
            )
            if sess_kind:
                exp = (now - timedelta(hours=2)) if sess_kind == "expired_bad_sess" else (now + timedelta(days=1))
                s_bp = {**_clean_mac_bp(), "sec_ch_ua_platform": '"Windows"'} if "bad" in sess_kind else _clean_mac_bp()
                s_env = {"version": 1, "account_id": aid, "email": email, "expires_at": exp.isoformat(),
                         "payload": {"device_id": f"did-{idx}", "browser_profile": s_bp}}
                conn.execute(
                    f"INSERT INTO {postgres.qualified('account_protocol_sessions')} "
                    "(account_id, normalized_email, encrypted_payload, expires_at, updated_at) VALUES (%s, %s, %s, %s, %s)",
                    (aid, email, _enc(cipher, s_env), exp, now),
                )
    return ids


def read_profile_state(account_id: int, cipher) -> dict | None:
    require_isolated()
    with postgres.connect() as conn:
        prof = conn.execute(
            f"SELECT account_id, normalized_email, encrypted_payload, source, last_used_at, updated_at "
            f"FROM {postgres.qualified('account_device_profiles')} WHERE account_id = %s",
            (account_id,),
        ).fetchone()
        has_sess = bool(conn.execute(
            f"SELECT 1 FROM {postgres.qualified('account_protocol_sessions')} WHERE account_id = %s",
            (account_id,),
        ).fetchone())
    if prof is None:
        return None
    env = json.loads(cipher.decrypt(prof[2].encode("ascii")).decode("utf-8"))
    return {
        "account_id": prof[0], "normalized_email": prof[1], "raw_ciphertext": prof[2],
        "source": prof[3], "last_used_at": prof[4], "updated_at": prof[5],
        "envelope": env, "has_session": has_sess,
    }


def mutate_email(account_id: int, new_email: str) -> None:
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('registered_accounts')} SET email = %s WHERE id = %s", (new_email, account_id))


def mutate_profile_cipher(account_id: int, new_ciphertext: str) -> None:
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('account_device_profiles')} SET encrypted_payload = %s WHERE account_id = %s", (new_ciphertext, account_id))
