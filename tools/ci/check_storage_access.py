"""标准库存储边界检查：所有路径均须零命中，无历史基线。"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.ci.storage_access import scan
from tools.ci.storage_access.api_catalog import CatalogError
from tools.ci.storage_access.model import diagnostic


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--strict", action="store_true", help="显式零命中模式（也是默认模式）")
    args = parser.parse_args()
    try:
        findings = scan(args.root, require_catalog=True)
        for finding in findings:
            print(diagnostic(finding))
        if findings:
            print(f"存储边界失败：{len(findings)} 条越界命中", file=sys.stderr)
            return 1
        print("存储边界通过：零命中")
        return 0
    except CatalogError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        print(f"存储边界失败：{type(exc).__name__}；请核对源文件和公开目录", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
