"""使用明确路径执行既有测试入口，保留失败退出码。"""

import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.ci.policy import test_files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--suite", choices=("python", "frontend"), required=True)
    parser.add_argument("--targets", required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    base = root if args.suite == "python" else root / "frontend"
    try:
        targets = json.loads(args.targets)
        if not isinstance(targets, list) or not targets:
            raise ValueError("测试目标必须是非空 JSON 数组")
        for target in targets:
            if not isinstance(target, str) or not target or Path(target).is_absolute():
                raise ValueError("测试目标必须是非空相对路径")
            path = (base / target).resolve()
            if not path.is_relative_to(base) or not test_files(path, args.suite):
                raise ValueError(f"测试目标不存在、越界或零匹配：{target}")
        targets = list(dict.fromkeys(targets))
    except (ValueError, TypeError) as exc:
        print(f"CI 测试拒绝执行：{exc}", file=sys.stderr)
        return 2
    if args.suite == "python":
        command = [sys.executable, "tools/test_isolated.py", "--profile", "all", "--", *targets, "-q"]
    else:
        command = ["npm", "--prefix", "frontend", "test", "--", *targets]
    return subprocess.run(command, cwd=root, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
