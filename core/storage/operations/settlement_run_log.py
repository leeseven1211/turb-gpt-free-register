"""Team 轮询任务的内置日志只跳过本事件首次投递前已确认的完整行。"""
from __future__ import annotations

import hashlib
import json
import os
import stat


TEAM_LOG_CURSOR = 'team_outbox_log_v1'
_SAMPLE_BYTES = 2048


def _fingerprint(fd, path, offset):
    """固定开销核对路径、前缀首尾及换行边界，不保存日志原文。"""
    size = min(offset, _SAMPLE_BYTES)
    tail = os.pread(fd, size, offset - size)
    if len(tail) != size or not tail.endswith(b'\n'):
        return None
    head_size = min(offset - size, _SAMPLE_BYTES)
    head = os.pread(fd, head_size, 0) if head_size else b''
    if len(head) != head_size:
        return None
    digest = hashlib.sha256(os.fsencode(path))
    digest.update(b'\0' + str(offset).encode('ascii') + b'\0')
    digest.update(head)
    digest.update(tail)
    return digest.hexdigest()


def capture_team_log(receipt, log_file):
    """在首次结算事务内只读取证，不创建文件、不等待写锁，失败则沿用全量查重。"""
    from core.operations import run_log

    try:
        path = run_log.resolve_path(log_file, for_write=True)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or not info.st_size:
                return {}
            digest = _fingerprint(fd, path, info.st_size)
            if not digest or os.fstat(fd).st_ctime_ns != info.st_ctime_ns:
                return {}
            return {TEAM_LOG_CURSOR: {
                'receipt_id': receipt['id'],
                'event_uuid': receipt['transition_event_uuid'],
                'device': info.st_dev,
                'inode': info.st_ino,
                'offset': info.st_size,
                'ctime_ns': info.st_ctime_ns,
                'sha256': digest,
            }}
        finally:
            os.close(fd)
    except (OSError, ValueError, RuntimeError):
        return {}


def _scan_start(fd, path, info, job, payload, disposition):
    checkpoint = disposition.get(TEAM_LOG_CURSOR) if isinstance(disposition, dict) else None
    if not isinstance(checkpoint, dict) or payload.get('event_type') not in (
            'run.requeued', 'run.success', 'run.partial_success', 'run.failed', 'run.cancelled', 'run.stopped'):
        return 0
    event_uuid = payload.get('event_uuid')
    if (not event_uuid or event_uuid != job.get('resource_identity')
            or event_uuid != checkpoint.get('event_uuid') or job.get('blocks_permit') is not False):
        return 0
    for key in ('receipt_id', 'device', 'inode', 'offset', 'ctime_ns'):
        if type(checkpoint.get(key)) is not int:
            return 0
    offset = checkpoint['offset']
    if (checkpoint['receipt_id'] != job.get('receipt_id') or not stat.S_ISREG(info.st_mode)
            or (checkpoint['device'], checkpoint['inode']) != (info.st_dev, info.st_ino)
            or not 0 < offset <= info.st_size
            or (offset == info.st_size and checkpoint['ctime_ns'] != info.st_ctime_ns)):
        return 0
    try:
        if info.st_size > offset and os.pread(fd, 1, info.st_size - 1) != b'\n':
            return 0
        digest = _fingerprint(fd, path, offset)
    except OSError:
        return 0
    return offset if digest and digest == checkpoint.get('sha256') else 0


def _contains_event(handle, offset, event_uuid):
    handle.seek(offset)
    for line in handle:
        if not line.endswith(b'\n'):
            # 写入途中或异常中断的末行不能确认，也不能与下一个 JSON 对象拼接。
            raise RuntimeError('run_log_incomplete_line')
        try:
            record = json.loads(line)
        except (ValueError, TypeError):
            continue
        if isinstance(record, dict) and record.get('event_uuid') == event_uuid:
            return True
    return False


def append_log_once(job, payload, disposition):
    """保持同一把进程内锁和跨进程文件锁，查重与原有脱敏追加不可分开。"""
    import fcntl
    from core.operations import run_log

    path = run_log.resolve_path(payload['log_file'], for_write=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with run_log._LOCK, path.open('a+b') as handle:
        fd = handle.fileno()
        fcntl.flock(fd, fcntl.LOCK_EX)
        info = os.fstat(fd)
        offset = _scan_start(fd, path, info, job, payload, disposition)
        found = _contains_event(handle, offset, payload['event_uuid'])
        if not os.path.samestat(info, path.stat()):
            raise RuntimeError('run_log_file_changed')
        if not found and not run_log.append(**payload):
            raise RuntimeError('run_log_append_unconfirmed')
