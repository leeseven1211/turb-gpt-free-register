"""本地 launchd release 切换工具。

模块导入只加载标准库和 release 校验函数；实际部署阶段才读取现役
plist，并按 plist 中的运行配置执行只读排空检查。
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

from tools.release import check_release as _check_release

LABELS = {
    "web": "com.leeseven.turb-console-webui",
    "worker": "com.leeseven.turb-console-worker",
}
ROLES = ("web", "worker")
MANAGER_DIR = Path.home() / "Library" / "LaunchAgents"
DOMAIN = f"gui/{os.getuid()}"
STOP_FLAGS = ("http_stop_incomplete", "后台排空未完成", "后台收尾失败")
REQUIRED_COUNTS = {
    "accepted", "active", "active_batches", "pending_owner_releases",
    "legacy_release_pending", "legacy_release_inflight", "legacy_renewal_pending",
    "registration_pending", "settlement_pending", "resource_pending",
    "permit_pending", "compensation_inflight", "unpersisted", "callback_active",
    "registered", "unverified_scan_pending",
}


class DeployLocalError(RuntimeError):
    """部署失败，字符串内容是稳定错误码。"""

    def __init__(self, code: str, *, receipt: str | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.receipt = receipt


DeployError = DeployLocalError


from tools.deploy_local_artifacts import (
    _fail,
    _run_command,
    _inspect_process,
    _manager_path,
    sentinel_binary_identity,
    manager_hashes,
    _atomic_write,
    _retarget_plist,
)
from tools.deploy_local_runtime import (
    _current_identity,
    _loaded_pid,
    _identity_matches,
    _port,
    _listener_pids,
    _launchd_environment,
    _role_executions,
    _idle_snapshot,
    _readiness,
    _migrate_target,
)
from tools.deploy_local_execute import (
    _Deployment
)

def deploy_local(
    *,
    source: Path,
    release: Path,
    receipt_dir: Path,
    timeout: float = 180,
    interpreter: Path | None = None,
    allow_same_release: bool = False,
    http_threads: int | None = None,
    sentinel_binary: Path | None = None,
    expected_sentinel_sha256: str | None = None,
    expected_manager_sha256: dict[str, str] | None = None,
) -> dict[str, Any]:
    """切换本机 launchd 固定 release，并在失败时恢复原 plist。"""
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        _fail("timeout_invalid")
    task = _Deployment(
        source=Path(source), release=Path(release), receipt_dir=Path(receipt_dir),
        timeout=float(timeout), interpreter=Path(interpreter) if interpreter is not None else None,
        allow_same_release=allow_same_release,
        http_threads=http_threads,
        sentinel_binary=Path(sentinel_binary) if sentinel_binary is not None else None,
        expected_sentinel_sha256=expected_sentinel_sha256,
        expected_manager_sha256=expected_manager_sha256,
    )
    try:
        return task.run()
    except BaseException as exc:
        rollback = {"ok": True, "errors": []}
        if task.touched or task.bootstrapped:
            task.deadline = max(task.deadline, time.monotonic() + 60)
            try:
                rollback = task._rollback()
            except BaseException:
                rollback = {"ok": False, "errors": ["rollback_exception"]}
        if isinstance(exc, DeployLocalError):
            error = exc
        else:
            error = DeployLocalError(type(exc).__name__)
        try:
            receipt = task._write_receipt({
                "ok": False,
                "status": "failed",
                "release": task.target or None,
                "previous_release": task.previous or None,
                "error_code": error.code,
                "rollback": rollback,
                **({"sentinel_binary": task.sentinel_identity} if task.sentinel_identity else {}),
            })
            error.receipt = str(receipt)
        except BaseException:
            pass
        raise error from exc
