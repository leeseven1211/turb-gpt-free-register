#!/usr/bin/env python3
"""从私有协议会话补齐缺失设备画像；默认只读，不恢复 Cookie 或修改已有画像。"""
from __future__ import annotations
from datetime import datetime

import argparse
from collections import Counter
import json
import os
import re
from pathlib import Path
import stat
import sys
import tempfile

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.storage.migrations.session_device_profiles import scan_manifest as _scan, validate_manifest_scope, apply_candidates
from core.storage.migrations.device_support import BackfillError, Config, manifest_digest as _digest, utc_timestamp as _utc, migration_cipher as _cipher, manifest_contract
_CONTRACT = manifest_contract()
_SOURCE = _CONTRACT["source"]
_DIGEST = re.compile(_CONTRACT["digest_pattern"])
_REQUIRED_PROFILE_FIELDS = frozenset(_CONTRACT["required_profile_fields"])



# 与 core.accounts.password_setup.session._REQUIRED_PROFILE_FIELDS 一致。
# 运维工具不导入业务启动模块，避免读取时触发配置、schema 或后台任务初始化。


def _private_new(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        raise BackfillError("private_output_exists") from None
    except OSError:
        raise BackfillError("private_output_unavailable") from None
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        os.fchmod(handle.fileno(), 0o600)
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def _receipt_replace(path: Path, value: dict) -> None:
    fd, temporary = tempfile.mkstemp(prefix=".device-profile-receipt-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            os.fchmod(handle.fileno(), 0o600)
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _read_manifest(path: Path) -> dict:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            mode = os.fstat(handle.fileno())
            if not stat.S_ISREG(mode.st_mode) or stat.S_IMODE(mode.st_mode) & 0o077:
                raise BackfillError("manifest_permissions_invalid")
            value = json.load(handle)
    except (OSError, ValueError, UnicodeError):
        raise BackfillError("manifest_unreadable") from None
    if not isinstance(value, dict) or value.get("manifest_sha256") != _digest({
        key: item for key, item in value.items() if key != "manifest_sha256"
    }):
        raise BackfillError("manifest_digest_mismatch")
    if value.get("version") != 1 or value.get("source") != _SOURCE or not isinstance(value.get("candidates"), list):
        raise BackfillError("manifest_invalid")
    previous_id = 0
    for row in value["candidates"]:
        if (
            not isinstance(row, dict) or type(row.get("account_id")) is not int
            or not previous_id < row["account_id"] <= 9223372036854775807
            or not _DIGEST.fullmatch(str(row.get("email_sha256") or ""))
            or not _DIGEST.fullmatch(str(row.get("source_cipher_sha256") or ""))
        ):
            raise BackfillError("manifest_invalid")
        try:
            source_time = datetime.fromisoformat(row["source_updated_at"])
            if _utc(source_time) != row["source_updated_at"]:
                raise ValueError()
        except (KeyError, TypeError, ValueError, BackfillError):
            raise BackfillError("manifest_invalid") from None
        previous_id = row["account_id"]
    return value


def run(config: Config, manifest_path: Path, receipt_path: Path, *, apply: bool = False) -> dict:
    """执行只读预览或固定名单补缺；不调用带隐式建表行为的业务存储 API。"""
    manifest_path, receipt_path = Path(manifest_path), Path(receipt_path)
    if manifest_path.absolute() == receipt_path.absolute():
        raise BackfillError("private_paths_conflict")
    if not apply:
        scan = _scan(config)
        manifest = scan["manifest"]
        _private_new(manifest_path, manifest)
        result = {
            "mode": "dry_run", "completed": True, "source_count": scan["source_count"],
            "candidate_count": len(manifest["candidates"]), "skipped": scan["skipped"],
            "manifest_sha256": manifest["manifest_sha256"],
        }
        _private_new(receipt_path, result)
        return result
    manifest = _read_manifest(manifest_path)
    cipher = _cipher(config)
    validate_manifest_scope(config, manifest)
    result = {
        "mode": "apply", "completed": False, "candidate_count": len(manifest["candidates"]),
        "manifest_sha256": manifest["manifest_sha256"], "results": {}, "items": [],
    }
    _private_new(receipt_path, result)
    counts = Counter()
    try:
        result["items"] = apply_candidates(config, manifest, cipher)
        counts.update(item["outcome"] for item in result["items"])
    except Exception as exc:
        result.update(items=[], results={}, error_code=(
            str(exc) if isinstance(exc, BackfillError) else "database_apply_failed"
        ))
        _receipt_replace(receipt_path, result)
        raise BackfillError(result["error_code"]) from None
    result.update(completed=True, results=dict(counts))
    _receipt_replace(receipt_path, result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="实例配置目录")
    parser.add_argument("--source-instance", required=True, help="本地与 Oracle 使用不同名称")
    parser.add_argument("--manifest", type=Path, required=True, help="固定候选清单私有路径")
    parser.add_argument("--receipt", type=Path, required=True, help="本次回执的新私有路径")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="仅应用既有固定清单")
    mode.add_argument("--dry-run", action="store_true", help="默认：只读扫描")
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
        print(json.dumps({
            "ok": False, "error_code": str(exc) if isinstance(exc, BackfillError) else "backfill_failed",
        }, ensure_ascii=False))
        return 1
    print(json.dumps({key: value for key, value in result.items() if key != "items"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
