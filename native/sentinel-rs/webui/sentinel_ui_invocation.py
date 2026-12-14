"""sentinel-rs 控制台：invocation。"""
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

# ───────────────────────────── 路径解析 ─────────────────────────────

def resolve_exe(cfg: dict) -> tuple[Path | None, str]:
    """返回 (可执行文件, 错误信息)。"""
    explicit = cfg.get("exe", "").strip()
    if explicit:
        path = Path(explicit).expanduser()
        if path.is_file():
            return path, ""
        return None, f"配置里指定的可执行文件不存在: {path}"
    for candidate in (api.EXE_RELEASE, api.EXE_DEBUG):
        if candidate.is_file():
            return candidate, ""
    return None, (
        "找不到 sentinel-rs 可执行文件，试过:\n"
        f"  - {api.EXE_RELEASE}\n  - {api.EXE_DEBUG}\n"
        "请先在仓库根运行 build.ps1 或 cargo build --release。"
    )


def resolve_db(cfg: dict) -> Path:
    raw = cfg.get("db_path", "").strip()
    if raw:
        path = Path(raw).expanduser()
        return path if path.is_absolute() else (api.REPO_ROOT / path)
    return api.DB_DEFAULT


STRIP_ENV = (
    "SENTINEL_COUNT", "REGISTER_COUNT", "SENTINEL_DB_PATH",
    "SENTINEL_PROXY", "SENTINEL_PROXY_FILE",
    "HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY",
    "https_proxy", "http_proxy", "all_proxy",
    "REG_MAIL_EMAIL_FILE", "SENTINEL_ENABLE_2FA",
    "OTP_MAX_WAIT", "OTP_POLL_INTERVAL",
    "SENTINEL_LIVE_REGISTER", "REG_MAIL_ALLOW_INSECURE",
)

PROXY_CRED_RE = re.compile(r"(://[^/@\s:]+):[^/@\s]+@")


def mask_proxy(value: str) -> str:
    """把 `scheme://user:pass@host` 里的口令打成 ***（只用于显示）。"""
    return api.PROXY_CRED_RE.sub(r"\1:***@", value)


def build_invocation(cfg: dict) -> tuple[list[str], dict, str]:
    """构造子进程 argv / env。返回 (argv, env, 错误)。env 是全新 dict，不动父进程。"""
    exe, err = api.resolve_exe(cfg)
    if exe is None:
        return [], {}, err

    db = api.resolve_db(cfg)
    argv = [
        str(exe), "register",
        "-n", str(cfg["count"]),
        "-c", str(cfg["concurrency"]),
        "--db", str(db),
    ]

    email_file = cfg["email_file"]
    if email_file:
        argv += ["--email-file", email_file]

    mode = cfg["proxy_mode"]
    # 单代理刻意只用环境变量注入：`--proxy` 会把口令暴露在进程命令行里
    # （任务管理器 / Process Explorer / 我们自己的 `$ cmd` 回显都能看到）。
    # SENTINEL_PROXY 与 --proxy 走同一条解析路径，行为一致。
    if mode == "file" and cfg["proxy_file"]:
        argv += ["--proxy-file", cfg["proxy_file"]]

    if cfg["enable_2fa"]:
        argv.append("--2fa")
    argv.append("--live" if cfg["live"] else "--dry-run")

    env = {k: v for k, v in os.environ.items() if k not in api.STRIP_ENV}
    env["SENTINEL_REPO_ROOT"] = str(api.REPO_ROOT)
    env["SENTINEL_LOG"] = cfg["log_level"]
    env["SENTINEL_COUNT"] = str(cfg["count"])
    env["SENTINEL_DB_PATH"] = str(db)
    env["OTP_MAX_WAIT"] = str(cfg["otp_max_wait"])
    env["OTP_POLL_INTERVAL"] = str(cfg["otp_poll_interval"])
    env["RUST_BACKTRACE"] = "1"
    if cfg["mail_allow_insecure"]:
        env["REG_MAIL_ALLOW_INSECURE"] = "1"
    if cfg["enable_2fa"]:
        env["SENTINEL_ENABLE_2FA"] = "1"
    if cfg["live"]:
        env["SENTINEL_LIVE_REGISTER"] = "1"
    if mode == "single" and cfg["proxy"]:
        env["SENTINEL_PROXY"] = cfg["proxy"]
    elif mode == "file" and cfg["proxy_file"]:
        env["SENTINEL_PROXY_FILE"] = cfg["proxy_file"]
    if email_file:
        env["REG_MAIL_EMAIL_FILE"] = email_file
    return argv, env, ""


def validate_for_start(cfg: dict) -> str:
    """启动前校验。返回错误文本，空串表示可以启动。"""
    exe, err = api.resolve_exe(cfg)
    if exe is None:
        return err

    if cfg["count"] < 1:
        return "-n（数量）必须 >= 1"
    if cfg["concurrency"] < 1:
        return "-c（并发）必须 >= 1"

    email_file = cfg["email_file"]
    if not email_file:
        if cfg["live"]:
            return "LIVE 模式必须指定邮箱清单（--email-file）"
    elif not Path(email_file).expanduser().is_file():
        return f"邮箱清单不存在: {email_file}"

    mode = cfg["proxy_mode"]
    if mode == "single":
        if not cfg["proxy"]:
            return "已选择「单个代理」模式，但代理地址为空"
        value = cfg["proxy"]
        if "://" in value:
            parsed = urllib.parse.urlparse(value)
            if not parsed.hostname:
                return f"代理地址无法解析: {value}"
        elif ":" not in value:
            return f"代理地址需要 host:port 形式: {value}"
    elif mode == "file":
        if not cfg["proxy_file"]:
            return "已选择「代理清单」模式，但清单路径为空"
        if not Path(cfg["proxy_file"]).expanduser().is_file():
            return f"代理清单不存在: {cfg['proxy_file']}"

    db = api.resolve_db(cfg)
    db_parent = db.parent
    if not db_parent.is_dir() and cfg["live"]:
        return f"数据库目录不存在: {db_parent}"

    return ""


