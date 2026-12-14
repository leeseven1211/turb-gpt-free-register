"""预览与版本身份；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path
import argparse

from tools import deploy as api


def git(source: Path, *arguments: str) -> str:
    result = api.subprocess.run(
        ["git", "-C", str(source), *arguments], capture_output=True, text=True, timeout=20,
    )
    if result.returncode:
        raise api.DeployError("deployment_git_failed")
    return result.stdout.strip()


def classify_changes(paths: list[str], *, fixed_release: bool) -> str:
    """仅忽略明确不会被生产进程执行的文件，其余按实际运行布局处理。"""
    runtime = [
        path for path in paths
        if not (
            path.endswith(".md")
            or path.startswith(("docs/", "tests/", ".github/", ".codex/", "frontend/"))
            or path in api.DEPLOY_TOOL_PATHS
            or path in {
                ".gitignore", "requirements.in", "requirements-dev.txt", "requirements-dev.in",
            }
        )
    ]
    if not runtime:
        return "noop"
    if not fixed_release and all(path.startswith("webui/static/") for path in runtime):
        return "static"
    return "restart"


def read_state(source: Path, target: str) -> dict:
    try:
        value = api.json.loads((source / f"logs/run/deploy/{target}/last-success.json").read_text())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def local_layout() -> dict:
    configs = {
        role: api.plistlib.loads((api.Path.home() / f"Library/LaunchAgents/{label}.plist").read_bytes())
        for role, label in api.LABELS.items()
    }
    roots = {str(api.Path(value["WorkingDirectory"]).resolve()) for value in configs.values()}
    interpreters = {value["ProgramArguments"][0] for value in configs.values()}
    if len(roots) != 1 or len(interpreters) != 1:
        raise api.DeployError("deployment_local_roles_mismatch")
    release = api.Path(roots.pop())
    from tools.release import check_release

    report = check_release(release)
    return {
        "backend_commit": report["source_commit"], "running_release": str(release),
        "interpreter": interpreters.pop(),
    }


def local_manager_hashes() -> dict[str, str]:
    from tools.deploy_local import manager_hashes

    return manager_hashes()


def _systemd_main_pid(unit: str) -> int:
    result = api.subprocess.run(
        ["systemctl", "show", unit, "--property=MainPID", "--value"],
        capture_output=True, text=True, timeout=10,
    )
    if result.returncode or not result.stdout.strip().isdigit():
        raise api.DeployError("deployment_manager_unavailable")
    return int(result.stdout.strip())


def oracle_identity() -> dict:
    from core.runtime.role_launcher import inspect_process
    from tools.deploy_oracle import SERVICE_NAME, SPLIT_SERVICES, _detect_topology

    topology = _detect_topology()
    if topology == "split":
        roles: dict[str, dict] = {}
        for role, unit in SPLIT_SERVICES.items():
            pid = api._systemd_main_pid(unit)
            process = inspect_process(pid)
            roles[role] = {
                "service": unit,
                "pid": pid,
                "process_start": process.process_start if process else None,
            }
        return {
            "topology": "split",
            "pid": roles["web"]["pid"],
            "process_start": roles["web"]["process_start"],
            "roles": roles,
        }
    pid = api._systemd_main_pid(SERVICE_NAME)
    process = inspect_process(pid)
    return {
        "topology": "combined",
        "pid": pid,
        "process_start": process.process_start if process else None,
    }


def build_plan(args: argparse.Namespace) -> dict:
    source = api.Path(args.source).resolve()
    head = api.git(source, "rev-parse", "HEAD")
    revision = api.git(source, "rev-parse", "--verify", f"{args.revision or head}^{{commit}}")
    dirty = bool(api.git(source, "status", "--porcelain", "--untracked-files=no"))
    layout = api.local_layout() if args.target == "local" else {}
    previous = api.read_state(source, args.target)
    if args.target == "local":
        if revision != head:
            raise api.DeployError("deployment_local_requires_source_head")
        backend = layout["backend_commit"]
    else:
        identity = api.oracle_identity()
        topology = identity.get("topology") or "combined"
        if topology == "split":
            current_roles = identity.get("roles") or {}
            previous_roles = previous.get("roles") or {}
            known = all(
                previous_roles.get(role, {}).get("pid") == current_roles.get(role, {}).get("pid")
                and previous_roles.get(role, {}).get("process_start") == current_roles.get(role, {}).get("process_start")
                and current_roles.get(role, {}).get("process_start") is not None
                and bool(current_roles.get(role, {}).get("pid"))
                for role in ("web", "worker")
            )
            backend = previous.get("backend_commit") if known else None
            web_pid = current_roles.get("web", {}).get("pid")
            worker_pid = current_roles.get("worker", {}).get("pid")
            if not known and web_pid and worker_pid:
                from tools.deploy_oracle import _runtime_probe, _web_process_probe

                try:
                    worker_evidence = _runtime_probe(source, head, worker_pid)
                    _web_process_probe(source, head, web_pid)
                    if worker_evidence.get("runtime", {}).get("ok") is True:
                        backend = head
                        layout["version_evidence"] = "持久运行记录与 Web/Worker 双进程身份均匹配"
                except (RuntimeError, OSError, ValueError, api.subprocess.SubprocessError):
                    pass
        else:
            known = (
                previous.get("pid") == identity["pid"]
                and previous.get("process_start") == identity["process_start"]
                and identity["process_start"] is not None
            )
            backend = previous.get("backend_commit") if known else None
            if not known and identity["pid"]:
                from tools.deploy_oracle import _runtime_probe

                try:
                    evidence = _runtime_probe(source, head, identity["pid"])
                    if evidence.get("runtime", {}).get("ok") is True:
                        backend = head
                        layout["version_evidence"] = "持久运行记录的提交、PID及进程启动身份均匹配"
                except (RuntimeError, OSError, ValueError, api.subprocess.SubprocessError):
                    pass
        layout.update(identity)
        result = api.subprocess.run(
            ["git", "-C", str(source), "merge-base", "--is-ancestor", head, revision],
            capture_output=True, timeout=10,
        )
        if result.returncode:
            raise api.DeployError("deployment_non_fast_forward")
    # 有已核对的回执时使用已发布文件版本，避免静态热更新后重复部署相同产物。
    comparison = (previous.get("source_commit") if args.target == "oracle" and known else backend) or head
    changed = api.git(source, "diff", "--name-only", "--no-renames", comparison, revision).splitlines()
    pending = api.git(source, "diff", "--name-only", "--no-renames", head, revision).splitlines()
    action = api.classify_changes(changed, fixed_release=args.target == "local")
    http_threads = getattr(args, "http_threads", None)
    sentinel_binary = getattr(args, "sentinel_binary", None)
    if args.restart or http_threads is not None or sentinel_binary is not None or args.target == "oracle" and backend is None:
        action = "restart"
    dependency_paths = changed if backend else pending
    dependencies_changed = "requirements.txt" in dependency_paths
    plan = {
        "target": args.target, "source_commit": revision, "checkout_commit": head,
        "backend_commit": backend, "action": action, "changed_paths": changed,
        "pending_paths": pending, "dirty": dirty, "dependencies_changed": dependencies_changed,
        "frontend_build": "使用已提交的前端产物，部署阶段不重复构建",
        **layout,
    }
    if http_threads is not None:
        plan["http_threads"] = http_threads
    if sentinel_binary is not None:
        if args.target != "local":
            raise api.DeployError("deployment_sentinel_binary_local_only")
        from tools.deploy_local import sentinel_binary_identity

        plan["sentinel_binary"] = sentinel_binary_identity(api.Path(sentinel_binary))
        plan["manager_sha256"] = api.local_manager_hashes()
    if args.target == "oracle" and backend is None:
        plan["reason"] = "尚无法核对当前进程的运行版本，执行时需重启建立版本基线"
    return plan
