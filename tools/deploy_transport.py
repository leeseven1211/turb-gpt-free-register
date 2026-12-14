"""远端传输与验收；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path
import argparse

from tools import deploy as api


def verify_http(base_url: str, *, timeout: float) -> dict:
    from tools.check_startup import check_startup

    deadline = api.time.monotonic() + timeout
    while True:
        probes = check_startup(base_url, timeout=min(3, timeout))
        if all(probe.ok for probe in probes):
            try:
                with api.urlopen(f"{base_url.rstrip('/')}/login", timeout=min(3, timeout)) as response:
                    if response.status == 200:
                        return {"ok": True, "paths": ["/healthz", "/readyz", "/login"]}
            except OSError:
                pass
        if api.time.monotonic() >= deadline:
            raise api.DeployError("deployment_http_not_ready")
        api.time.sleep(min(1, max(0, deadline - api.time.monotonic())))


def remote_command(host: str, source: str, arguments: list[str]) -> list[str]:
    if not api.re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@-]*", host):
        raise api.DeployError("deployment_ssh_host_invalid")
    # 普通工具模块写入临时载荷目录后经正常 import 载入，旧 checkout 保持原样。
    bootstrap = """
import importlib, json, sys, tempfile
from pathlib import Path
bundle = json.load(sys.stdin)
source = sys.argv[sys.argv.index('--source') + 1]
sys.path.insert(0, source)
import tools
payload_root = Path(tempfile.mkdtemp(prefix='turb-deploy-'))
files = {
    'tools/deploy.py': bundle['main'],
    'tools/deploy_oracle.py': bundle['oracle'],
    'core/storage/maintenance/deployment_probe.py': bundle['storage_probe'],
    **bundle['storage_modules'],
    **bundle['tool_modules'],
}
written = []
directories = set()
try:
    for relative, content in files.items():
        path = payload_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        written.append(path)
        directories.update(parent for parent in path.parents if parent.is_relative_to(payload_root))
    tools.__path__.insert(0, str(payload_root / 'tools'))
    module = importlib.import_module('tools.deploy')
    module.ROOT = Path(source)
    raise SystemExit(module.main(sys.argv[1:]))
finally:
    for path in written:
        path.unlink()
    for directory in sorted(directories, key=lambda value: len(value.parts), reverse=True):
        directory.rmdir()
"""

    return [
        "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host,
        api.shlex.join([source + "/.venv/bin/python", "-B", "-c", bootstrap, *arguments]),
    ]


def dispatch_oracle(args: argparse.Namespace) -> int:
    source = args.source or api.ORACLE_SOURCE
    arguments = [
        "oracle", "--on-host", "--source", source, "--timeout", str(args.timeout),
        "--base-url", args.base_url,
    ]
    for name in ("apply", "check", "restart"):
        if getattr(args, name):
            arguments.append("--" + name)
    if args.revision:
        arguments += ["--revision", args.revision]
    payload = oracle_payload()

    try:
        result = api.subprocess.run(
            api.remote_command(args.host, source, arguments), input=api.json.dumps(payload),
            # 含等待空闲、停止、启动和失败恢复，不能在服务恢复中途截断 SSH。
            text=True, capture_output=True, timeout=args.timeout * 5 + 180,
        )
    except api.subprocess.TimeoutExpired:
        raise api.DeployError("deployment_ssh_timeout_check_remote_receipt") from None
    if result.stdout:
        print(result.stdout, end="")
    # SSH 或远端 Python 的原始 stderr 可能包含环境和日志，只返回稳定分类。
    if result.returncode and not result.stdout:
        raise api.DeployError("deployment_ssh_failed")
    return result.returncode


def save_receipt(path: Path, value: dict) -> None:
    from core.runtime.role_launcher import atomic_json

    atomic_json(path, value)


def check_dependency_environment(interpreter: str, requirements: str) -> None:
    """验证目标环境的实际版本；部署工具不原地升级现役 venv。"""
    probe = """
import importlib.metadata as metadata
import json, sys
try:
    from packaging.requirements import Requirement
except ImportError:
    from pip._vendor.packaging.requirements import Requirement
missing = []
for line in json.load(sys.stdin).splitlines():
    line = line.strip()
    if not line or line.startswith('#'):
        continue
    requirement = Requirement(line.split(' #', 1)[0])
    if requirement.marker and not requirement.marker.evaluate():
        continue
    try:
        version = metadata.version(requirement.name)
    except metadata.PackageNotFoundError:
        missing.append(requirement.name)
        continue
    if version not in requirement.specifier:
        missing.append(requirement.name)
sys.exit(bool(missing))
"""
    result = api.subprocess.run(
        [interpreter, "-B", "-c", probe], input=api.json.dumps(requirements),
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode:
        raise api.DeployError("deployment_dependency_environment_mismatch")


def oracle_payload():
    tool_names = (
        "deploy_plan", "deploy_transport", "deploy_execute", "deploy_files",
        "deploy_oracle_manager", "deploy_oracle_drain", "deploy_oracle_runtime",
        "deploy_oracle_environment", "deploy_oracle_receipts", "deploy_oracle_execute",
    )
    return {
        "main": api.Path(api.__file__).read_text(encoding="utf-8"),
        "oracle": (api.ROOT / "tools/deploy_oracle.py").read_text(encoding="utf-8"),
        "storage_probe": (api.ROOT / "core/storage/maintenance/deployment_probe.py").read_text(encoding="utf-8"),
        "storage_modules": {
            "core/storage/maintenance/connection_target_probe.py": (
                api.ROOT / "core/storage/maintenance/connection_target_probe.py"
            ).read_text(encoding="utf-8"),
        },
        "tool_modules": {
            f"tools/{name}.py": (api.ROOT / "tools" / f"{name}.py").read_text(encoding="utf-8")
            for name in tool_names
        },
    }
