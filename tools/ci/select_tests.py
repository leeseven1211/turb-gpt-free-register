"""根据 Git 变更输出 CI 选测计划；本脚本不执行测试或部署。"""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.ci.changes import changed_paths
from tools.ci.policy import select_paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--base", default="")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--github-output", type=Path)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--event", choices=("push", "pull_request", "workflow_dispatch"), default="push")
    args = parser.parse_args()
    paths, reason = changed_paths(args.root, args.base, args.head, args.event)
    try:
        manual = args.full or args.event == "workflow_dispatch"
        result = select_paths(args.root.resolve(), paths, full_reason="手动完整检查" if manual else reason)
    except ValueError as exc:
        print(f"CI 选测失败：{exc}", file=sys.stderr)
        return 2
    payload = json.dumps(result, ensure_ascii=True, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload)
    if args.github_output:
        with args.github_output.open("a") as stream:
            for key, value in result.items():
                encoded = value if key == "mode" else json.dumps(value, ensure_ascii=True, separators=(",", ":"))
                stream.write(f"{key}={encoded}\n")
    print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
