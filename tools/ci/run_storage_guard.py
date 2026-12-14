"""从受信任提交导出检查器；首次引入用可信旧源码重建命中上限。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PREFIX = "tools/ci/storage_access/"
ENTRY = "tools/ci/check_storage_access.py"


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True).stdout


def export(root: Path, ref: str, target: Path, names: list[str]):
    for name in names:
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(git(root, "show", f"{ref}:{name}"))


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
                # 即使基线清零并退役，已存在的受信任检查器仍须正常执行。
                export(root, ref, trusted, [name for name in paths if name == ENTRY or name.startswith(PREFIX)])
                command = [sys.executable, "-B", str(trusted / ENTRY), "--root", str(root)]
                if PREFIX + "baseline.json" in paths:
                    previous = trusted / PREFIX / "baseline.json"
                    command.extend(["--trusted-baseline", str(previous)])
                    if not (root / PREFIX / "baseline.json").exists():
                        command.append("--strict")
                else:
                    command.append("--strict")
            else:
                # 整批迁移已经清零时直接严格检查；没有任何历史宽限。
                if not (root / PREFIX / "baseline.json").exists():
                    return subprocess.run([sys.executable, "-B", str(root / ENTRY), "--root", str(root), "--strict"], check=False).returncode
                # 仅限初次引入：用新检查器扫描 Git 对象中的旧版源码，绝不取工作树作基准。
                sys.path.insert(0, str(root))
                from tools.ci.storage_access import EXCLUDED, GENERATED, RUNTIME_ROOTS, SUFFIXES, scan
                from tools.ci.storage_access.model import payload
                sources = [name for name in paths if Path(name).suffix in SUFFIXES
                           and not set(Path(name).parts) & EXCLUDED
                           and Path(name).parts[0] not in RUNTIME_ROOTS
                           and not any(name.startswith(path + "/") for path in GENERATED)]
                export(root, ref, trusted, sources)
                upper = trusted / "bootstrap-baseline.json"
                upper.write_text(json.dumps(payload(scan(trusted)), ensure_ascii=True))
                command = [sys.executable, "-B", str(root / ENTRY), "--root", str(root),
                           "--trusted-baseline", str(upper)]
            return subprocess.run(command, check=False).returncode
    except (subprocess.CalledProcessError, OSError, ValueError):
        print("受信任存储门禁不可用；禁止使用工作树代替历史源码", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
