#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 app_collections 里的 JSONB blob 迁移成 record_store 的行级表。

数据源是 PostgreSQL 的 `app_collections`（当前主存储），不是根目录那些兼容文件——
文件可能落后于库。迁移只接受 PostgreSQL 中的集合，缺失集合会明确失败。

用法：
    python tools/migrations/migrate_collections_to_tables.py --dry-run   # 只报告，不写
    python tools/migrations/migrate_collections_to_tables.py --apply     # 导入
    python tools/migrations/migrate_collections_to_tables.py --verify    # 逐条对账

id 会原样保留：现有 id 被 codex_accounts 的文件名和 account_action_tasks.account_id
引用，重排会打断这些引用。导入后用 sync_identity 把序列推到 max(id) 之后。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PROJECT_ROOT))

from core.storage.migrations.legacy_collections import load_collection_readonly, normalise, do_apply, do_verify, existing_count, check_connection
from core import db
from core.storage import postgres as postgres_store, records as record_store  # noqa: E402
from core.storage.records import ACCOUNTS, CODEX_CREDENTIALS, DOMAIN_POOL, GENERIC_API_POOL, ICLOUD_HIDE_POOL, JOBS, OUTLOOK_POOL

# collection 名 -> (目标表, 兼容文件)
MIGRATIONS = [
    ("注册成功的邮箱.json", ACCOUNTS, "注册成功的邮箱.json"),
    ("注册任务.json", JOBS, "注册任务.json"),
    ("用于注册的邮箱.json", OUTLOOK_POOL, "用于注册的邮箱.json"),
    ("用于注册的API邮箱.json", GENERIC_API_POOL, "用于注册的API邮箱.json"),
    ("用于注册的域名邮箱.json", DOMAIN_POOL, "用于注册的域名邮箱.json"),
    ("用于注册的iCloud隐藏邮箱.json", ICLOUD_HIDE_POOL, "用于注册的iCloud隐藏邮箱.json"),
]

# 写时派生、读时会重算的字段，不入库（见 db._decorate_account）


def load_source(collection: str, filename: str | None = None) -> tuple[list[dict], str]:
    """从 PostgreSQL 读取集合；不把根目录快照当作迁移源。"""
    found, payload = load_collection_readonly(collection)
    if not found:
        raise RuntimeError(f"缺少 PostgreSQL 集合: {collection}")
    if not isinstance(payload, list):
        raise RuntimeError(f"PostgreSQL 集合格式错误（应为数组）: {collection}")
    return payload, "app_collections"


def load_codex_source() -> tuple[list[dict], str]:
    """把旧 Codex collection + 导出状态投影成一行一凭证。"""
    found, payload = load_collection_readonly("codex_credentials")
    records = payload if found and isinstance(payload, dict) else {}
    origin = "app_collections" if records else "空"
    if not records:
        directory = _PROJECT_ROOT / "codex_accounts"
        for path in directory.glob("codex-*.json") if directory.exists() else ():
            try:
                records[path.name] = {
                    "content": json.loads(path.read_text(encoding="utf-8")),
                    "mtime": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
                }
            except (OSError, ValueError):
                continue
        if records:
            origin = "兼容文件"

    state_found, state_payload = load_collection_readonly("codex_导出状态.json")
    state = state_payload if state_found and isinstance(state_payload, dict) else {}
    if not state:
        state_path = _PROJECT_ROOT / "codex_导出状态.json"
        if state_path.exists():
            try:
                parsed = json.loads(state_path.read_text(encoding="utf-8"))
                state = parsed if isinstance(parsed, dict) else {}
            except (OSError, ValueError):
                state = {}

    rows = []
    for filename, record in records.items():
        wrapped = record if isinstance(record, dict) else {}
        content = wrapped.get("content") if isinstance(wrapped.get("content"), dict) else wrapped
        if not isinstance(content, dict):
            continue
        row = db._codex_payload(str(filename), content)
        mtime = wrapped.get("mtime")
        if mtime:
            row["mtime"] = str(mtime)
        row.update(dict(state.get(filename) or {}))
        rows.append(row)
    return rows, origin


def report(collection: str, spec, rows: list[dict], origin: str) -> None:
    existing = existing_count(spec.name)
    ids = [r.get("id") for r in rows if r.get("id") is not None]
    dupes = len(ids) - len(set(ids))
    no_id = sum(1 for r in rows if r.get("id") is None)
    print(f"  {collection:28s} -> {spec.name:24s} 源={origin:16s} "
          f"{len(rows):5d} 条 | 表中已有 {existing:5d} | 重复 id {dupes} | 缺 id {no_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description="app_collections blob -> record_store 行级表")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="只报告规模，不写库")
    mode.add_argument("--apply", action="store_true", help="导入（幂等，可重复执行）")
    mode.add_argument("--verify", action="store_true", help="逐条对账表与源 blob")
    args = parser.parse_args()

    if args.dry_run:
        # 纯连接检查；不创建 schema/table，和命令帮助里的“只报告，不写库”一致。
        check_connection()
    else:
        postgres_store.require_ready()
        record_store.init()
    print(f"schema = {postgres_store.schema_name()}\n")

    total_problems: list[str] = []
    for collection, spec, filename in MIGRATIONS:
        try:
            rows, origin = load_source(collection, filename)
        except RuntimeError as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2

        if args.dry_run:
            report(collection, spec, rows, origin)
            continue

        if args.apply:
            inserted, errors = do_apply(collection, spec, rows, origin)
            print(f"  {spec.name:24s} 新增 {inserted:5d} 条"
                  + (f"，{len(errors)} 条失败" if errors else ""))
            total_problems.extend(errors)
            continue

        problems = do_verify(collection, spec, rows, origin)
        status = "一致" if not problems else f"{len(problems)} 处不一致"
        print(f"  {spec.name:24s} 源 {len(rows):5d} 条 -> {status}")
        total_problems.extend(problems)

    codex_rows, codex_origin = load_codex_source()
    if args.dry_run:
        report("codex_credentials", CODEX_CREDENTIALS, codex_rows, codex_origin)
    elif args.apply:
        inserted, errors = do_apply(
            "codex_credentials", CODEX_CREDENTIALS, codex_rows, codex_origin
        )
        print(f"  {CODEX_CREDENTIALS.name:24s} 新增 {inserted:5d} 条"
              + (f"，{len(errors)} 条失败" if errors else ""))
        total_problems.extend(errors)
    else:
        problems = do_verify(
            "codex_credentials", CODEX_CREDENTIALS, codex_rows, codex_origin
        )
        status = "一致" if not problems else f"{len(problems)} 处不一致"
        print(f"  {CODEX_CREDENTIALS.name:24s} 源 {len(codex_rows):5d} 条 -> {status}")
        total_problems.extend(problems)

    if total_problems:
        print(f"\n发现 {len(total_problems)} 个问题：")
        for line in total_problems[:40]:
            print(f"  - {line}")
        if len(total_problems) > 40:
            print(f"  ... 另有 {len(total_problems) - 40} 条")
        return 1

    if not args.dry_run:
        print("\n全部通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
