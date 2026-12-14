#!/usr/bin/env python3
"""预览或执行本地、Oracle 的定向部署，默认不修改服务。"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import plistlib
import re
import shlex
import subprocess
import sys
import time
from urllib.request import urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
ORACLE_SOURCE = "/srv/apps/turb-gpt-free-register"
LABELS = {"web": "com.leeseven.turb-console-webui", "worker": "com.leeseven.turb-console-worker"}
sys.path.insert(0, str(ROOT))
if __name__ == "__main__":
    sys.modules["tools.deploy"] = sys.modules[__name__]

from tools.deploy_files import DEPLOY_TOOL_PATHS


class DeployError(RuntimeError):
    """只输出稳定错误分类，不附带进程环境或凭据。"""


from tools.deploy_plan import (
    git,
    classify_changes,
    read_state,
    local_layout,
    local_manager_hashes,
    _systemd_main_pid,
    oracle_identity,
    build_plan,
)
from tools.deploy_transport import (
    verify_http,
    remote_command,
    dispatch_oracle,
    save_receipt,
    check_dependency_environment,
)
from tools.deploy_execute import (
    execute
)

def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument("target", choices=("local", "oracle"), help="两端独立部署")
    value.add_argument("--apply", action="store_true", help="执行预览中的动作，默认只读")
    value.add_argument("--check", action="store_true", help="只检查健康；可热加载配置由现有 observer 应用")
    value.add_argument("--restart", action="store_true", help="启动环境或需重启配置变化时显式重启")
    value.add_argument("--source", help="目标端源码根目录；Oracle 路径在远端解释")
    value.add_argument("--revision", help="目标端已有的提交；Oracle 只允许快进合并，默认该端 HEAD")
    value.add_argument("--interpreter", help="依赖变化时指定已准备好的本地包外 Python 环境")
    value.add_argument("--http-threads", type=int, help="显式设置本地 Web HTTP 线程数并重启")
    value.add_argument("--sentinel-binary", help="本地重启时使用已准备好的包外原生二进制绝对路径")
    value.add_argument("--host", default="oracle", help="Oracle SSH 别名")
    value.add_argument("--base-url", default="http://127.0.0.1:8000")
    value.add_argument("--timeout", type=float, default=180, help="等待空闲和启动的秒数")
    value.add_argument("--on-host", action="store_true", help=argparse.SUPPRESS)
    return value


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise DeployError("deployment_timeout_invalid")
        if args.sentinel_binary is not None:
            if args.target != "local":
                raise DeployError("deployment_sentinel_binary_local_only")
            if args.check:
                raise DeployError("deployment_sentinel_binary_check_conflict")
        if args.http_threads is not None:
            if args.target != "local":
                raise DeployError("deployment_http_threads_local_only")
            if not 1 <= args.http_threads <= 128:
                raise DeployError("deployment_http_threads_invalid")
        if args.target == "oracle" and args.interpreter:
            raise DeployError("deployment_oracle_environment_requires_service_update")
        if args.target == "oracle" and not args.on_host:
            return dispatch_oracle(args)
        args.source = args.source or str(ROOT)
        if args.check:
            result = {"target": args.target, "action": "check", **verify_http(args.base_url, timeout=args.timeout)}
        else:
            result = build_plan(args)
            if args.apply:
                result = execute(args, result)
            else:
                result["preview"] = True
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        detail = str(exc)
        code = detail if isinstance(exc, RuntimeError) and re.fullmatch(r"[a-z][a-z0-9_]+", detail) else (
            "deployment_" + type(exc).__name__
        )
        failure = {"ok": False, "target": args.target, "error_code": code}
        if args.apply and (args.target == "local" or args.on_host) and Path(args.source or ROOT).is_dir():
            plan = locals().get("result", {})
            stamp = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d-%H%M%S-%f")
            receipt = Path(plan.get("receipt") or (
                Path(args.source or ROOT) / f"logs/run/deploy/{args.target}/{stamp}/deployment.json"
            ))
            try:
                save_receipt(receipt, {**plan, **failure})
                failure["receipt"] = str(receipt)
            except OSError:
                failure["receipt_error"] = "deployment_receipt_write_failed"
        print(json.dumps(failure, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
