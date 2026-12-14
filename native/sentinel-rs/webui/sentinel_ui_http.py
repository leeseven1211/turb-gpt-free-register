"""sentinel-rs 控制台：http。"""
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

# ───────────────────────────── HTTP ─────────────────────────────

class Handler(BaseHTTPRequestHandler):
    server_version = "sentinel-rs-webui/1.0"
    protocol_version = "HTTP/1.1"

    # 关掉逐请求 stderr 噪声（保留启动/异常信息）
    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        return

    # ── 基础响应 ────────────────────────────────────────
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj, code: int = 200) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send(code, data, "application/json; charset=utf-8")

    def _html(self, text: str) -> None:
        self._send(200, text.encode("utf-8"), "text/html; charset=utf-8")

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        if length > api.BODY_LIMIT:
            raise ValueError("请求体过大")
        raw = self.rfile.read(length)
        if not raw.strip():
            return {}
        try:
            parsed = json.loads(raw.decode("utf-8", "replace"))
        except ValueError as exc:
            raise ValueError(f"请求体不是合法 JSON: {exc}") from exc
        return parsed if isinstance(parsed, dict) else {}

    # ── 路由 ────────────────────────────────────────────
    def do_GET(self) -> None:  # noqa: N802
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            query = urllib.parse.parse_qs(parsed.query)

            if path in ("/", "/index.html"):
                self._html(api.HTML)
                return
            if path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
                return
            if path == "/api/config":
                self._json(api.load_config())
                return
            if path == "/api/status":
                self._json(api.RUNNER.status())
                return
            if path == "/api/log":
                try:
                    offset = int((query.get("offset") or ["0"])[0])
                except ValueError:
                    offset = 0
                self._json(api.RUNNER.log_page(max(0, offset)))
                return
            if path == "/api/accounts":
                self._json(api.fetch_accounts(api.resolve_db(api.load_config())))
                return
            if path == "/api/health":
                self._json({"ok": True, "repo": str(api.REPO_ROOT), "pid": os.getpid()})
                return
            self._json({"ok": False, "error": f"未知路径: {path}"}, 404)
        except Exception:  # pragma: no cover - 兜底，避免连接挂死
            self._json({"ok": False, "error": traceback.format_exc(limit=3)}, 500)

    def do_POST(self) -> None:  # noqa: N802
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path == "/api/config":
                try:
                    body = self._read_json()
                except ValueError as exc:
                    self._json({"ok": False, "error": str(exc)}, 400)
                    return
                self._json(api.save_config(api.merge_config(body)))
                return

            if path == "/api/start":
                try:
                    body = self._read_json()
                except ValueError as exc:
                    self._json({"ok": False, "error": str(exc)}, 400)
                    return
                cfg = api.save_config(api.merge_config(body)) if body else api.load_config()
                ok, payload = api.RUNNER.start(cfg)
                self._json(payload, 200 if ok else 400)
                return

            if path == "/api/stop":
                ok, payload = api.RUNNER.stop()
                self._json(payload, 200 if ok else 400)
                return

            if path == "/api/check":
                cfg = api.load_config()
                self._json(api.check_alive(cfg))
                return

            self._json({"ok": False, "error": f"未知路径: {path}"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:  # pragma: no cover
            self._json({"ok": False, "error": traceback.format_exc(limit=3)}, 500)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def _tune_stdio() -> None:
    """重定向到管道/文件时用 UTF-8 输出（交互式控制台保持系统原生编码，中文才不花）。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            is_tty = stream.isatty()
        except (AttributeError, ValueError):
            is_tty = False
        if is_tty or not hasattr(stream, "reconfigure"):
            continue
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):  # pragma: no cover
            pass


def main(argv: list[str] | None = None) -> int:
    api._tune_stdio()
    parser = argparse.ArgumentParser(
        description="sentinel-rs 本地 WebUI（纯标准库 / 离线）",
    )
    parser.add_argument("--host", default="127.0.0.1", help="监听地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8787, help="监听端口（默认 8787）")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    parser.add_argument("--allow-remote", action="store_true",
                        help="允许绑定非回环地址（默认只允许 127.0.0.1）")
    args = parser.parse_args(argv)

    loopback = {"127.0.0.1", "localhost", "::1"}
    if args.host not in loopback and not args.allow_remote:
        print(f"[拒绝] {args.host} 不是回环地址。本工具默认只绑 127.0.0.1；"
              f"确需对外开放请加 --allow-remote。", file=sys.stderr)
        return 2

    # 首次运行落一份默认配置，方便用户直接改文件
    if not api.CONFIG_PATH.is_file():
        cfg = api.save_config(api.DEFAULT_CONFIG)
        print(f"[初始化] 已写入默认配置 {api.CONFIG_PATH}")
    else:
        cfg = api.load_config()

    exe, exe_err = api.resolve_exe(cfg)
    print("=" * 66)
    print("sentinel-rs 注册控制台（本地 WebUI）")
    print(f"  仓库根    : {api.REPO_ROOT}")
    print(f"  可执行文件: {exe if exe else '<缺失>'}")
    if exe is None:
        print(f"  ! {exe_err.splitlines()[0]}")
    print(f"  数据库    : {api.resolve_db(cfg)}")
    print(f"  配置文件  : {api.CONFIG_PATH}")
    print(f"  curl      : {api.find_curl() or '<缺失（查活不可用）>'}")
    print("=" * 66)

    try:
        httpd = api.Server((args.host, args.port), api.Handler)
    except OSError as exc:
        print(f"[错误] 无法监听 {args.host}:{args.port} —— {exc}", file=sys.stderr)
        print("       端口可能被占用，换一个：python webui\\app.py --port 9000", file=sys.stderr)
        return 1

    url = f"http://{args.host}:{args.port}/"
    print(f"  已启动: {url}")
    print("  关闭窗口 / Ctrl+C 结束。")
    print("=" * 66, flush=True)

    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()

    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        print("\n[退出] 收到 Ctrl+C")
    finally:
        try:
            if api.RUNNER.status()["running"]:
                print("[退出] 终止仍在运行的注册进程…")
                api.RUNNER.stop()
        except Exception:
            pass
        httpd.server_close()
    return 0


