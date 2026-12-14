"""sentinel-rs 控制台：logs。"""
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

# ───────────────────────────── 日志环形缓冲 ─────────────────────────────

class LogRing:
    """线程安全的有界日志缓冲；每行带单调递增的绝对序号，供前端增量拉取。"""

    def __init__(self, capacity: int = api.LOG_CAPACITY):
        self._cap = capacity
        self._items: collections.deque[tuple[int, str]] = collections.deque()
        self._next = 0
        self._lock = threading.Lock()

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
            self._next = 0

    def append(self, line: str) -> None:
        with self._lock:
            self._items.append((self._next, line))
            self._next += 1
            while len(self._items) > self._cap:
                self._items.popleft()

    def since(self, offset: int) -> tuple[list[str], int, int]:
        """返回 (offset 之后的行, 下一个 offset, 因越界被丢弃的行数)。"""
        with self._lock:
            if not self._items:
                return [], self._next, 0
            first = self._items[0][0]
            dropped = 0
            if offset < first:
                dropped = first - offset
                offset = first
            lines = [text for index, text in self._items if index >= offset]
            return lines, self._next, dropped


# ───────────────────────────── 日志解析（成败计数） ─────────────────────────────

RE_TOTAL = re.compile(r"^数量\s*:\s*(\d+)")
RE_PROGRESS_OK = re.compile(r"^\[(\d+)/(\d+)\]\s+OK\s+(\S+)")
RE_PROGRESS_FAIL = re.compile(r"^\[(\d+)/(\d+)\]\s+(?:FAIL|JOIN-ERR)\b")
RE_SEQ_DRYRUN_OK = re.compile(r"^占位身份:\s+(\S+)")
RE_SEQ_LIVE_OK = re.compile(r"^注册完成:\s+(\S+)")
RE_SEQ_FAIL = re.compile(r"^本次失败:")


# ───────────────────────────── 注册进程管理 ─────────────────────────────

