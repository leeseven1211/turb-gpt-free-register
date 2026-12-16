"""普通 Rust 登录的有限原生来源查询；不写入、补表或读取可变会话缓存。"""
from __future__ import annotations

import math

from psycopg.errors import UndefinedTable

from core.storage import postgres
from core.storage.accounts.device_snapshot_codec import DeviceSnapshotError, _decode, _device_tree
from core.storage.orm.device_snapshots import rust_source_rows

_PAGE_SIZE = 32
_SCAN_LIMIT = 128
_STRINGS = frozenset({
    "fingerprint_id", "browser_type", "browser_family", "country_code",
    "browser_version", "chrome_major", "chrome_full_version", "emulation", "impersonate",
    "user_agent", "accept_language", "sec_ch_ua", "sec_ch_ua_mobile", "sec_ch_ua_platform",
    "ua_full_version_list", "ua_arch", "ua_bitness", "ua_model", "ua_platform_version",
    "lang", "locale", "lang_full", "platform", "vendor", "timezone",
})
_INTEGERS = frozenset({
    "hardware_concurrency", "device_memory", "max_touch_points",
    "screen_width", "screen_height", "viewport_w", "viewport_h",
})
_BOOLEANS = frozenset({"is_mobile", "has_touch"})
_METADATA = (
    "device_id", "capture_kind", "operation", "profile_driver", "profile_source",
    "captured_at", "generator_version", "emulation",
)


def _fingerprint(raw: dict) -> dict:
    """仅保留原生 DeviceFingerprint 已知的标量字段及实际类型。"""
    result = {}
    for name, value in _device_tree(raw).items():
        if ((name in _STRINGS and isinstance(value, str))
                or (name in _INTEGERS and type(value) is int)
                or (name in _BOOLEANS and type(value) is bool)
                or (name == "device_pixel_ratio" and type(value) in (int, float)
                    and math.isfinite(value))):
            result[name] = value
    return result


def _source(row: dict, account_id: int, email: str, device_id: str) -> dict | None:
    snapshot = _decode(row, account_id, email)
    if (snapshot is None or snapshot.get("device_id") != device_id
            or snapshot.get("profile_driver") != "sentinel_rs"
            or snapshot.get("profile_source") != "runtime"
            or snapshot.get("operation") == "legacy_import"
            or not isinstance(snapshot.get("raw_payload"), dict)):
        return None
    if any(snapshot.get(name) is not None and not isinstance(snapshot[name], str) for name in _METADATA):
        return None
    return {
        **{name: snapshot.get(name) for name in _METADATA},
        "id": int(row["id"]), "digest": row["snapshot_digest"],
        "raw_payload": _fingerprint(snapshot["raw_payload"]),
    }


def _sources(connection, account_id: int, email: str, device_id: str, limit: int) -> list[dict]:
    result = []
    # 注册证据只有一份；不能被后续操作的漂移行挤出读取窗口。
    for row in rust_source_rows(connection, account_id, email, kind="registration", limit=1):
        source = _source(row, account_id, email, device_id)
        if source is not None:
            result.append(source)
    before_id = None
    for _ in range(_SCAN_LIMIT // _PAGE_SIZE):
        rows = rust_source_rows(connection, account_id, email, kind="operation",
                                before_id=before_id, limit=_PAGE_SIZE)
        for row in rows:
            source = _source(row, account_id, email, device_id)
            if source is not None:
                result.append(source)
        if len(result) >= limit or len(rows) < _PAGE_SIZE:
            return sorted(result, key=lambda item: item["id"], reverse=True)[:limit]
        before_id = rows[-1]["id"]
    # 额外只探测一行判断是否仍有历史，绝不静默把扫描截断说成来源不存在。
    if rust_source_rows(connection, account_id, email, kind="operation", before_id=before_id, limit=1):
        raise DeviceSnapshotError("rust_profile_sources_scan_limit")
    return sorted(result, key=lambda item: item["id"], reverse=True)[:limit]


def list_rust_profile_sources(
    account_id: int, email: str, device_id: str, *, limit: int = 8,
) -> list[dict]:
    """返回当前绑定下的原生候选；最多 32 条，操作扫描上限 128 条。

    注册单独读取；操作按 ID 降序分批解密、核验绑定和 DID。尚未凑满候选且
    仍有未扫描操作时明确报 scan_limit，不声称已穷尽来源。完整 FP 由内核验证。
    """
    email = str(email or "").strip().lower()
    device_id = str(device_id or "").strip()
    if type(account_id) is not int or account_id <= 0 or not email or not device_id:
        return []
    try:
        bounded_limit = min(max(int(limit), 1), 32)
    except (TypeError, ValueError, OverflowError):
        raise DeviceSnapshotError("rust_profile_sources_invalid_limit") from None
    try:
        with postgres.connect() as connection:
            return _sources(connection, account_id, email, device_id, bounded_limit)
    except UndefinedTable as exc:
        # 事务已退出，只识别本查询的缺表；不进行探测、初始化或修复。
        detail = exc.diag.message_primary or ""
        if any(f'"{postgres.schema_name()}.{name}"' in detail
               for name in ("account_device_snapshots", "registered_accounts")):
            return []
        raise
