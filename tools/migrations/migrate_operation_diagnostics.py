#!/usr/bin/env python3
"""预览、应用或核验统一任务 Run 的三个诊断列。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.env_loader import ensure_loaded
from core.storage.migrations.operation_diagnostics import _report, migrate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true", help="在一个事务中增加诊断列并登记版本")
    group.add_argument("--verify", action="store_true", help="只读核验列定义和版本标记")
    parser.add_argument("--json", action="store_true", help="紧凑 JSON 输出")
    args = parser.parse_args()
    ensure_loaded()
    mode = "apply" if args.apply else "verify" if args.verify else "preview"
    result = migrate(mode)
    print(json.dumps(result, ensure_ascii=False, indent=None if args.json else 2))
    return 2 if args.verify and not result["ready"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
