#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一任务中心迁移工具。

默认只报告；--apply 才会创建新表并幂等回填。旧表始终保留，回滚只需让 WebUI
重新读取旧接口，不需要反向改写或删除任何表。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.env_loader import ensure_loaded  # noqa: E402
from core.storage.migrations.unified_task_center import legacy_report
from core.storage import postgres as postgres_store  # noqa: E402
from core.storage.operations import projection as operation_projection  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="幂等迁移注册与账号任务到统一任务中心")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="创建新表并回填")
    mode.add_argument("--verify", action="store_true", help="只验证已回填数据")
    parser.add_argument("--json", action="store_true", help="只输出 JSON")
    args = parser.parse_args()

    ensure_loaded()
    postgres_store.require_ready()
    if args.apply:
        migrated = operation_projection.reconcile_all()
        result = {"mode": "apply", "migrated": migrated, "verification": operation_projection.verify()}
    elif args.verify:
        result = {"mode": "verify", "verification": operation_projection.verify()}
    else:
        result = legacy_report()
    print(json.dumps(result, ensure_ascii=False, indent=None if args.json else 2, default=str))
    verification = result.get("verification")
    return 0 if not verification or verification.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
