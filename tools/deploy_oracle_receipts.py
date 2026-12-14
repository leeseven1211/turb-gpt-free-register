"""回执备份与代码恢复；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path

from tools import deploy_oracle as api


def _file_hash(path: Path) -> str | None:
    if not path.is_file():
        return None
    return api.hashlib.sha256(path.read_bytes()).hexdigest()


def _backup_receipt(*, source: Path, receipt_dir: Path, old_commit: str, topology: str = "combined") -> None:
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_dir.chmod(0o700)
    archive = receipt_dir / "source-before.tar"
    result = api.subprocess.run(
        ["git", "-C", str(source), "archive", "--format=tar", "-o", str(archive), old_commit],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode:
        raise api.DeployError("无法保存部署前源码备份")
    archive.chmod(0o600)
    manager = receipt_dir / "manager-config.txt"
    if topology == "split":
        units_text = "\n\n".join(
            api._systemctl("cat", unit) for unit in (api.WEB_SERVICE_NAME, api.WORKER_SERVICE_NAME)
        )
    else:
        units_text = api._systemctl("cat", api.SERVICE_NAME)
    manager.write_text(units_text, encoding="utf-8")
    manager.chmod(0o600)


def _restore_old_tree(*, source: Path, old_commit: str, target: str) -> str | None:
    """仅对未被并发修改的 checkout 应用反向补丁并留下恢复提交。"""
    if api._git(source, "rev-parse", "HEAD") != target:
        return None
    if api._git(source, "status", "--porcelain", "--untracked-files=all"):
        return None
    if target == old_commit:
        return old_commit
    old_tree = api._git(source, "rev-parse", f"{old_commit}^{{tree}}")
    patch = api.subprocess.run(
        ["git", "-C", str(source), "diff", "--binary", target, old_commit],
        capture_output=True,
        timeout=60,
    )
    if patch.returncode:
        return None
    applied = api.subprocess.run(
        ["git", "-C", str(source), "apply", "--index"],
        input=patch.stdout,
        capture_output=True,
        timeout=60,
    )
    if applied.returncode or api._git(source, "write-tree") != old_tree:
        return None
    commit = api.subprocess.run(
        [
            "git",
            "-C",
            str(source),
            "-c",
            "user.name=turb-deploy",
            "-c",
            "user.email=turb-deploy@localhost",
            "commit",
            "--no-verify",
            "-m",
            "fix(deploy): 恢复 Oracle 发布前代码",
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if commit.returncode:
        return None
    restored = api._git(source, "rev-parse", "HEAD")
    return restored if api._git(source, "rev-parse", "HEAD^{tree}") == old_tree else None


def _write_receipt(receipt_dir: Path, receipt: dict) -> None:
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_dir.chmod(0o700)
    path = receipt_dir / "deployment-receipt.json"
    path.write_text(api.json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    path.chmod(0o600)


def _event(receipt: dict, name: str, **details: object) -> None:
    receipt["events"].append(
        {
            "at": api.datetime.now(api.ZoneInfo("Asia/Shanghai")).isoformat(),
            "event": name,
            **details,
        }
    )
