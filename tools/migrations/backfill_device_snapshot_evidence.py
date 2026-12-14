#!/usr/bin/env python3
"""Import provable legacy device fields as partial operation evidence.

Default dry-run is read-only. This tool never constructs registration evidence,
changes a latest profile, fills historical versions from current code, or sets
the process production authorization environment variable.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import dotenv_values

from tools.migrations import backfill_account_device_profiles as shared

from core.storage.migrations.snapshot_evidence import scan
from core.storage.migrations.snapshot_payload import _decode_source

Config = shared.Config
BackfillError = shared.BackfillError


def run(config: Config, receipt_path: Path, *, apply=False, batch_size=200) -> dict:
    """执行隔离的数据层迁移，并持续写入私有回执。"""
    receipt_path = Path(receipt_path)
    return scan(config, apply=apply, batch_size=batch_size,
                new_receipt=lambda value: shared._private_new(receipt_path, value),
                update_receipt=lambda value: shared._receipt_replace(receipt_path, value))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path, help="已授权实例配置目录")
    parser.add_argument("--source-instance", required=True, help="实例名称；本地与 Oracle 分开")
    parser.add_argument("--receipt", required=True, type=Path, help="安全覆盖报告的新文件路径")
    parser.add_argument("--batch-size", type=int, default=200)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true")
    modes.add_argument("--dry-run", action="store_true", help="默认：严格只读")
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
        result = run(config, args.receipt, apply=args.apply, batch_size=args.batch_size)
    except Exception as exc:
        print(json.dumps({"ok": False, "error_code": (
            str(exc) if isinstance(exc, BackfillError) else "evidence_backfill_failed")}))
        return 1
    print(json.dumps({key: value for key, value in result.items() if key != "items"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
