"""退役归档的安全目录、文件身份和持有句柄。"""
from __future__ import annotations

from contextlib import contextmanager


def _roots():
    from config.env_loader import dotenv_loading_disabled
    testing = "unittest" in owner.sys.modules or owner.os.getenv("PYTEST_CURRENT_TEST") or owner.os.getenv("TURB_TEST_DATABASE_LABEL")
    # 测试/禁用 dotenv 时绝不回落到源码目录中的真实 logs。
    roots = []
    if not (testing or dotenv_loading_disabled()) or owner.os.getenv("TASK_RUN_LOG_ROOT") or owner.os.getenv("TURB_RUNTIME_DIR"):
        roots.append(owner.task_log_root())
    roots.extend(owner.legacy_log_roots())
    return tuple(dict.fromkeys(root.resolve() / "task-center-archives" for root in roots))


def _allowed_path(raw):
    path = owner.Path(raw)
    if not path.is_absolute() or ".." in path.parts or not owner._NAME.fullmatch(path.name) or path.parent not in owner._roots():
        raise ValueError("retired_features_archive_path: 归档不在允许目录或文件名无效")
    try:
        if not owner.stat.S_ISDIR(path.parent.lstat().st_mode):
            raise ValueError("retired_features_archive_path: 归档目录不能是符号链接")
        info = path.lstat()
        if not owner.stat.S_ISREG(info.st_mode):
            raise ValueError("retired_features_archive_path: 归档必须是普通文件")
    except FileNotFoundError:
        pass
    return path


def _version(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_mode, info.st_uid, info.st_gid]


class _ArchiveMissing(FileNotFoundError):
    """只有首次打开时已缺失的归档可以作为幂等完成处理。"""


def _open_directory(path):
    # 从 / 逐级 NOFOLLOW 打开，不能让祖先目录的符号链接替换绕过允许根校验。
    descriptor = owner.os.open("/", owner.os.O_RDONLY | owner.os.O_DIRECTORY)
    try:
        for component in path.parts[1:]:
            child = owner.os.open(component, owner.os.O_RDONLY | owner.os.O_DIRECTORY | owner.os.O_NOFOLLOW, dir_fd=descriptor)
            owner.os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        owner.os.close(descriptor)
        raise


@contextmanager
def _opened(path, expected=None):
    try:
        directory = owner._open_directory(path.parent)
    except FileNotFoundError as exc:
        raise owner._ArchiveMissing() from exc
    try:
        try:
            descriptor = owner.os.open(path.name, owner.os.O_RDONLY | owner.os.O_NOFOLLOW | owner.os.O_NONBLOCK, dir_fd=directory)
        except FileNotFoundError as exc:
            raise owner._ArchiveMissing() from exc
        with owner.os.fdopen(descriptor, "rb") as raw:
            info = owner.os.fstat(raw.fileno())
            if not owner.stat.S_ISREG(info.st_mode) or info.st_size > owner._MAX_COMPRESSED:
                raise ValueError("retired_features_archive_file_limit")
            owner.fcntl.flock(raw.fileno(), owner.fcntl.LOCK_EX | owner.fcntl.LOCK_NB)
            version = owner._version(info)
            if expected is not None and expected != version:
                raise ValueError("retired_features_archive_changed")
            yield directory, raw, version
    finally:
        owner.os.close(directory)


def _unchanged(directory, raw, name, version):
    if owner._version(owner.os.fstat(raw.fileno())) != version or owner._version(owner.os.stat(name, dir_fd=directory, follow_symlinks=False)) != version:
        raise ValueError("retired_features_archive_changed")


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.retired_archives as owner
