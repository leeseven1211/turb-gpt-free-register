#!/usr/bin/env python3
"""只读预览、显式创建或核验诊断修订与维护清单的 v6 表。"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.env_loader import ensure_loaded
from core.storage.migrations.operation_diagnostic_revisions import migrate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true")
    group.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    ensure_loaded()
    result = migrate("apply" if args.apply else "verify" if args.verify else "preview")
    print(json.dumps(result, ensure_ascii=False))
    return 2 if args.verify and not result["ready"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
