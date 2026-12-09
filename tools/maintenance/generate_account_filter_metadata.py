#!/usr/bin/env python3
"""从账号筛选契约生成浏览器元数据，或检查已保存的产物。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查生成资源是否与契约一致")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    from contracts.account_filters import browser_metadata

    catalog = browser_metadata()
    outputs = {
        "frontend/src/generated/account-filter-metadata.json": json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        "webui/static/js/shared/account-filter-metadata.js": (
            "// 由 tools/maintenance/generate_account_filter_metadata.py 生成。\n"
            "window.AccountFilterMetadata = " + json.dumps(catalog, ensure_ascii=False, separators=(",", ":")) + ";\n"
        ),
    }
    stale = []
    for name, content in outputs.items():
        path = ROOT / name
        if args.check:
            if not path.is_file() or path.read_bytes() != content.encode("utf-8"):
                stale.append(name)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        print("筛选元数据有漂移，请运行 npm --prefix frontend run generate:account-filters")
        print("\n".join(stale))
        return 1
    print("账号筛选元数据一致" if args.check else "已生成账号筛选元数据")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
