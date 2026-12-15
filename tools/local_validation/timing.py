"""仅记录阶段耗时和结果，不收集连接、环境值或命令行。"""
from __future__ import annotations

from contextlib import contextmanager, suppress
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
import time
from uuid import uuid4


class RunTiming:
    def __init__(self, root: Path, profile: str, enabled: bool):
        self.started = time.monotonic()
        self.directory = root / "logs/run/diagnostics/validation"
        self.enabled = enabled
        self.profile = profile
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
        run_id = uuid4().hex
        summary = dict(
            version=1, run_id=run_id, profile=self.profile, status=status, exit_code=exit_code,
            total_ms=round((time.monotonic() - self.started) * 1000, 3), **self.phases,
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
