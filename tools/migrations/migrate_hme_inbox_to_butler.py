#!/usr/bin/env python3
"""默认只读预览 HME 固定路由迁移；显式 --apply 才写入，按回执可回滚。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="执行已明确授权的路由写入；默认只读")
    parser.add_argument("--receipt", type=Path, help="执行时必填：保存原路由映射；不会输出邮箱或密钥")
    parser.add_argument("--rollback", type=Path, help="按给定回执回滚；仍须 --apply")
    parser.add_argument("--include-unpinned-parents", action="store_true", help="同时固定尚无 inbox_profile_id 的 HME 母资源；保留已有其他收件配置")
    args = parser.parse_args(argv)
    if args.apply and not args.rollback and not args.receipt:
        parser.error("迁移执行必须指定 --receipt，以便恢复原固定路由")
    from config import email as cfg
    from core.storage import records as record_store
    from core.storage.email.inbox_cutover import rollback_cutover
    from core.storage.migrations.hme_inbox_cutover import execute

    if args.rollback:
        receipt = json.loads(args.rollback.read_text(encoding="utf-8"))
        if not args.apply:
            print(json.dumps({"dry_run": True, "rollback_allocations": receipt["allocation_count"], "rollback_parents": receipt["parent_count"]}))
            return 0
        record_store.init()
        print(json.dumps(rollback_cutover(receipt), ensure_ascii=False))
        return 0
    base = str(cfg.EMAIL_BUTLER_API_BASE or "").strip().rstrip("/")
    mailbox = str(cfg.ICLOUD_HME_FORWARD_IMAP_EMAIL or "").strip().lower()
    key = str(cfg.EMAIL_BUTLER_API_KEY or "").strip()
    if not key:
        parser.error("EMAIL_BUTLER_API_KEY 未配置")
    identity = hashlib.sha256(f"butler:{base}:{mailbox}".encode()).hexdigest()
    version = hashlib.sha256(f"{identity}:{key}".encode()).hexdigest()
    reference = f"EMAIL_DERIVATION_BUTLER_SECRET_{version[:20].upper()}"
    def save_secret():
        # 凭据只进入 .env；即使事务失败也保留此版本，不覆盖旧凭据。
        from core.email.derivation import _save_profile_secret
        _save_profile_secret(reference, key)

    def save_receipt(receipt):
        target = args.receipt.expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(receipt, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())

    plan = execute(apply=args.apply, api_base=base, mailbox_email=mailbox,
                   credential_ref=reference, include_unpinned_parents=args.include_unpinned_parents,
                   save_secret=save_secret, save_receipt=save_receipt)
    print(json.dumps({"dry_run": not args.apply, "allocation_count": plan["allocation_count"], "parent_count": plan["parent_count"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
