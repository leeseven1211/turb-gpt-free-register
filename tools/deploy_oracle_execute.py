"""切换与失败恢复编排；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path

from tools import deploy_oracle as api


def deploy_oracle(
    *,
    source: Path,
    revision: str,
    receipt_dir: Path,
    timeout: float = 180,
    action: str = "restart",
    topology: str | None = None,
) -> dict:
    """在 Oracle 当前 checkout 上执行受控快进部署并返回脱敏回执。"""
    if action not in {"restart", "static", "noop"}:
        raise api.DeployOracleError("action 必须是 restart、static 或 noop", "invalid_action")
    source = api.Path(source).resolve()
    receipt_dir = api.Path(receipt_dir)
    active_topology = "combined"
    receipt: dict = {
        "action": action,
        "source": str(source),
        "topology": active_topology,
        "service": api.SERVICE_NAME,
        "revision": revision,
        "engine_receipt": str(receipt_dir / "deployment-receipt.json"),
        "restarted": False,
        "events": [],
    }
    service_may_be_stopped = False
    merged = False
    recovery_done = False
    migrations_pending = False
    try:
        api._write_receipt(receipt_dir, receipt)
        env_hash = api._file_hash(source / ".env")
        if api._git(source, "status", "--porcelain", "--untracked-files=all"):
            raise api.DeployOracleError("Oracle 工作区不干净，拒绝部署", "dirty_worktree")
        old_commit = api._git(source, "rev-parse", "HEAD")
        receipt["old_commit"] = old_commit
        try:
            target = api._git(source, "rev-parse", "--verify", f"{revision}^{{commit}}")
        except api.DeployOracleError as error:
            raise api.DeployOracleError("目标 revision 不存在或不是提交", "revision_invalid") from error
        try:
            api._git(source, "merge-base", "--is-ancestor", "HEAD", target)
        except api.DeployOracleError as error:
            raise api.DeployOracleError("目标提交不可快进", "not_fast_forward") from error
        changed = [path for path in api._git(source, "diff", "--name-only", "HEAD", target).splitlines() if path]
        if action in {"static", "noop"} and any(
            not api._no_restart_path(path) for path in changed
        ):
            raise api.DeployOracleError(
                "静态或 noop 部署只能包含静态资源、文档、测试和部署工具",
                "runtime_change",
            )
        if ".env" in changed:
            raise api.DeployOracleError("目标提交包含 .env 变更，拒绝部署", "env_change")
        active_topology = topology or api._detect_topology()
        receipt["topology"] = active_topology
        if active_topology == "split":
            receipt["services"] = dict(api.SPLIT_SERVICES)
            receipt.pop("service", None)
        receipt["target_commit"] = target
        receipt["changed_paths"] = changed
        if active_topology == "split":
            api._backup_receipt(source=source, receipt_dir=receipt_dir, old_commit=old_commit, topology="split")
        else:
            api._backup_receipt(source=source, receipt_dir=receipt_dir, old_commit=old_commit)
        api._event(receipt, "部署前检查通过", old_commit=old_commit, target_commit=target, topology=active_topology)
        api._write_receipt(receipt_dir, receipt)

        if action == "restart":
            running = api._running_roles(source, active_topology)
            api._wait_for_idle(source, timeout, running)
            if running != api._running_roles(source, active_topology):
                raise api.DeployError("排空期间现役角色发生变化", "idle_running_environment_changed")
            service_may_be_stopped = True
            if active_topology == "split":
                api._stop_and_verify(timeout=timeout, topology="split")
            else:
                api._stop_and_verify(timeout=timeout)
            api._require_idle(source, running)
        if api._git(source, "rev-parse", "HEAD") != old_commit or api._git(
            source, "status", "--porcelain", "--untracked-files=all"
        ):
            raise api.DeployOracleError("排空期间源码树发生变化，拒绝合并", "checkout_changed")
        api._git(source, "merge", "--ff-only", target)
        merged = True
        if api._file_hash(source / ".env") != env_hash:
            raise api.DeployError("部署意外修改了 .env")
        if action in {"static", "noop"}:
            statuses = api._service_health(timeout=min(10, timeout))
            receipt["http"] = api._http_evidence(statuses)
            if not receipt["http"]["ok"]:
                raise api.DeployOracleError("不重启部署后的现有服务健康检查失败", "health_check")
        else:
            migrations_pending = True
            migrations = api._migrate_target(source, active_topology, timeout)
            migrations_pending = False
            if migrations:
                receipt["diagnostic_migrations"] = migrations
            if active_topology == "split":
                started = api._start_and_verify(source=source, expected=target, timeout=timeout, topology="split")
            else:
                started = api._start_and_verify(source=source, expected=target, timeout=timeout)
            receipt.update(
                restarted=True,
                backend_commit=target,
                http=started["http"],
                service_pid=started["pid"],
                runtime=started["runtime"],
            )
            if "worker_pid" in started:
                receipt["worker_pid"] = started["worker_pid"]
            if "roles" in started:
                receipt["roles"] = started["roles"]
        receipt["status"] = "succeeded"
        api._event(receipt, "Oracle 部署完成", commit=target)
        api._write_receipt(receipt_dir, receipt)
        return receipt
    except Exception as error:
        receipt["status"] = "failed"
        receipt["error"] = type(error).__name__
        receipt["reason"] = str(error)[:240]
        if merged and action == "restart":
            receipt["code_restored"] = False
            receipt["manual_restore_required"] = True
            restored = None
            try:
                if active_topology == "split":
                    api._stop_and_verify(timeout=timeout, topology="split")
                else:
                    api._stop_and_verify(timeout=timeout)
                restored = api._restore_old_tree(
                    source=source, old_commit=receipt["old_commit"], target=receipt["target_commit"]
                )
                # checkout 已提前快进时，恢复同一目标不能作为迁移失败后的回退。
                if restored and (not migrations_pending or restored != receipt["target_commit"]):
                    receipt["code_restored"] = True
                    receipt["restored_commit"] = restored
                    if active_topology == "split":
                        api._start_and_verify(source=source, expected=restored, timeout=timeout, topology="split")
                    else:
                        api._start_and_verify(source=source, expected=restored, timeout=timeout)
                    receipt["manual_restore_required"] = False
                    receipt["recovery_start"] = "restored_and_started"
                    recovery_done = True
            except Exception:
                pass
        if action == "restart" and service_may_be_stopped:
            receipt["recovery_attempted"] = True
            if not recovery_done and (not migrations_pending or receipt.get("code_restored")):
                try:
                    if active_topology == "split":
                        api._start_and_verify(
                            source=source,
                            expected=api._git(source, "rev-parse", "HEAD"),
                            timeout=timeout,
                            topology="split",
                        )
                    else:
                        api._systemctl("start", api.SERVICE_NAME, timeout=min(timeout, 60))
                    receipt["recovery_start"] = "attempted"
                except Exception:
                    receipt["recovery_start"] = "failed"
        api._event(receipt, "部署未完成", error=receipt["error"])
        api._write_receipt(receipt_dir, receipt)
        if isinstance(error, api.DeployError):
            raise
        raise api.DeployError(f"部署失败: {type(error).__name__}") from error
