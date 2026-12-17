#!/usr/bin/env python3
"""修复历史 protocol_oss_2 缝合设备画像，并清除关联的未过期坏会话；支持 0600 备份与无损回滚。"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import stat
import sys

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from tools.migrations import backfill_account_device_profiles as shared
except ModuleNotFoundError:
    import backfill_account_device_profiles as shared

from core.storage.migrations.repair_stitched_device_payload import manifest_contract
from core.storage.migrations.repair_stitched_device_profiles import (
    apply_candidates,
    export_backup,
    rollback_backup,
    scan_manifest as _scan,
    validate_manifest_scope,
)

_CONTRACT = manifest_contract()
_SOURCE, _POLICY = _CONTRACT["source"], _CONTRACT["policy"]
Config = shared.Config
BackfillError = shared.BackfillError


def _read_private_json(path: Path, *, label: str) -> dict:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            status = os.fstat(handle.fileno())
            if not stat.S_ISREG(status.st_mode) or stat.S_IMODE(status.st_mode) & 0o077:
                raise BackfillError(f"{label}_permissions_invalid")
            data = json.load(handle)
    except BackfillError:
        raise
    except (OSError, ValueError, UnicodeError):
        raise BackfillError(f"{label}_unreadable") from None
    digest_key = f"{label}_sha256"
    if not isinstance(data, dict) or data.get(digest_key) != shared._digest({
        k: v for k, v in data.items() if k != digest_key
    }):
        raise BackfillError(f"{label}_digest_mismatch")
    return data


def _read_manifest(path: Path) -> dict:
    manifest = _read_private_json(path, label="manifest")
    if (
        type(manifest.get("version")) is not int or manifest["version"] != 1
        or manifest.get("source") != _SOURCE or manifest.get("policy_sha256") != _POLICY
        or not isinstance(manifest.get("candidates"), list)
    ):
        raise BackfillError("manifest_invalid")
    prev = 0
    for row in manifest["candidates"]:
        if (
            not isinstance(row, dict) or type(row.get("account_id")) is not int
            or not prev < row["account_id"] <= 9223372036854775807
            or any(not shared._DIGEST.fullmatch(str(row.get(k) or "")) for k in (
                "email_sha256", "before_cipher_sha256", "before_payload_sha256", "after_payload_sha256"))
        ):
            raise BackfillError("manifest_invalid")
        prev = row["account_id"]
    return manifest


def _read_backup(path: Path) -> dict:
    backup = _read_private_json(path, label="backup")
    if (
        type(backup.get("version")) is not int or backup["version"] != 1
        or backup.get("source") != _SOURCE or not isinstance(backup.get("items"), list)
    ):
        raise BackfillError("backup_invalid")
    prev = 0
    for item in backup["items"]:
        if (
            not isinstance(item, dict) or type(item.get("account_id")) is not int
            or not prev < item["account_id"] <= 9223372036854775807
            or any(not shared._DIGEST.fullmatch(str(item.get(k) or "")) for k in ("email_sha256", "before_cipher_sha256"))
            or not isinstance(item.get("before_encrypted_payload"), str)
            or not isinstance(item.get("before_updated_at"), str)
        ):
            raise BackfillError("backup_invalid")
        prev = item["account_id"]
    return backup


def _check_distinct_paths(*paths: Path | None) -> None:
    resolved = [Path(p).absolute() for p in paths if p is not None]
    if len(resolved) != len(set(resolved)):
        raise BackfillError("private_paths_conflict")


def run(
    config: Config,
    manifest_path: Path | None,
    receipt_path: Path,
    *,
    backup_path: Path | None = None,
    apply: bool = False,
    rollback: bool = False,
) -> dict:
    """执行只读扫描、先备份后原子修复，或按私有备份回滚。"""
    if apply and rollback:
        raise BackfillError("conflicting_modes")
    receipt_path = Path(receipt_path)
    manifest_path = Path(manifest_path) if manifest_path is not None else None
    backup_path = Path(backup_path) if backup_path is not None else None
    _check_distinct_paths(manifest_path, receipt_path, backup_path)

    if rollback:
        if backup_path is None:
            raise BackfillError("backup_path_required")
        backup = _read_backup(backup_path)
        result = {"mode": "rollback", "completed": False, "backup_sha256": backup["backup_sha256"],
                  "results": {}, "sessions_restored": 0, "items": []}
        shared._private_new(receipt_path, result)
        try:
            items = rollback_backup(config, backup)
            counts = Counter(item["outcome"] for item in items)
            restored_sessions = sum(1 for item in items if item.get("session_restored"))
        except Exception as exc:
            result.update(completed=False, items=[], results={}, error_code=(
                str(exc) if isinstance(exc, BackfillError) else "database_rollback_failed"))
            shared._receipt_replace(receipt_path, result)
            raise BackfillError(result["error_code"]) from None
        result.update(completed=True, items=items, results=dict(counts), sessions_restored=restored_sessions)
        shared._receipt_replace(receipt_path, result)
        return result

    if manifest_path is None:
        raise BackfillError("manifest_path_required")
    if not apply:
        scan = _scan(config)
        manifest = scan["manifest"]
        shared._private_new(manifest_path, manifest)
        result = {
            "mode": "dry_run", "completed": True, "total_profiles": scan["total_profiles"],
            "candidate_count": scan["candidate_count"], "candidate_unarchived": scan["candidate_unarchived"],
            "candidate_archived": scan["candidate_archived"],
            "unexpired_bad_session_count": scan["unexpired_bad_session_count"],
            "skipped": scan["skipped"], "manifest_sha256": manifest["manifest_sha256"],
        }
        shared._private_new(receipt_path, result)
        return result

    if backup_path is None:
        raise BackfillError("backup_path_required")
    manifest = _read_manifest(manifest_path)
    cipher = shared._cipher(config)
    validate_manifest_scope(config, manifest)
    backup = export_backup(config, manifest)
    shared._private_new(backup_path, backup)
    result = {
        "mode": "apply", "completed": False, "candidate_count": len(manifest["candidates"]),
        "manifest_sha256": manifest["manifest_sha256"], "backup_sha256": backup["backup_sha256"],
        "results": {}, "sessions_invalidated": 0, "items": [],
    }
    shared._private_new(receipt_path, result)
    try:
        items = apply_candidates(config, manifest, cipher)
        after_map = {it["account_id"]: it["after_cipher_sha256"] for it in items if it.get("after_cipher_sha256")}
        for bitem in backup["items"]:
            if bitem["account_id"] in after_map:
                bitem["after_cipher_sha256"] = after_map[bitem["account_id"]]
        backup["backup_sha256"] = shared._digest({k: v for k, v in backup.items() if k != "backup_sha256"})
        shared._receipt_replace(backup_path, backup)
        counts = Counter(item["outcome"] for item in items)
        invalidated = sum(1 for item in items if item.get("session_invalidated"))
    except Exception as exc:
        result.update(completed=False, items=[], results={}, error_code=(
            str(exc) if isinstance(exc, BackfillError) else "database_apply_failed"))
        shared._receipt_replace(receipt_path, result)
        raise BackfillError(result["error_code"]) from None
    result.update(completed=True, items=items, results=dict(counts),
                  sessions_invalidated=invalidated, backup_sha256=backup["backup_sha256"])
    shared._receipt_replace(receipt_path, result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path, help="实例配置目录")
    parser.add_argument("--source-instance", required=True, help="实例名称，本地和 Oracle 分开")
    parser.add_argument("--manifest", type=Path, help="固定清单私有路径")
    parser.add_argument("--backup", type=Path, help="0600 密文备份私有路径（apply/rollback 必填）")
    parser.add_argument("--receipt", required=True, type=Path, help="本次回执私有新路径")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true", help="先备份后执行修复")
    modes.add_argument("--rollback", action="store_true", help="按私有备份无损回滚")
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
        result = run(config, args.manifest, args.receipt, backup_path=args.backup,
                     apply=args.apply, rollback=args.rollback)
    except Exception as exc:
        print(json.dumps({"ok": False, "error_code": (
            str(exc) if isinstance(exc, BackfillError) else "stitched_repair_failed")}, ensure_ascii=False))
        return 1
    print(json.dumps({key: value for key, value in result.items() if key != "items"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
