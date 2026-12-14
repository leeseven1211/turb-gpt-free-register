#!/usr/bin/env python3
"""从账号旧字段补齐缺失设备资料；保留历史来源，不宣称原始注册快照。"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat

from dotenv import dotenv_values

try:
    from tools.migrations import backfill_account_device_profiles as shared
except ModuleNotFoundError:
    import backfill_account_device_profiles as shared

from core.storage.migrations.legacy_device_profiles import scan_manifest as _scan, validate_manifest_scope, apply_candidates
from core.storage.migrations.legacy_device_payload import source_time as _source_time, manifest_contract

_CONTRACT = manifest_contract()
_SOURCE, _POLICY, _KINDS = _CONTRACT["source"], _CONTRACT["policy"], set(_CONTRACT["kinds"])

Config = shared.Config
BackfillError = shared.BackfillError


def _read_manifest(path: Path) -> dict:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            status = os.fstat(handle.fileno())
            if not stat.S_ISREG(status.st_mode) or stat.S_IMODE(status.st_mode) & 0o077:
                raise BackfillError("manifest_permissions_invalid")
            manifest = json.load(handle)
    except (OSError, ValueError, UnicodeError):
        raise BackfillError("manifest_unreadable") from None
    if not isinstance(manifest, dict) or manifest.get("manifest_sha256") != shared._digest({
        key: value for key, value in manifest.items() if key != "manifest_sha256"
    }):
        raise BackfillError("manifest_digest_mismatch")
    if (
        type(manifest.get("version")) is not int or manifest["version"] != 1
        or manifest.get("source") != _SOURCE or manifest.get("policy_sha256") != _POLICY
        or not isinstance(manifest.get("candidates"), list)
    ):
        raise BackfillError("manifest_invalid")
    previous = 0
    for row in manifest["candidates"]:
        if (
            not isinstance(row, dict) or type(row.get("account_id")) is not int
            or not previous < row["account_id"] <= 9223372036854775807
            or row.get("source_kind") not in _KINDS
            or any(not shared._DIGEST.fullmatch(str(row.get(key) or "")) for key in (
                "email_sha256", "source_sha256", "payload_sha256"))
            or not isinstance(row.get("row_updated_at"), str)
            or row.get("data_updated_at") is not None and not isinstance(row["data_updated_at"], str)
        ):
            raise BackfillError("manifest_invalid")
        try:
            source_time, basis = _source_time(row["row_updated_at"], manifest["created_at"])
            if source_time != row["source_last_used_at"] or basis != row["time_basis"]:
                raise BackfillError("manifest_invalid")
        except (KeyError, BackfillError):
            raise BackfillError("manifest_invalid") from None
        previous = row["account_id"]
    return manifest


def run(config: Config, manifest_path: Path, receipt_path: Path, *, apply: bool = False) -> dict:
    """固定同源资料清单后补缺；不会修改旧字段、既有设备行或登录会话。"""
    manifest_path, receipt_path = Path(manifest_path), Path(receipt_path)
    if manifest_path.absolute() == receipt_path.absolute():
        raise BackfillError("private_paths_conflict")
    if not apply:
        scan = _scan(config)
        manifest = scan["manifest"]
        shared._private_new(manifest_path, manifest)
        result = {
            "mode": "dry_run", "completed": True, "source_count": scan["source_count"],
            "candidate_count": len(manifest["candidates"]), "candidate_sources": scan["candidate_sources"],
            "skipped": scan["skipped"], "manifest_sha256": manifest["manifest_sha256"],
        }
        shared._private_new(receipt_path, result)
        return result
    manifest = _read_manifest(manifest_path)
    cipher = shared._cipher(config)
    validate_manifest_scope(config, manifest)
    result = {
        "mode": "apply", "completed": False, "candidate_count": len(manifest["candidates"]),
        "manifest_sha256": manifest["manifest_sha256"], "results": {}, "items": [],
    }
    shared._private_new(receipt_path, result)
    counts = Counter()
    try:
        result["items"] = apply_candidates(config, manifest, cipher)
        counts.update(item["outcome"] for item in result["items"])
    except Exception as exc:
        result.update(completed=False, items=[], results={}, error_code=(
            str(exc) if isinstance(exc, BackfillError) else "database_apply_failed"))
        shared._receipt_replace(receipt_path, result)
        raise BackfillError(result["error_code"]) from None
    result.update(completed=True, results=dict(counts))
    shared._receipt_replace(receipt_path, result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path, help="实例配置目录")
    parser.add_argument("--source-instance", required=True, help="实例名称，本地和 Oracle 分开")
    parser.add_argument("--manifest", required=True, type=Path, help="固定清单私有新路径")
    parser.add_argument("--receipt", required=True, type=Path, help="本次回执私有新路径")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true", help="仅应用此前固定清单")
    modes.add_argument("--dry-run", action="store_true", help="默认：只读扫描")
    args = parser.parse_args()
    try:
        values = dotenv_values(args.source_root / ".env", interpolate=False)
        config = Config(
            str(values.get("DATABASE_URL") or ""), str(values.get("TURB_DB_SCHEMA") or "public"),
            str(values.get("TURB_CONFIG_ENCRYPTION_KEY") or ""), args.source_instance,
            str(values.get("TURB_ALLOW_PRODUCTION_DB") or "") == "1",
        )
        if not config.database_url:
            raise BackfillError("database_configuration_missing")
        result = run(config, args.manifest, args.receipt, apply=args.apply)
    except Exception as exc:
        print(json.dumps({"ok": False, "error_code": (
            str(exc) if isinstance(exc, BackfillError) else "legacy_backfill_failed")}, ensure_ascii=False))
        return 1
    print(json.dumps({key: value for key, value in result.items() if key != "items"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
