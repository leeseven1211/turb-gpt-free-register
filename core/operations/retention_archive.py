"""任务中心归档的流式编码、脱敏、回读校验和原子发布。"""
from __future__ import annotations
import gzip
import hashlib
import json
import os
import tempfile
import uuid
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from core.operations import run_log as task_run_log, log_archive

def _archive_scrub(value: Any, depth: int = 0) -> Any:
    """Redact archive values without truncating candidate rows or collections."""
    from core.operations import retention as owner
    if isinstance(value, dict) and set(value) == {"version", "batch_key", "mode", "entries", "digest"}:
        from core.operations.diagnostic_maintenance import validate_manifest
        try:
            # 只接受专用清单契约；完整前值、版本和指纹用于回读验证。
            return validate_manifest(value)
        except (ValueError, TypeError):
            pass
    if isinstance(value, dict) and set(value) == {
        "schema_version", "catalog_version", "origin", "scope", "basis", "primary",
        "last_success", "last_observed_stage", "actions", "related_causes", "issues", "aggregate",
    }:
        # 规范诊断已有独立白名单；指纹不是凭据，归档不能删掉 token 字段或改写证据。
        from core.operations.diagnostics import DiagnosticValidationError, validate_observation
        try:
            return validate_observation(value)
        except DiagnosticValidationError:
            pass
    if depth > 20:
        return "[truncated]"
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for raw_key, raw_value in value.items():
            key = str(raw_key)[:200]
            lowered = key.lower()
            if (
                lowered in task_run_log._PRIVATE_IDENTIFIER_KEYS
                or any(part in lowered for part in task_run_log._SECRET_PARTS)
            ):
                continue
            if lowered in {"proxy", "proxy_url", "proxy_used"}:
                result[key] = task_run_log.redact_text(raw_value, 100_000)
            else:
                result[key] = _archive_scrub(raw_value, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [_archive_scrub(item, depth + 1) for item in value]
    if isinstance(value, (str, bytes)):
        return task_run_log.redact_text(value, 1_000_000)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return task_run_log.redact_text(value, 100_000)


def _sync_directory(path: Path) -> None:
    from core.operations import retention as owner
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _prepare_archive_directory(root: Path) -> None:
    from core.operations import retention as owner
    if not root.is_dir():
        owner._prepare_archive_directory(root.parent)
        root.mkdir(exist_ok=True)
        owner._sync_directory(root.parent)


def _new_archive_path(root: Path) -> Path:
    from core.operations import retention as owner
    owner._prepare_archive_directory(root)
    created = owner.datetime.now(timezone.utc)
    return root / f"task-center-{created.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex}.json.gz"


def _identity(info: os.stat_result) -> tuple[int, int, int]:
    from core.operations import retention as owner
    return info.st_dev, info.st_ino, info.st_ctime_ns


def _unlink_if_unchanged(path: Path, expected: tuple[int, int, int]) -> bool:
    from core.operations import retention as owner
    try:
        if owner._identity(path.lstat()) == expected:
            path.unlink()
            return True
    except FileNotFoundError:
        pass
    except OSError:
        owner.logger.warning("[TaskCenterRetention] archive removal failed: %s", path, exc_info=True)
    return False


def _publish_archive(tmp: Path, path: Path, hold: Callable[[Path, int], None] | None = None) -> None:
    from core.operations import retention as owner
    import fcntl

    with tmp.open("rb") as handle:
        fd = handle.fileno()
        fcntl.flock(fd, fcntl.LOCK_SH)
        os.fsync(fd)
        # Hard linking a file in the same directory publishes it without overwriting any archive.
        os.link(tmp, path)
        try:
            tmp.unlink()
            owner._sync_directory(path.parent)
            if hold is not None:
                hold(path, fd)
        except BaseException:
            owner._unlink_if_unchanged(path, owner._identity(os.fstat(fd)))
            raise


def archive_snapshot(snapshot: dict[str, Any], *, archive_root: Path | None = None) -> dict[str, Any]:
    """保留旧快照入口，正文与回读校验仍走有界流式归档。"""
    from core.operations import retention as owner
    fields = {str(key)[:200]: value for key, value in snapshot.items()
              if next(iter(_archive_scrub({str(key)[:200]: None})), None) == str(key)[:200]}
    metadata = {key: value for key, value in fields.items() if not isinstance(value, (list, tuple))}
    sections = {key: value for key, value in fields.items() if isinstance(value, (list, tuple))}
    return owner._write_archive(metadata, sections, archive_root=archive_root)


def _read_archive_digest(handle, check_cancel: Callable[[], None]) -> tuple[int, str]:
    from core.operations import retention as owner
    digest = hashlib.sha256()
    size = 0
    while True:
        check_cancel()
        block = handle.read(owner._ARCHIVE_CHUNK_SIZE)
        if not block:
            return size, digest.hexdigest()
        digest.update(block)
        size += len(block)


def archive_snapshot_stream(
    metadata: Mapping[str, Any],
    sections: Mapping[str, Iterable[dict[str, Any]]],
    *,
    archive_root: Path | None = None,
    check_cancel: Callable[[], None] | None = None,
    _hold: Callable[[Path, int], None] | None = None,
) -> dict[str, Any]:
    """Write, reread, and verify the version-1 archive without collecting its rows."""
    from core.operations import retention as owner
    if set(metadata) != set(owner._ARCHIVE_METADATA_KEYS) or type(metadata["version"]) is not int or metadata["version"] != 1:
        raise ValueError("invalid version-1 archive metadata")
    for name in sections:
        # Match the old envelope's key handling and prevent duplicate metadata keys.
        if (not isinstance(name, str) or name in metadata
                or next(iter(_archive_scrub({name: None})), None) != name):
            raise ValueError("invalid archive section name")

    return owner._write_archive({key: metadata[key] for key in owner._ARCHIVE_METADATA_KEYS}, sections,
                          archive_root=archive_root, check_cancel=check_cancel, _hold=_hold)


def _write_archive(metadata, sections, *, archive_root=None, check_cancel=None, _hold=None):
    from core.operations import retention as owner
    def checkpoint():
        if check_cancel is not None:
            check_cancel()

    checkpoint()
    root = Path(archive_root or owner._ARCHIVE_ROOT)
    final_path = owner._new_archive_path(root)
    logs = log_archive.RunLogArchive(checkpoint)
    sections = dict(sections)
    if 'runs' in sections:
        sections['runs'] = logs.runs(sections['runs'])
    if 'run_logs' in sections:
        raise ValueError('运行日志归档分段由归档器生成')
    encoder = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"))
    counts: dict[str, int] = {}
    content_digest = hashlib.sha256()
    content_size = 0
    buffer = bytearray()
    with tempfile.NamedTemporaryFile(
        prefix=".task-center-", suffix=".json.gz.tmp", dir=root, delete=False,
    ) as tmp_handle:
        tmp_path = Path(tmp_handle.name)
    try:
        with gzip.open(tmp_path, "wb") as handle:
            def flush() -> None:
                nonlocal content_size
                checkpoint()
                handle.write(buffer)
                content_digest.update(buffer)
                content_size += len(buffer)
                buffer.clear()

            def emit(text: str) -> None:
                buffer.extend(text.encode("utf-8"))
                if len(buffer) >= owner._ARCHIVE_CHUNK_SIZE:
                    flush()

            def encode_value(value: Any) -> str:
                text = encoder.encode(value)
                # v1 accepts infinities. Preserve the old readback comparison
                # for NaN, whose equality can differ after decoding.
                if "NaN" in text and json.loads(text) != value:
                    raise RuntimeError("任务中心清理归档回读校验不一致")
                return text

            safe_metadata = _archive_scrub(dict(metadata))
            emit(encode_value(safe_metadata)[:-1])
            has_field = bool(safe_metadata)

            def streams():
                yield from sections.items()
                if logs.sources:
                    yield 'run_logs', logs.records()

            for name, rows in streams():
                checkpoint()
                emit(("," if has_field else "") + encoder.encode(name) + ":[")
                has_field = True
                count = 0
                for row in rows:
                    checkpoint()
                    if count:
                        emit(",")
                    # 正文在写入运行日志时已脱敏；base64 必须逐字节保留，不能再次裁剪。
                    emit(encode_value(row if name == 'run_logs' else _archive_scrub(row, depth=2)))
                    count += 1
                counts[name] = count
                emit("]")
            emit("}")
            if buffer:
                flush()
        checkpoint()
        with gzip.open(tmp_path, "rb") as handle:
            # Reading to EOF also checks the gzip footer and CRC.
            verified = owner._read_archive_digest(handle, checkpoint)
        if verified != (content_size, content_digest.hexdigest()):
            raise RuntimeError("任务中心清理归档回读校验不一致")
        checkpoint()
        with tmp_path.open("rb") as handle:
            size, sha256 = owner._read_archive_digest(handle, checkpoint)
        checkpoint()
        # 回读本身也可能耗时；发布前再次复核源日志未追加、重写、替换或由缺失变为存在。
        for entry in logs.entries:
            checkpoint()
            log_archive.validate_entry(entry, checkpoint, content=False)
        owner._publish_archive(tmp_path, final_path, _hold)
    finally:
        tmp_path.unlink(missing_ok=True)
    receipt = {"path": str(final_path), "size": size, "sha256": sha256, "counts": counts}
    if logs.sources:
        receipt['log_archive'] = {'version': 1, 'verified': True, 'entries': logs.entries}
    return receipt


