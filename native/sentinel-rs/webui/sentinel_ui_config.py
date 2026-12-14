"""sentinel-rs 控制台：config。"""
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
import sentinel_ui_api as api

# ───────────────────────────── 配置 ─────────────────────────────

DEFAULT_CONFIG = {
    "count": 1,
    "concurrency": 1,
    # 留空：由用户在界面里填。不预置任何个人路径 / 清单文件名。
    "email_file": "",
    "proxy_mode": "none",          # none | single | file
    "proxy": "",
    "proxy_file": "",
    "mail_allow_insecure": False,  # REG_MAIL_ALLOW_INSECURE=1
    "enable_2fa": False,           # SENTINEL_ENABLE_2FA
    "otp_max_wait": 600,           # OTP_MAX_WAIT
    "otp_poll_interval": 3,        # OTP_POLL_INTERVAL
    "live": False,                 # True 才会注入 SENTINEL_LIVE_REGISTER=1
    "log_level": "info",           # SENTINEL_LOG
    "exe": "",                     # 留空 = 自动找 target/release|debug
    "db_path": "",                 # 留空 = data/sentinel-rs.db
    "check_socks5": api.DEFAULT_SOCKS,  # 查活走的 socks5-hostname
    "check_timeout": 20,           # 查活单次 curl 超时（秒）
}

PROXY_MODES = ("none", "single", "file")
LOG_LEVELS = ("trace", "debug", "info", "warn", "error", "off")


def _as_int(value, default: int, low: int | None = None, high: int | None = None) -> int:
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    if low is not None and number < low:
        number = low
    if high is not None and number > high:
        number = high
    return number


def _as_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on", "y")


def _as_str(value, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip()


def normalize_config(raw: dict | None) -> dict:
    """把任意输入钳成规整的配置（未知键丢弃，缺失键取默认）。"""
    raw = raw if isinstance(raw, dict) else {}
    base = dict(api.DEFAULT_CONFIG)
    for key, value in raw.items():
        if key not in base:
            continue
        base[key] = value

    cfg = dict(base)
    cfg["count"] = api._as_int(base["count"], api.DEFAULT_CONFIG["count"], 1, 100000)
    cfg["concurrency"] = api._as_int(base["concurrency"], api.DEFAULT_CONFIG["concurrency"], 1, 256)
    cfg["email_file"] = api._as_str(base["email_file"])
    mode = api._as_str(base["proxy_mode"]).lower()
    cfg["proxy_mode"] = mode if mode in api.PROXY_MODES else "none"
    cfg["proxy"] = api._as_str(base["proxy"])
    cfg["proxy_file"] = api._as_str(base["proxy_file"])
    cfg["mail_allow_insecure"] = api._as_bool(base["mail_allow_insecure"])
    cfg["enable_2fa"] = api._as_bool(base["enable_2fa"])
    cfg["otp_max_wait"] = api._as_int(base["otp_max_wait"], api.DEFAULT_CONFIG["otp_max_wait"], 1, 86400)
    cfg["otp_poll_interval"] = api._as_int(
        base["otp_poll_interval"], api.DEFAULT_CONFIG["otp_poll_interval"], 1, 600
    )
    cfg["live"] = api._as_bool(base["live"])
    level = api._as_str(base["log_level"]).lower()
    cfg["log_level"] = level if level in api.LOG_LEVELS else "info"
    cfg["exe"] = api._as_str(base["exe"])
    cfg["db_path"] = api._as_str(base["db_path"])
    cfg["check_socks5"] = api._as_str(base["check_socks5"]) or api.DEFAULT_SOCKS
    cfg["check_timeout"] = api._as_int(base["check_timeout"], api.DEFAULT_CONFIG["check_timeout"], 3, 300)
    return cfg


_config_lock = threading.Lock()


def load_config() -> dict:
    with api._config_lock:
        if api.CONFIG_PATH.is_file():
            try:
                raw = json.loads(api.CONFIG_PATH.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                raw = {}
        else:
            raw = {}
        return api.normalize_config(raw)


def merge_config(body: dict | None) -> dict:
    """把传入的（可能是 UI 的全量表单）合并到**当前已保存**的配置上，再规整。

    这样手改过 `webui_config.json` 里的 `exe` / `db_path` / `check_socks5` 等
    UI 表单里没有的字段，不会被一次「保存配置」悄悄打回默认值。
    """
    current = api.load_config()
    for key, value in (body or {}).items():
        if key in api.DEFAULT_CONFIG:
            current[key] = value
    return api.normalize_config(current)


def save_config(cfg: dict) -> dict:
    cfg = api.normalize_config(cfg)
    with api._config_lock:
        api.APP_DIR.mkdir(parents=True, exist_ok=True)
        tmp = api.CONFIG_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, api.CONFIG_PATH)
    return cfg


