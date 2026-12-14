"""sentinel-rs 控制台：checks。"""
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

# ───────────────────────────── 查活 ─────────────────────────────

def find_curl() -> str | None:
    for name in ("curl.exe", "curl"):
        found = shutil.which(name)
        if found:
            return found
    fallback = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "curl.exe"
    if fallback.is_file():
        return str(fallback)
    return None


def check_alive(cfg: dict) -> dict:
    """逐个对有 AT 的账号打 chatgpt.com/backend-api/me，返回 {email: status}。"""
    curl = api.find_curl()
    if not curl:
        return {"_error": "找不到 curl.exe（Windows 10+ 自带；请确认在 PATH 或 C:\\Windows\\System32）"}
    db_path = api.resolve_db(cfg)
    rows = api.fetch_accounts(db_path)
    if isinstance(rows, dict):
        return {"_error": rows.get("error", "读取账号失败")}

    socks = cfg["check_socks5"]
    timeout = cfg["check_timeout"]
    results: dict[str, str] = {}
    with_token = 0
    for account in rows:
        if not account["has_at"]:
            continue
        with_token += 1
        status = api._curl_check_one(curl, socks, timeout, account["email"], db_path)
        results[account["email"]] = status
        # 逐条写日志，前端可在日志区看到进度
        api.RUNNER.emit_raw(f"[查活] {account['email']} → {status}")
    results["_curl"] = curl
    results["_socks5"] = socks
    results["_targets"] = str(with_token)
    api.RUNNER.emit_raw(f"== 查活结束：{with_token} 个有 AT 的账号 ==")
    return results


def _curl_check_one(curl: str, socks: str, timeout: int, email: str, db_path: Path) -> str:
    try:
        token = api._token_for(db_path, email)
    except api.ReadError as exc:
        return f"错误(db:{exc})"
    if not token:
        return "无AT"

    argv = [
        curl, "-s", "-o", "NUL" if os.name == "nt" else "/dev/null",
        "-w", "%{http_code}",
        "--socks5-hostname", socks,
        "-H", "authorization: Bearer " + token,
        "--max-time", str(timeout),
        api.CHECK_URL,
    ]
    try:
        proc = subprocess.run(
            argv, capture_output=True, timeout=timeout + 10,
            stdin=subprocess.DEVNULL, shell=False,
        )
    except subprocess.TimeoutExpired:
        return "超时"
    except OSError as exc:
        return f"错误({exc})"

    code = proc.stdout.decode("utf-8", "replace").strip()
    if proc.returncode == 0 and re.fullmatch(r"\d{3}", code):
        return code
    if code and re.fullmatch(r"\d{3}", code) and code != "000":
        return code
    detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
    hint = detail[-1][:80] if detail else ""
    return f"错误(rc={proc.returncode}{(' ' + hint) if hint else ''})"


