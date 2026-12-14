#!/usr/bin/env python3
"""导出不含配置、账号或数据库的 sentinel-rs 离线 WebUI 支持文件。"""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
WEBUI_FILES = (
    "app.py", "sentinel_ui_config.py", "sentinel_ui_invocation.py",
    "sentinel_ui_logs.py", "sentinel_ui_runner.py", "sentinel_ui_checks.py",
    "sentinel_ui_http.py", "index.html", "README.md",
)


def package_webui(destination: Path) -> Path:
    """目标必须为新目录，复制固定源码清单，不扫描任何业务运行目录。"""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    webui = destination / "webui"
    webui.mkdir()
    for filename in WEBUI_FILES:
        shutil.copyfile(ROOT / "native/sentinel-rs/webui" / filename, webui / filename)
    storage = destination / "core/storage"
    storage.mkdir(parents=True)
    (destination / "core/__init__.py").write_text("", encoding="utf-8")
    (storage / "__init__.py").write_text("", encoding="utf-8")
    shutil.copyfile(ROOT / "core/storage/native_webui.py", storage / "native_webui.py")
    return destination


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="新的独立交付目录")
    args = parser.parse_args(argv)
    package_webui(args.output)
    print("离线 WebUI 支持文件已导出；将该目录与 sentinel-rs 内核、外部清单配套交付。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
