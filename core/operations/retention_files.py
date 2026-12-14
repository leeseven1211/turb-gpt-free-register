"""按归档回执清理原生日志和过期归档文件。"""
from __future__ import annotations
import os
import stat
import time
from pathlib import Path
from core.operations import run_log as task_run_log, log_archive

def remove_expired_archives(
    *, retention_days: int, archive_root: Path | None = None,
) -> int:
    """Remove expired managed archives one file at a time."""
    from core.operations import retention as owner
    import fcntl

    days = int(retention_days or 0)
    if days <= 0:
        return 0
    root = Path(archive_root or owner._ARCHIVE_ROOT)
    if not root.exists():
        return 0
    cutoff = time.time() - days * 86400
    removed = 0
    for path in root.glob("task-center-*.json.gz"):
        if not owner._ARCHIVE_NAME.fullmatch(path.name):
            continue
        try:
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_mtime >= cutoff:
                continue
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked = os.fstat(fd)
                if owner._identity(locked) == owner._identity(info):
                    removed += owner._unlink_if_unchanged(path, owner._identity(locked))
            finally:
                os.close(fd)
        except (BlockingIOError, FileNotFoundError):
            continue
        except OSError:
            owner.logger.warning("[TaskCenterRetention] archive removal failed: %s", path, exc_info=True)
    return removed


def remove_native_task_logs(log_files, *, archive=None) -> int:
    """仅凭已回读归档的清单删除版本未变化的原生日志；旧回执保留文件。"""
    from core.operations import retention as owner
    root = task_run_log._TASK_LOG_ROOT.resolve()
    entries = {str(entry.get('log_file')): entry for entry in log_archive.receipt_entries(archive)
               if isinstance(entry, dict) and entry.get('available') is True}
    removed = 0
    for raw_path in log_files or ():
        entry = entries.get(str(raw_path))
        if entry is None:
            continue
        try:
            path = task_run_log.resolve_path(raw_path).resolve()
        except (OSError, ValueError):
            continue
        if path.name != "run.jsonl" or root not in path.parents:
            continue
        try:
            log_archive.validate_entry(entry)
            if path.is_file():
                # 摘要核验后在实际 unlink 前再核对一次版本，拒绝中途追加或替换。
                if log_archive.file_version(path.stat()) != entry.get('source_version'):
                    continue
                path.unlink()
                removed += 1
        except (OSError, log_archive.LogSnapshotChanged):
            owner.logger.warning("[TaskCenterRetention] native log removal failed: %s", path, exc_info=True)
            continue
        for directory in (path.parent, path.parent.parent, path.parent.parent.parent):
            if directory == root or root not in directory.parents:
                break
            try:
                directory.rmdir()
            except OSError:
                break
    return removed


