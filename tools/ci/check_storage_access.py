"""标准库存储边界检查：所有路径均须零命中，无历史基线。"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
from pathlib import Path
import sys

# 必须加载脚本相邻的完整检查器；namespace包不能被PYTHONPATH的同名tools包替换。
_package = "_turb_storage_access_guard"
_folder = Path(__file__).resolve().with_name("storage_access")
_spec = importlib.util.spec_from_file_location(_package, _folder / "__init__.py",
                                               submodule_search_locations=[str(_folder)])
_module = importlib.util.module_from_spec(_spec)
sys.modules[_package] = _module
_spec.loader.exec_module(_module)
scan = _module.scan
CatalogError = importlib.import_module(_package + ".api_catalog").CatalogError
diagnostic = sys.modules[_package + ".model"].diagnostic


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
