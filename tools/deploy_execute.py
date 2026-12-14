"""执行编排；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path
import argparse

from tools import deploy as api


def execute(args: argparse.Namespace, plan: dict) -> dict:
    source = api.Path(args.source).resolve()
    if plan.get("dirty"):
        raise api.DeployError("deployment_source_has_uncommitted_changes")
    if plan.get("checkout_commit") and api.git(source, "rev-parse", "HEAD") != plan["checkout_commit"]:
        raise api.DeployError("deployment_source_changed_during_preview")
    if plan.get("dependencies_changed") or args.interpreter:
        if args.target == "local" and not args.interpreter:
            raise api.DeployError("deployment_dependency_environment_required")
        interpreter = args.interpreter or str(source / ".venv/bin/python")
        api.check_dependency_environment(
            interpreter, api.git(source, "show", f"{plan['source_commit']}:requirements.txt"),
        )
    stamp = api.datetime.now(api.ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d-%H%M%S-%f")
    receipt_dir = source / "logs/run/deploy" / args.target / stamp
    plan["receipt"] = str(receipt_dir / "deployment.json")
    if args.target == "local" and plan["action"] == "restart":
        from tools.deploy_local import deploy_local
        from tools.release import MANIFEST_NAME, prepare_release

        release_id = stamp + "-" + plan["source_commit"][:8]
        releases = api.Path(plan["running_release"]).parent
        release = prepare_release(source, releases, release_id)
        if api.json.loads((release / MANIFEST_NAME).read_text())["source_commit"] != plan["source_commit"]:
            raise api.DeployError("deployment_source_changed_during_prepare")
        result = deploy_local(
            source=source, release=release, receipt_dir=receipt_dir, timeout=args.timeout,
            interpreter=api.Path(args.interpreter) if args.interpreter else None,
            allow_same_release=args.restart or args.http_threads is not None or bool(getattr(args, "sentinel_binary", None)),
            http_threads=args.http_threads,
            **({
                "sentinel_binary": api.Path(plan["sentinel_binary"]["path"]),
                "expected_sentinel_sha256": plan["sentinel_binary"]["sha256"],
                "expected_manager_sha256": plan["manager_sha256"],
            } if plan.get("sentinel_binary") else {}),
        )
        plan.update(result, backend_commit=plan["source_commit"])
    elif args.target == "oracle" and (
        plan["action"] != "noop" or plan["source_commit"] != plan["checkout_commit"]
    ):
        from tools.deploy_oracle import deploy_oracle

        if args.interpreter:
            raise api.DeployError("deployment_oracle_environment_requires_service_update")
        result = deploy_oracle(
            source=source, revision=plan["source_commit"], receipt_dir=receipt_dir,
            timeout=args.timeout, action=plan["action"],
        )
        plan.update(result)
        if plan["action"] == "restart":
            plan["backend_commit"] = plan["source_commit"]
        plan["checkout_commit"] = api.git(source, "rev-parse", "HEAD")
        if plan["checkout_commit"] != plan["source_commit"]:
            raise api.DeployError("deployment_source_changed_during_acceptance")
        identity = api.oracle_identity()
        if result.get("service_pid") and identity["pid"] != result["service_pid"]:
            raise api.DeployError("deployment_process_changed_during_acceptance")
        if result.get("worker_pid") and identity.get("roles", {}).get("worker", {}).get("pid") != result["worker_pid"]:
            raise api.DeployError("deployment_process_changed_during_acceptance")
        plan.update(identity)
    if not plan.get("http", {}).get("ok"):
        plan["http"] = api.verify_http(args.base_url, timeout=args.timeout)
    plan.update(ok=True, finished_at=stamp)
    api.save_receipt(receipt_dir / "deployment.json", plan)
    api.save_receipt(source / f"logs/run/deploy/{args.target}/last-success.json", plan)
    return plan
