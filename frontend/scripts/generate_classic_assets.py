#!/usr/bin/env python3
"""按清单顺序拼接经典宿主资源。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "frontend" / "asset_sources"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="核对已提交资源")
    args = parser.parse_args()

    manifest = json.loads((SOURCES / "manifest.json").read_text(encoding="utf-8"))
    assets = {
        ROOT / output: b"".join((SOURCES / source).read_bytes() for source in parts)
        for output, parts in manifest.items()
    }
    stale = []
    for output, expected in assets.items():
        if output.is_file() and output.read_bytes() == expected:
            continue
        if args.check:
            stale.append(output.relative_to(ROOT))
        else:
            output.write_bytes(expected)

    if stale:
        for path in stale:
            print(f"经典宿主资源与分片不一致：{path}")
        print("请运行 npm --prefix frontend run generate:classic-assets")
        return 1

    print("经典宿主资源一致" if args.check else "已更新经典宿主资源")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
