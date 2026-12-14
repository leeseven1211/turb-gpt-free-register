"""代理真实进程验收的工件协议与源码证据。"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / 'tests/operations/test_proxy_process_reconciliation.py'
WINDOWS = ("child_released", "child_expires", "resource_confirmed")
_RETAINED_PROCESS_FIXTURES = {}

def _write(path, value):
    path = Path(path)
    temporary = path.with_suffix(".writing")
    temporary.write_text(json.dumps(value, sort_keys=True, default=str), encoding="utf-8")
    temporary.replace(path)


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _wait_file(path, *, timeout=25.0, process=None):
    deadline = time.monotonic() + timeout
    while not Path(path).exists():
        if process is not None and process.poll() is not None:
            raise AssertionError(f"owned child exited {process.returncode} before {Path(path).name}")
        if time.monotonic() >= deadline:
            raise AssertionError(f"owned child did not reach {Path(path).name}")
        time.sleep(.025)
    return _read(path)


def _sources():
    paths = (
        ENTRY, *sorted((ROOT / "tests/operations").glob("proxy_process_*.py")),
        ROOT / "tests/storage_support/operations_proxy_process.py",
        ROOT / "tests/operations/support_proxy_process.py", ROOT / "core/operations/proxy_resources.py",
        ROOT / "core/storage/operations/settlements.py",
        ROOT / "core/storage/operations/permits.py",
        ROOT / "core/storage/proxy/pool.py",
    )
    return {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
