"""运行日志的有界分块归档与清理版本凭证。"""
from __future__ import annotations

import base64
import hashlib
import os
import stat

from core.operations import run_log

_CHUNK_SIZE = 256 * 1024


class LogSnapshotChanged(Exception):
    """日志已变化，本段数据库与在线日志均须保留。"""


def file_version(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _open(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError('日志不是普通文件')
    return fd


def _digest(fd, checkpoint):
    digest = hashlib.sha256()
    size = 0
    while True:
        checkpoint()
        block = os.read(fd, _CHUNK_SIZE)
        if not block:
            return size, digest.hexdigest()
        digest.update(block)
        size += len(block)


class RunLogArchive:
    """只保存 Run 的小型清单；正文始终逐块读取、逐块输出。"""

    def __init__(self, checkpoint):
        self.checkpoint = checkpoint
        self.sources = []
        self.entries = []

    def runs(self, rows):
        for row in rows:
            self.sources.append({
                'log_ref': f"run:{row['id']}", 'task_id': row.get('task_id'),
                'run_id': row['id'], 'log_file': str(row.get('log_file') or ''),
            })
            yield row

    def records(self):
        for source in self.sources:
            self.checkpoint()
            entry = dict(source, kind='manifest', available=False, unavailable_reason=None,
                         size=None, sha256=None, chunks=0, source_version=None, source_type=None)
            fd = None
            path = None
            try:
                if not source['log_file']:
                    entry['unavailable_reason'] = 'not_recorded'
                else:
                    path = run_log.resolve_path(source['log_file'])
                    # 在尝试打开前固定身份，避免不可读对象被替换后才采集到新对象的版本。
                    before = path.stat()
                    entry.update(source_version=file_version(before), source_type=stat.S_IFMT(before.st_mode))
                    fd = _open(path)
            except FileNotFoundError:
                entry['unavailable_reason'] = 'missing_file'
            except (OSError, ValueError):
                entry['unavailable_reason'] = 'unreadable_file'
            if fd is not None:
                try:
                    version = file_version(os.fstat(fd))
                    digest = hashlib.sha256()
                    size = count = 0
                    while True:
                        self.checkpoint()
                        block = os.read(fd, _CHUNK_SIZE)
                        if not block:
                            break
                        digest.update(block)
                        size += len(block)
                        yield dict(source, kind='chunk', index=count, encoding='base64',
                                   data=base64.b64encode(block).decode('ascii'))
                        count += 1
                    try:
                        unchanged = file_version(os.fstat(fd)) == version and file_version(path.stat()) == version
                    except OSError as error:
                        raise LogSnapshotChanged('归档期间运行日志已消失') from error
                    if not unchanged or size != version[2]:
                        raise LogSnapshotChanged('归档期间运行日志已变化')
                    entry.update(available=True, size=size, sha256=digest.hexdigest(),
                                 chunks=count, source_version=version, source_type=stat.S_IFREG)
                finally:
                    os.close(fd)
            self.entries.append(entry)
            yield entry


def receipt_entries(receipt):
    if not isinstance(receipt, dict):
        return []
    manifest = receipt.get('log_archive')
    if not isinstance(manifest, dict) or manifest.get('version') != 1 or manifest.get('verified') is not True:
        return []
    entries = manifest.get('entries')
    return entries if isinstance(entries, list) else []


def validate_entry(entry, checkpoint=lambda: None, *, content=True):
    """复核缺失状态或源文件版本；需要时再流式核对正文校验和。"""
    if not isinstance(entry, dict):
        raise LogSnapshotChanged('日志归档凭证无效')
    raw_path = entry.get('log_file')
    if not raw_path:
        return
    try:
        path = run_log.resolve_path(raw_path)
        if not entry.get('available'):
            reason = entry.get('unavailable_reason')
            if reason == 'missing_file' and path.exists():
                raise LogSnapshotChanged('归档后缺失日志已出现')
            if reason == 'unreadable_file':
                if entry.get('source_version') is None or entry.get('source_type') is None:
                    raise LogSnapshotChanged('无法确认不可读运行日志的身份')
                current = path.stat()
                if file_version(current) != entry['source_version'] or stat.S_IFMT(current.st_mode) != entry['source_type']:
                    raise LogSnapshotChanged('归档后不可读运行日志已变化')
            return
        if file_version(path.stat()) != entry.get('source_version'):
            raise LogSnapshotChanged('归档后运行日志已变化')
        if not content:
            return
        fd = _open(path)
        try:
            version = file_version(os.fstat(fd))
            if version != entry.get('source_version') or _digest(fd, checkpoint) != (entry.get('size'), entry.get('sha256')):
                raise LogSnapshotChanged('运行日志正文校验不一致')
            if file_version(os.fstat(fd)) != version or file_version(path.stat()) != version:
                raise LogSnapshotChanged('校验期间运行日志已变化')
        finally:
            os.close(fd)
    except (OSError, ValueError, TypeError) as error:
        raise LogSnapshotChanged('无法确认运行日志版本') from error


def validate_receipt(receipt, checkpoint=lambda: None, *, content=True):
    for entry in receipt_entries(receipt):
        checkpoint()
        validate_entry(entry, checkpoint, content=content)
