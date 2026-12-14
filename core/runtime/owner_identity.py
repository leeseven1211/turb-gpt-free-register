"""执行实例的文件租约、身份与公开状态。

Unique execution owner for one host/instance; never a business lease reaper.

The composing runtime supplies a stable instance directory and a dedicated,
nonpooled autocommit PG connection. Web mode never takes execution ownership.
A lost session cannot be recovered in-process. Its local file fence stays held
until all owner monitoring has stopped and close() succeeds, or the process exits.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import threading
import time
from typing import Callable, Protocol
import uuid

_NAMESPACE = 'turb.runtime.execution-owner:v1'
_SCHEMA = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,62}$')
_INSTANCE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$')
logger = logging.getLogger(__name__)
_LOSS_DIAGNOSTIC_CODES = frozenset({
    'owner_probe_timeout', 'owner_connection_lost', 'owner_lock_lost',
    'owner_probe_callback_failed',
})

class OwnerError(RuntimeError):
    """Stable public reason, deliberately excluding exception/connection text."""
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)

@dataclass(frozen=True)
class OwnerIdentity:
    host: str
    pid: int
    process_start: str
    nonce: str

@dataclass(frozen=True)
class LockIdentity:
    filename: str
    advisory_key: tuple[int, int]

@dataclass(frozen=True)
class OwnerStatus:
    mode: str
    instance_id: str
    schema: str
    state: str
    identity: OwnerIdentity | None
    advisory_key: tuple[int, int]
    file_lock_held: bool
    acquired_at: float | None
    last_verified_at: float | None
    error_code: str
    callback_failed: bool

class FileLease(Protocol):
    held: bool
    def acquire(self) -> None: ...
    def write_metadata(self, value: dict) -> None: ...
    def close(self) -> None: ...


def lock_identity(schema: str, instance_id: str) -> LockIdentity:
    """Same identity across modes, ports, releases and Python hash seeds.

    Distinct instance/schema pairs intentionally have distinct local and PG locks.
    PG session advisory locks are additionally scoped by the connected database.
    Multiple databases sharing this local directory and the same pair serialize
    conservatively; a DB switch cannot evade a still-running local old owner.
    """
    if not isinstance(schema, str) or not _SCHEMA.fullmatch(schema):
        raise ValueError('invalid runtime schema')
    if not isinstance(instance_id, str) or not _INSTANCE.fullmatch(instance_id):
        raise ValueError('invalid runtime instance')
    raw = f'{_NAMESPACE}\0{schema}\0{instance_id}'.encode('utf-8')
    digest = hashlib.sha256(raw).digest()
    key = tuple(int.from_bytes(digest[offset:offset+4], 'big', signed=True) for offset in (0, 4))
    return LockIdentity(f'execution-owner-{digest.hex()}.lock', key)


def current_identity() -> OwnerIdentity:
    """A pid alone is insufficient; collect its observed start and a run nonce."""
    pid = os.getpid()
    try:
        result = subprocess.run(['ps', '-p', str(pid), '-o', 'lstart='],
                                capture_output=True, text=True, timeout=2, check=False)
        start = result.stdout.strip() if result.returncode == 0 else ''
    except (OSError, subprocess.SubprocessError):
        start = ''
    if not start:
        raise OwnerError('owner_identity_unavailable')
    return OwnerIdentity(socket.gethostname(), pid, start, uuid.uuid4().hex)


class PosixFileLease:
    """Keep a stable inode. Never unlink a lock file, including during close."""
    def __init__(self, path: Path):
        self.path = path
        self._fd: int | None = None
        self._close_failed = False
        self.held = False
    def acquire(self) -> None:
        import fcntl
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        flags = os.O_RDWR | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW
        fd = os.open(self.path, flags, 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1:
                raise OwnerError('owner_file_invalid')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise OwnerError('owner_file_busy') from None
            self._fd = fd
            self.held = True
        except BaseException:
            os.close(fd)
            raise
    def write_metadata(self, value: dict) -> None:
        if self._fd is None or not self.held:
            raise OwnerError('owner_file_not_held')
        data = (json.dumps(value, ensure_ascii=True, separators=(',', ':')) + '\n').encode('utf-8')
        os.lseek(self._fd, 0, os.SEEK_SET)
        offset = 0
        while offset < len(data):
            written = os.write(self._fd, data[offset:])
            if written <= 0:
                raise OSError('owner metadata write failed')
            offset += written
        os.ftruncate(self._fd, len(data))
    def close(self) -> None:
        if self._close_failed:
            raise OwnerError('owner_file_close_unknown')
        if self._fd is not None:
            # A failed close may already have freed the descriptor. Never retry
            # that integer: another thread could now own the same descriptor.
            # No LOCK_UN on an inherited/shared open-file description is issued.
            fd = self._fd
            self._fd = None
            try:
                os.close(fd)
            except OSError:
                self._close_failed = True
                raise
            self.held = False
