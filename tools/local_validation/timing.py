"""本地计时与范围摘要，不收集连接、环境值或原始命令行。"""
from __future__ import annotations

from collections.abc import Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile
import time
from uuid import uuid4


@dataclass(frozen=True)
class RunSummary:
    run_id: str
    profile: str
    status: str
    exit_code: int
    started_ms: int | None = None
    ended_ms: int | None = None
    revision: str | None = None
    dirty: bool | None = None
    scopes: tuple[tuple[str, ...], ...] = ()
    filters: str | None = None


def snapshot(root: Path) -> tuple[str | None, bool | None]:
    """只保留 Git 提交和脏状态，诊断失败时继续原测试。"""
    try:
        with subprocess.Popen(
            ["git", "--no-optional-locks", "status", "--porcelain=v2", "-z", "--branch",
             "--no-ahead-behind", "--untracked-files=normal", "--ignore-submodules=none"],
            cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ) as proc:
            try:
                data, _ = proc.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                return None, None
        lines = data.split(b"\0")
        match = re.fullmatch(rb"# branch.oid ([0-9a-f]{40}|[0-9a-f]{64})", lines[0])
        if proc.returncode == 0 and match:
            return match[1].decode("ascii"), any(x and not x.startswith(b"# ") for x in lines)
    except OSError:
        pass
    return None, None


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", errors="surrogatepass")).hexdigest()


def fingerprint(args: Sequence[str]) -> tuple[tuple[tuple[str, ...], ...], str | None]:
    """按顺序记录文件、类、方法的前缀摘要，未知选择方式不参与比较。"""
    targets, filters = [], []
    values = iter(args)
    for i, value in enumerate(values):
        if i == 0 and value == "--":
            continue
        if value in {"-q", "-v", "-vv", "--disable-warnings"} or value.startswith("--tb="):
            continue
        if value == "-k":
            expression = next(values, None)
            if not expression:
                return (), None
            filters.append(expression)
            continue
        file, *parts = value.split("::")
        path = Path(file)
        if not (path.parts[:1] == ("tests",) and ".." not in path.parts and path.suffix == ".py"):
            return (), None
        if len(parts) > 4 or not all(parts):
            return (), None
        prefix = [path.as_posix(), *parts]
        targets.append(tuple(_digest("::".join(prefix[:n])) for n in range(1, len(prefix) + 1)))
    settlement = os.environ.get("SETTLEMENT_DB_TESTS") == "1"
    return tuple(targets), _digest(json.dumps([filters, settlement]))


class RunTiming:
    def __init__(self, root: Path, profile: str, enabled: bool, args: Sequence[str] = ()):
        self.started = time.monotonic()
        self.directory = root / "logs/run/diagnostics/validation"
        self.enabled = enabled
        self.profile = profile
        self.root = root
        if enabled:
            self.started_ms = time.time_ns() // 1_000_000
            self.before = snapshot(root)
            self.scopes, self.filters = fingerprint(args)
            if os.environ.get("PYTEST_ADDOPTS") or os.environ.get("PYTEST_PLUGINS"):
                self.scopes, self.filters = (), None
        self.phases = dict(scan_ms=None, queue_ms=0, probe_ms=None, pytest_process_ms=None)

    @contextmanager
    def phase(self, key: str):
        start = time.monotonic()
        try:
            yield
        finally:
            self.phases[key] = round((time.monotonic() - start) * 1000, 3)

    def finish(self, exit_code: int, status: str) -> None:
        if not self.enabled:
            return
        ended_ms = time.time_ns() // 1_000_000
        total_ms = round((time.monotonic() - self.started) * 1000, 3)
        revision, dirty = self.before
        if self.before != snapshot(self.root):
            revision, dirty = None, None
        run_id = uuid4().hex
        summary = dict(
            version=1, run_id=run_id, profile=self.profile, status=status, exit_code=exit_code,
            started_ms=self.started_ms, ended_ms=ended_ms, revision=revision, dirty=dirty,
            scopes=self.scopes, filters=self.filters,
            total_ms=total_ms, **self.phases,
        )
        staging = None
        try:
            self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.directory, delete=False
            ) as stream:
                staging = Path(stream.name)
                json.dump(summary, stream)
            os.replace(staging, self.directory / f"{run_id}.json")
            staging = None
        except OSError:
            print("计时回执无法写入，保留原验证结果", file=sys.stderr)
        finally:
            if staging is not None:
                with suppress(OSError):
                    staging.unlink()
