"""本机测试实例的先到先服务队列。名额由文件描述符的生命周期持有。"""
from __future__ import annotations

from contextlib import contextmanager, ExitStack, suppress
from dataclasses import dataclass
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import time

from tools.local_validation.resources import LEVELS

if os.name == "posix":
    import fcntl


class ScheduleError(RuntimeError):
    """未能安全取得或传递测试名额。"""


@dataclass(frozen=True)
class Reservation:
    fds: tuple[int, ...] = ()


def instance_port(params: dict[str, str], environment: dict[str, str]) -> int:
    """只管理 libpq 最终端点可以确定的本机实例。"""
    if params.get("service") or environment.get("PGSERVICE"):
        raise ScheduleError("请显式指定本机连接，受管测试不解析 libpq service")
    address = params.get("hostaddr") or environment.get("PGHOSTADDR")
    if address and address not in {"127.0.0.1", "::1"}:
        raise ScheduleError("受管测试要求本机数据库地址")
    raw = params.get("port") or environment.get("PGPORT") or "5432"
    if not re.fullmatch("[0-9]{1,5}", raw) or not 1 <= int(raw) <= 65535:
        raise ScheduleError("无法确认本机数据库端口")
    return int(raw)


def _open(directory: int, name: str, stack: ExitStack) -> int:
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(name, flags, mode=0o600, dir_fd=directory)
    stack.callback(os.close, fd)
    meta = os.fstat(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_nlink != 1 or meta.st_mode & 0o077:
        raise ScheduleError("测试锁文件类型、所有者或权限不正确")
    return fd


def _directory(stack: ExitStack) -> int:
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise ScheduleError("当前系统不支持本机测试文件锁")
    path = Path.home() / ".turb-validation-locks"
    path.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    stack.callback(os.close, fd)
    meta = os.fstat(fd)
    if meta.st_uid != os.getuid() or meta.st_mode & 0o077:
        raise ScheduleError("测试锁目录必须由当前用户私有")
    return fd


def _try_lock(fd: int) -> bool:
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def _live(directory: int, port: int, own: str | None) -> list[str]:
    live = []
    for name in os.listdir(directory):
        if not re.fullmatch(fr"{port}-wait-[0-9]{{20}}", name):
            continue
        if name != own:
            with ExitStack() as stack:
                if _try_lock(_open(directory, name, stack)):
                    # 持有者已退出。只在协调锁下回收这个已核实的排队文件。
                    os.unlink(name, dir_fd=directory)
                    continue
        live.append(name)
    return sorted(live)


def _take(directory: int, port: int, kind: str, owner: ExitStack) -> Reservation | None:
    # 部分获取失败时关闭本次全部描述符，避免占着普通名额等待重型名额。
    with ExitStack() as attempt:
        fds = []
        groups = [("normal", 3, 3 if kind == "exclusive" else 1)]
        if kind == "heavy":
            groups.append(("heavy", 2, 1))
        for group, count, needed in groups:
            for number in range(count):
                fd = _open(directory, f"{port}-{group}-{number}", attempt)
                if _try_lock(fd):
                    fds.append(fd)
                    needed -= 1
                if not needed:
                    break
            if needed:
                return None
        owner.enter_context(attempt.pop_all())
        return Reservation(tuple(fds))


def _acquire(kind: str, port: int, stack: ExitStack) -> Reservation:
    directory = _directory(stack)
    gate = _open(directory, f"{port}-gate", stack)
    own = None
    while True:
        fcntl.flock(gate, fcntl.LOCK_EX)
        try:
            live = _live(directory, port, own)
            if own is None:
                number = int(live[-1][-20:]) + 1 if live else 0
                own = f"{port}-wait-{number:020d}"
                ticket = _open(directory, own, stack)
                if not _try_lock(ticket):
                    raise ScheduleError("无法登记排队请求")
                live.append(own)
            if live[0] == own:
                lease = _take(directory, port, kind, stack)
                if lease is not None:
                    os.unlink(own, dir_fd=directory)
                    return lease
        finally:
            fcntl.flock(gate, fcntl.LOCK_UN)
        time.sleep(0.05)


@contextmanager
def reserve(kind: str, *, port: int = 55432):
    if kind not in LEVELS or not 1 <= port <= 65535:
        raise ScheduleError("无效的资源类型或实例端口")
    if os.environ.get("TURB_VALIDATION_PARENT"):
        raise ScheduleError("禁止嵌套启动受管测试")
    if kind == "offline":
        yield Reservation()
        return
    with ExitStack() as stack:
        try:
            lease = _acquire(kind, port, stack)
        except OSError as exc:
            raise ScheduleError("无法安全使用本机测试锁目录") from exc
        # 只关闭本进程的副本。显式 LOCK_UN 会让还在执行的 pytest 提前失去名额。
        yield lease


def _stop_group(proc: subprocess.Popen, signum: int) -> None:
    # 组长可能先于清理中的子进程退出。等待整组，超时只终止这个新会话中的进程组。
    deadline = time.monotonic() + 5
    with suppress(ProcessLookupError):
        os.killpg(proc.pid, signum)
        while time.monotonic() < deadline:
            proc.poll()
            os.killpg(proc.pid, 0)
            time.sleep(0.05)
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait()


def run_child(command: list[str], root: Path, environment: dict[str, str], lease: Reservation) -> int:
    """只向本次子进程组转交取消信号，直到回收子进程才归还名额。"""
    if os.name != "posix":
        raise ScheduleError("当前系统不支持受管测试进程")
    pending = []

    def cancel(signum, frame):
        pending.append(signum)

    with ExitStack() as stack:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            previous = signal.signal(sig, cancel)
            stack.callback(signal.signal, sig, previous)
        try:
            proc = subprocess.Popen(
                command, cwd=root, env=dict(environment, TURB_VALIDATION_PARENT="1"),
                pass_fds=lease.fds, start_new_session=True,
            )
        except (OSError, ValueError) as exc:
            raise ScheduleError("无法启动受管 pytest 子进程") from exc
        while not pending:
            try:
                return proc.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                continue
        _stop_group(proc, pending[0])
        return 128 + pending[0]
