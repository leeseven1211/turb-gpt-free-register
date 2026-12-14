"""sentinel-rs 控制台：runner。"""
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

class Runner:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.logs = api.LogRing(api.LOG_CAPACITY)
        self._proc: subprocess.Popen | None = None
        self._pid: int | None = None
        self._running = False
        self._started = 0.0
        self._elapsed = 0.0
        self._ok = 0
        self._fail = 0
        self._total = 0
        self._concurrency = 1
        self._mode = "dry-run"
        self._exit_code: int | None = None
        self._stop_requested = False
        self._started_at = 0.0

    # ── 内部工具 ──────────────────────────────────────────
    def _reset_locked(self, cfg: dict) -> None:
        self.logs.clear()
        self._ok = 0
        self._fail = 0
        self._total = cfg["count"]
        self._concurrency = cfg["concurrency"]
        self._mode = "LIVE" if cfg["live"] else "dry-run"
        self._exit_code = None
        self._stop_requested = False
        self._elapsed = 0.0

    def _parse_line_locked(self, line: str) -> None:
        match = api.RE_TOTAL.match(line)
        if match:
            self._total = int(match.group(1))
            return
        match = api.RE_PROGRESS_OK.match(line)
        if match:
            self._ok += 1
            self._total = max(self._total, int(match.group(2)))
            return
        match = api.RE_PROGRESS_FAIL.match(line)
        if match:
            self._fail += 1
            self._total = max(self._total, int(match.group(2)))
            return
        if api.RE_SEQ_DRYRUN_OK.match(line) or api.RE_SEQ_LIVE_OK.match(line):
            self._ok += 1
            return
        if api.RE_SEQ_FAIL.match(line):
            self._fail += 1

    def emit_raw(self, text: str) -> None:
        """外部注入一行日志（带脱敏）。"""
        lines = text.splitlines() or [""]
        with self._lock:
            for line in lines:
                line = api.PROXY_CRED_RE.sub(r"\1:***@", line.rstrip("\r\n"))
                self._parse_line_locked(line)
                self.logs.append(line)

    # ── 启动 / 停止 ──────────────────────────────────────
    def start(self, cfg: dict) -> tuple[bool, dict]:
        error = api.validate_for_start(cfg)
        if error:
            return False, {"ok": False, "error": error}

        with self._lock:
            if self._running:
                return False, {
                    "ok": False,
                    "error": f"已有注册进程在运行（pid={self._pid}），请先点「停止」",
                }
            argv, env, error = api.build_invocation(cfg)
            if error:
                return False, {"ok": False, "error": error}

            self._reset_locked(cfg)
            self.emit_raw("$ " + " ".join(api.mask_proxy(part) for part in argv))
            self.emit_raw(
                "== WebUI 启动：数量 {n} / 并发 {c} / 模式 {m} / 2FA {f} / "
                "明文 http 放行 {i} / OTP {w}s@{p}s ==".format(
                    n=cfg["count"], c=cfg["concurrency"], m=self._mode,
                    f="开" if cfg["enable_2fa"] else "关",
                    i="是" if cfg["mail_allow_insecure"] else "否",
                    w=cfg["otp_max_wait"], p=cfg["otp_poll_interval"],
                )
            )

            flags = 0
            if os.name == "nt":
                flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            try:
                proc = subprocess.Popen(
                    argv,
                    cwd=str(api.REPO_ROOT),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=0,
                    creationflags=flags,
                )
            except OSError as exc:
                self._running = False
                self.emit_raw(f"启动失败: {exc}")
                return False, {"ok": False, "error": f"启动失败: {exc}"}

            self._proc = proc
            self._pid = proc.pid
            self._running = True
            self._started = time.monotonic()
            self._started_at = time.time()
            threading.Thread(target=self._read_loop, args=(proc,), daemon=True).start()
            return True, {"ok": True, "pid": proc.pid}

    def _read_loop(self, proc: subprocess.Popen) -> None:
        buffer = b""
        try:
            while True:
                chunk = proc.stdout.read(8192) if proc.stdout else b""
                if not chunk:
                    break
                buffer += chunk
                while True:
                    index = buffer.find(b"\n")
                    if index < 0:
                        break
                    raw, buffer = buffer[:index], buffer[index + 1:]
                    self.emit_raw(raw.decode("utf-8", "replace"))
            if buffer:
                self.emit_raw(buffer.decode("utf-8", "replace"))
        except (OSError, ValueError):
            pass
        finally:
            try:
                code = proc.wait(timeout=10)
            except subprocess.TimeoutExpired:  # pragma: no cover
                code = -1
            with self._lock:
                self._elapsed = time.monotonic() - self._started if self._started else 0.0
                self._running = False
                self._exit_code = code
                stopped = self._stop_requested
            self.emit_raw(
                f"== 进程退出 exit={code}（{'已停止' if stopped else '结束'}）"
                f" 成功 {self._ok} / 失败 {self._fail} =="
            )

    def stop(self) -> tuple[bool, dict]:
        with self._lock:
            if not self._running or self._proc is None:
                return False, {"ok": False, "error": "当前没有正在运行的注册进程"}
            proc, pid = self._proc, self._pid
            self._stop_requested = True
        self.emit_raw(f"== 收到停止请求：终止进程树 pid={pid} ==")

        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    capture_output=True, timeout=20,
                )
            else:
                proc.terminate()
        except (OSError, subprocess.SubprocessError) as exc:
            self.emit_raw(f"taskkill 失败: {exc}（回退 proc.kill()）")
            try:
                proc.kill()
            except OSError:
                pass

        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:  # pragma: no cover
            try:
                proc.kill()
            except OSError:
                pass
        return True, {"ok": True, "pid": pid}

    # ── 快照 ─────────────────────────────────────────────
    def status(self) -> dict:
        with self._lock:
            if self._running and self._started:
                elapsed = time.monotonic() - self._started
            else:
                elapsed = self._elapsed
            return {
                "running": self._running,
                "pid": self._pid if self._running else None,
                "elapsed": round(elapsed, 1),
                "ok": self._ok,
                "fail": self._fail,
                "total": self._total,
                "concurrency": self._concurrency,
                "mode": self._mode,
                "exit_code": self._exit_code,
                "started_at": self._started_at,
            }

    def log_page(self, offset: int) -> dict:
        lines, next_offset, dropped = self.logs.since(offset)
        return {
            "lines": lines,
            "next": next_offset,
            "dropped": dropped,
            "running": self._running,
        }





