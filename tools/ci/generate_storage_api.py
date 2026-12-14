"""精确生成已审查公开 API 目录；新增符号必须显式登记后审阅。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.ci.storage_access.api_catalog import CatalogError, generate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--prune", action="store_true", help="剔除已删除或暴露原始能力的旧登记，逐项报告")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    folder = args.root / "tools/ci/storage_access"
    source = folder / "reviewed_api.json"
    output = folder / "public_api.json"
    try:
        modules, errors = generate(args.root, json.loads(source.read_text())["modules"], prune=args.prune)
        for error in errors:
            print(error, file=sys.stderr)
        payload = json.dumps({"version": 1, "modules": modules}, indent=2, ensure_ascii=True) + "\n"
        if args.write:
            output.write_text(payload)
        elif not output.exists() or output.read_text() != payload:
            print("公开 API 产物与已审查目录不一致，请审阅并重新生成", file=sys.stderr)
            return 1
        return 0
    except (CatalogError, OSError, ValueError, KeyError) as exc:
        print(str(exc) if isinstance(exc, CatalogError) else "公开 API 目录不可用", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
