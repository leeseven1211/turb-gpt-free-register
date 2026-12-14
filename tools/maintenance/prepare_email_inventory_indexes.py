#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查或在线预建邮箱库存资格查询的 v2 表达式索引。"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
import sys
from pathlib import Path

from dotenv.main import DotEnv

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core.storage.maintenance.email_inventory_indexes import IndexPreparationError, _database_name, _connect, _validate_target, _migration_marker, _mark_v2, _session_lock, _session_unlock, _try_online_gate, _unlock_online_gate



def _bootstrap_values(source_root: Path) -> dict[str, str]:
    """按现有 bootstrap 规则读配置，工具不写入任何配置文件。"""
    configured = str(os.getenv("TURB_BOOTSTRAP_ENV_FILE") or "").strip()
    if configured:
        path = Path(configured).expanduser()
        if not path.is_absolute():
            raise IndexPreparationError("bootstrap_env_file_absolute_required")
        path = path.resolve()
    else:
        path = (source_root / ".env").resolve()
    if not path.is_file():
        raise IndexPreparationError("bootstrap_env_file_missing")
    return {
        str(key): str(value)
        for key, value in DotEnv(
            dotenv_path=path,
            encoding="utf-8",
            interpolate=True,
            override=False,
        ).dict().items()
        if value is not None
    }


@contextmanager
def _target_environment(values: dict[str, str]):
    keys = ("DATABASE_URL", "TURB_ALLOW_PRODUCTION_DB", "TURB_DB_SCHEMA", "PYTHON_DOTENV_DISABLED")
    missing = object()
    previous = {key: os.environ.get(key, missing) for key in keys}
    effective = dict(values)
    for key in keys:
        if key == "PYTHON_DOTENV_DISABLED":
            value = "1"
        elif key in os.environ:
            # 与 load_env(override=False) 一致：显式进程值优先于 bootstrap 文件。
            value = os.environ[key]
            effective[key] = value
        else:
            value = values.get(key)
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = str(value)
    try:
        yield effective
    finally:
        for key, value in previous.items():
            if value is missing:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def run(source_root: Path | str, *, apply: bool = False) -> dict:
    root = Path(source_root).resolve()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    project_root = Path(__file__).resolve().parents[2]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    values = _bootstrap_values(root)
    with _target_environment(values) as effective_values:
        from core.storage.maintenance.email_inventory_indexes import prepare
        return prepare(effective_values, apply=apply)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=Path.cwd(), help="部署源码目录")
    parser.add_argument("--apply", action="store_true", help="在线逐个并发创建缺失索引并标记 v2")
    args = parser.parse_args(argv)
    try:
        result = run(args.source_root, apply=args.apply)
    except IndexPreparationError as exc:
        print(json.dumps({"ok": False, "error_code": exc.code}, ensure_ascii=False))
        return 1
    except Exception as exc:
        payload = {
            "ok": False,
            "error_code": str(getattr(exc, "code", "") or "index_prepare_" + type(exc).__name__.lower()),
        }
        index_name = getattr(exc, "index_name", None)
        if index_name:
            payload["index"] = str(index_name)
        print(json.dumps(payload, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
