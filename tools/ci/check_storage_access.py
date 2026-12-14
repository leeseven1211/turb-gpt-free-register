"""检查存储边界；基线缺失不初始化，迁移时只能显式缩减。"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.ci.storage_access import scan
from tools.ci.storage_access.api_catalog import CatalogError
from tools.ci.storage_access.model import compare, diagnostic, payload, read_baseline


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--trusted-baseline", type=Path)
    parser.add_argument("--shrink-baseline", action="store_true")
    parser.add_argument("--strict", action="store_true", help="历史清零后显式按零命中检查，不读取基线")
    args = parser.parse_args()
    baseline = args.baseline or args.root / "tools/ci/storage_access/baseline.json"
    try:
        historical = {} if args.strict else read_baseline(baseline)
        if args.trusted_baseline and not args.strict:
            trusted = read_baseline(args.trusted_baseline)
            if any(count > trusted.get(key, 0) for key, count in historical.items()):
                raise ValueError("当前基线扩大了受信任历史基线")
        findings = scan(args.root)
        excess, stale = compare(findings, historical)
        for finding in excess:
            print(diagnostic(finding))
        if excess:
            print(f"存储边界失败：{len(excess)} 条新增或改写命中", file=sys.stderr)
            return 1
        if args.shrink_baseline and not args.strict:
            baseline.write_text(json.dumps(payload(findings), indent=2, ensure_ascii=True) + "\n")
        elif stale:
            print("历史命中已减少，须运行 --shrink-baseline 并提交缩减，禁止保留复发宽限", file=sys.stderr)
            return 1
        print(f"存储边界通过：历史命中 {sum(Counter(item.key() for item in findings).values())} 条")
        return 0
    except CatalogError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        print(f"存储边界失败：{type(exc).__name__}；请核对基线文件和版本", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
