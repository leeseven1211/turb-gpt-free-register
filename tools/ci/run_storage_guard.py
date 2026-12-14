"""使用可信提交的检查器执行零命中验证，不导出或接受历史基线。"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PREFIX = "tools/ci/storage_access/"
ENTRY = "tools/ci/check_storage_access.py"
REGISTRY = PREFIX + "special_sql_operations.json"
NEXT_REGISTRY = PREFIX + "next_registry.sha256"


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True).stdout


def install_reviewed_registry(root: Path, ref: str, paths: list[str], trusted: Path) -> None:
    """只接受可信基准预审的精确登记迁移，检查器仍使用可信旧版源码。"""
    existing = (trusted / REGISTRY).read_bytes()
    candidate = (root / REGISTRY).read_bytes()
    if candidate == existing:
        return
    if NEXT_REGISTRY not in paths:
        raise ValueError("登记变更缺少可信基准的独立预审")
    approval = git(root, "show", f"{ref}:{NEXT_REGISTRY}").decode("ascii")
    match = re.fullmatch(r"([0-9a-f]{64}) ([0-9a-f]{64})\n?", approval)
    if match is None or match.groups() != (
        hashlib.sha256(existing).hexdigest(), hashlib.sha256(candidate).hexdigest(),
    ):
        raise ValueError("登记变更与可信预审的前后摘要不一致")
    (trusted / REGISTRY).write_bytes(candidate)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--trusted-ref", required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        ref = git(root, "rev-parse", "--verify", args.trusted_ref + "^{commit}").decode().strip()
        paths = git(root, "ls-tree", "-r", "--name-only", ref).decode().splitlines()
        with tempfile.TemporaryDirectory(prefix="turb-storage-guard-") as temporary:
            trusted = Path(temporary)
            if ENTRY in paths:
                for name in paths:
                    if name != ENTRY and not (name.startswith(PREFIX) and (name.endswith(".py") or Path(name).name in {"public_api.json", "reviewed_api.json", "special_sql_operations.json"})):
                        continue
                    target = trusted / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(git(root, "show", f"{ref}:{name}"))
                install_reviewed_registry(root, ref, paths, trusted)
                entry = trusted / ENTRY
            else:
                # 首次引入也必须是当前完整工作区零命中，不生成宽限。
                entry = root / ENTRY
            return subprocess.run([sys.executable, "-I", "-B", str(entry), "--root", str(root), "--strict"], check=False).returncode
    except (subprocess.CalledProcessError, OSError, ValueError):
        print("受信任存储门禁不可用；禁止使用工作树代替可信提交", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
