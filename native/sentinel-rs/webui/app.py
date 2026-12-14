#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sentinel-rs 本地 WebUI（纯标准库 / 完全离线）。

用途
----
给 `sentinel-rs register` 套一层本地网页：
  * 配置面板（数量 / 并发 / 邮箱清单 / 代理模式 / 2FA / OTP 参数），
    存 `webui/webui_config.json`，重启保留；
  * 实时进度：子进程 stdout+stderr 收进内存环形缓冲（最近 2000 行），
    前端 1 秒轮询增量拉取，解析 `[n/total] OK|FAIL` 统计成败；
  * 账号列表：只读 `data/sentinel-rs.db` 的 `accounts` 表；
  * 查活：对每个有 access_token 的账号跑一次 chatgpt.com/backend-api/me。

启动
----
    python webui\\app.py                 # 默认 127.0.0.1:8787，自动开浏览器
    python webui\\app.py --port 9000
    python webui\\app.py --no-browser    # 不自动开浏览器

约束（刻意的）
--------------
* 只监听 127.0.0.1；非回环地址需要额外 --allow-remote（默认拒绝）。
* 不写死任何凭据：邮箱 / 代理 / token 都来自外部文件或数据库，本文件只有路径默认值。
* 只读数据库（sqlite `mode=ro`），写库仍然由 Rust 侧负责。
* 子进程环境变量单独构造，不修改父进程 os.environ。
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# ───────────────────────────── 路径 ─────────────────────────────

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
CONFIG_PATH = APP_DIR / "webui_config.json"
EXE_RELEASE = REPO_ROOT / "target" / "release" / "sentinel-rs.exe"
EXE_DEBUG = REPO_ROOT / "target" / "debug" / "sentinel-rs.exe"
DB_DEFAULT = REPO_ROOT / "data" / "sentinel-rs.db"

LOG_CAPACITY = 2000
BODY_LIMIT = 1 << 20  # 1 MiB

CHECK_URL = "https://chatgpt.com/backend-api/me"
DEFAULT_SOCKS = "127.0.0.1:10808"


# 源码 checkout 与独立交付包都从唯一的 core/storage 实现读取内核文件。
_storage_root = REPO_ROOT if (REPO_ROOT / "core/storage/native_webui.py").is_file() else APP_DIR.parents[2]
sys.path.insert(0, str(_storage_root))
sys.path.insert(0, str(APP_DIR))
sys.modules["sentinel_ui_api"] = sys.modules[__name__]
from core.storage.native_webui import fetch_accounts, token_for as _token_for, ReadError
from sentinel_ui_config import _as_bool, _as_int, _as_str, load_config, merge_config, normalize_config, save_config, DEFAULT_CONFIG, PROXY_MODES, LOG_LEVELS, _config_lock
from sentinel_ui_invocation import build_invocation, mask_proxy, resolve_db, resolve_exe, validate_for_start, STRIP_ENV, PROXY_CRED_RE
from sentinel_ui_logs import LogRing, RE_TOTAL, RE_PROGRESS_OK, RE_PROGRESS_FAIL, RE_SEQ_DRYRUN_OK, RE_SEQ_LIVE_OK, RE_SEQ_FAIL
from sentinel_ui_runner import Runner
RUNNER = Runner()
from sentinel_ui_checks import _curl_check_one, check_alive, find_curl
from sentinel_ui_http import Handler, Server, _tune_stdio, main

HTML = (APP_DIR / "index.html").read_text(encoding="utf-8")

if __name__ == "__main__":
    sys.exit(main())
