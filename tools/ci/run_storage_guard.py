"""使用可信提交的检查器执行零命中验证，不导出或接受历史基线。"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

PREFIX = "tools/ci/storage_access/"
ENTRY = "tools/ci/check_storage_access.py"


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True).stdout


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
