#!/usr/bin/env python3
"""统一协议刷新上线后，预览或退役三个旧版本配置；默认只读。"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import uuid

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

RETIRED_KEYS = frozenset({
    "OPENAI_PROTOCOL_VERSION", "ACCOUNT_TOKEN_REFRESH_DRIVER", "ACCOUNT_AUTH_V2_ENABLED",
})


def strip_retired_assignments(payload: bytes) -> tuple[bytes, list[str]]:
    """按 dotenv 完整绑定删除指定赋值；其他字节与换行保持原样。"""
    from dotenv.parser import parse_stream

    text = payload.decode("utf-8")
    retained, removed = [], set()
    for binding in parse_stream(io.StringIO(text)):
        if binding.error:
            raise ValueError("bootstrap_parse_failed")
        if binding.key in RETIRED_KEYS:
            removed.add(binding.key)
        else:
            retained.append(binding.original.string)
    return "".join(retained).encode("utf-8"), sorted(removed)


def _write_private(path: Path, payload: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def retire(*, apply: bool = False, expected_revision: int | None = None) -> dict:
    """只编排配置领域命令；不接收 SQL、连接、账号或任务写入能力。"""
    from config.env_loader import env_file_lock, env_path
    from core.storage import runtime_config as store

    with env_file_lock() if apply else nullcontext():
        path = env_path()
        before = path.read_bytes() if path.exists() else b""
        after, file_keys = strip_retired_assignments(before)
        values, revision = store.read_snapshot(keys=sorted(RETIRED_KEYS))
        if values is None:
            return {"ok": False, "applied": False, "reason": "configuration_not_active"}
        report = {"ok": True, "applied": False, "revision": revision,
                  "database_keys": sorted(values), "bootstrap_keys": file_keys,
                  "bootstrap_sha256": hashlib.sha256(before).hexdigest()}
        if expected_revision is not None and expected_revision != revision:
            return {**report, "ok": False, "reason": "revision_conflict"}
        if not apply:
            return report
        if expected_revision is None:
            return {**report, "ok": False, "reason": "expected_revision_required"}
        # 备份先于数据库操作。写失败不退役；CAS 失败保留备份供核查。
        backup = None
        if file_keys:
            backup = path.with_name(path.name + ".before-refresh-retirement-" + uuid.uuid4().hex)
            _write_private(backup, before)
        result = store.retire_refresh_protocol_config(
            expected_revision=revision, expected_values=values,
        )
        if file_keys:
            temporary = path.with_name(path.name + ".retire-" + uuid.uuid4().hex)
            try:
                if path.read_bytes() != before:
                    return {**report, "ok": False, "applied": True, "database": result,
                            "reason": "bootstrap_changed_after_database_retirement"}
                _write_private(temporary, after)
                temporary.replace(path)
            except OSError:
                try:
                    temporary.unlink()
                except OSError:
                    pass
                return {**report, "ok": False, "applied": True, "database": result,
                        "reason": "bootstrap_cleanup_failed"}
        return {**report, "applied": True, "database": result,
                "bootstrap_cleaned": bool(file_keys), "backup_created": backup is not None}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="仅在本地新版上线并排空旧任务后执行")
    parser.add_argument("--expected-revision", type=int)
    arguments = parser.parse_args(argv)
    try:
        report = retire(apply=arguments.apply, expected_revision=arguments.expected_revision)
    except Exception as error:
        report = {"ok": False, "reason": getattr(error, "code", type(error).__name__)}
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
