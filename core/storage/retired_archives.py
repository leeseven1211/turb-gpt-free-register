"""退役功能的现存离线归档清理，不保存业务副本。

迁移事务只登记固定目录中的精确文件名。提交后先保存各档的小型身份关系，
再逐文件清理；历史 events-only 分片因此也能识别已在另一归档中的退役任务。
身份关系在整批完成后删除，失败时与待处理路径一同保留供启动重试。
"""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import uuid

from psycopg import Error as PostgresError
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from core.runtime.paths import legacy_log_roots, task_log_root
from core.storage import postgres

_QUEUE = "retired_feature_archive_cleanup"
_IDENTITIES = "retired_feature_archive_identities"
_NAME = re.compile(r"task-center-\d{8}T\d{6}Z-(?:[0-9a-f]{8}|[0-9a-f]{32})\.json\.gz")
_RETIRED = frozenset(("extract_link", "account_inspection", "account_inspection_batch", "account_inspection_item"))
_DEDICATED = frozenset(("provider_jobs", "payment_orders", "extract_link_provider_jobs", "extract_link_payment_orders"))
_RELATED = frozenset(("events", "resources", "leases", "batch_items", "diagnostic_revisions", "diagnostic_manifests", "run_logs"))
_SECTIONS = _RELATED | _DEDICATED | {"tasks", "runs", "batches", "projection_queue", "dependencies"}
_METADATA = {"version", "created_at", "cutoff", "retention_days"}
_CHUNK = 64 * 1024
_MAX_COMPRESSED = 24 * 1024 * 1024
_MAX_VALUE = 16 * 1024 * 1024
_MAX_EXPANDED = 1024 * 1024 * 1024


from core.storage.retired_archive_paths import (
    _roots,
    _allowed_path,
    _version,
    _ArchiveMissing,
    _open_directory,
    _opened,
    _unchanged,
)


def schedule_archives(conn) -> int:
    """只登记精确路径；不读取正文，不在调用方数据库事务中改写文件。"""
    postgres._guard_production_schema()
    paths = []
    for root in _roots():
        try:
            info = root.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("retired_features_archive_path: 归档目录不能是符号链接")
        for path in root.glob("task-center-*.json.gz"):
            if _NAME.fullmatch(path.name):
                paths.append(str(_allowed_path(str(path))))
    with conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {postgres.qualified(_QUEUE)} ("
                    "path TEXT PRIMARY KEY, attempts INTEGER NOT NULL DEFAULT 0, last_error_code TEXT, "
                    "source_version JSONB,created_at TIMESTAMPTZ NOT NULL DEFAULT now())")
        cur.execute(f"CREATE TABLE IF NOT EXISTS {postgres.qualified(_IDENTITIES)} ("
                    "path TEXT NOT NULL,kind TEXT NOT NULL,identity TEXT NOT NULL,uuid TEXT,"
                    "task_id TEXT,task_uuid TEXT,run_id TEXT,batch_id TEXT,source_system TEXT,source_id TEXT,"
                    "retired BOOLEAN NOT NULL,PRIMARY KEY(path,kind,identity))")
        cur.execute(f"CREATE INDEX IF NOT EXISTS retired_archive_identity_lookup "
                    f"ON {postgres.qualified(_IDENTITIES)} (kind,identity)")
        cur.execute(f"CREATE INDEX IF NOT EXISTS retired_archive_uuid_lookup "
                    f"ON {postgres.qualified(_IDENTITIES)} (kind,uuid)")
        cur.execute(f"CREATE INDEX IF NOT EXISTS retired_archive_source_lookup "
                    f"ON {postgres.qualified(_IDENTITIES)} (kind,source_system,source_id)")
        cur.execute(f"CREATE INDEX IF NOT EXISTS retired_archive_batch_lookup "
                    f"ON {postgres.qualified(_IDENTITIES)} (batch_id)")
        if paths:
            cur.executemany(f"INSERT INTO {postgres.qualified(_QUEUE)} (path) VALUES (%s) ON CONFLICT DO NOTHING",
                            ((path,) for path in sorted(set(paths))))
    return len(set(paths))


from core.storage.retired_archive_stream import (
    _Reader,
    _walk,
)


from core.storage.retired_archive_index import (
    _string,
    _identity,
    _index,
    _mark_relations,
    _references,
    _scope,
    _related,
)


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)


def _trim(name, row, scope):
    remove = (name in _DEDICATED
              or name == "tasks" and (_string(row.get("id")) in scope["task"] or _string(row.get("task_uuid")) in scope["task_uuid"])
              or name == "runs" and (_string(row.get("id")) in scope["run"] or _string(row.get("run_uuid")) in scope["run_uuid"])
              or name in {"batches", "projection_queue"} and _string(row.get("id" if name == "batches" else "batch_id")) in scope["batch"]
              or name in _RELATED and _related(row, scope))
    if name == "run_logs" and str(row.get("log_ref", "")).startswith("run:"):
        remove = remove or str(row["log_ref"])[4:] in scope["run"]
    if name == "dependencies":
        remove = any((_string(row.get(prefix + "_source_system")), _string(row.get(prefix + "_source_id"))) in scope["source"] for prefix in ("parent", "child"))
    if remove:
        return None, True
    if name == "diagnostic_manifests" and isinstance(row.get("manifest"), dict):
        manifest = row["manifest"]
        entries = manifest.get("entries")
        if isinstance(entries, list):
            kept = [entry for entry in entries if not (isinstance(entry, dict) and isinstance(entry.get("proposal"), dict) and _related(entry["proposal"], scope))]
            if len(kept) != len(entries):
                if not kept:
                    return None, True
                manifest = dict(manifest, entries=kept)
                manifest["digest"] = hashlib.sha256(_json({key: value for key, value in manifest.items() if key != "digest"}).encode()).hexdigest()
                row = dict(row, manifest=manifest)
                if "manifest_hash" in row:
                    row["manifest_hash"] = hashlib.sha256(_json(manifest).encode()).hexdigest()
                return row, True
    return row, False


def _rewrite(conn, path, expected):
    try:
        opened = _opened(path, expected)
        with opened as (directory, raw, version):
            values, sources, dedicated = _references(raw)
            scope = _scope(conn, values, sources)
            if not dedicated and not any(scope[key] for key in ("task", "run", "batch", "source")):
                # 无退役关联时不创建临时档，不重复编码/压缩整档；上面的完整流已校验 CRC。
                _unchanged(directory, raw, path.name, version)
                return
            temporary = "." + path.name + ".retired-" + uuid.uuid4().hex
            descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600, dir_fd=directory)
            changed, surviving = False, False
            digest, size = hashlib.sha256(), 0
            try:
                with os.fdopen(descriptor, "wb") as output:
                    ownership = os.fstat(output.fileno())
                    if (ownership.st_uid, ownership.st_gid) != (version[6], version[7]):
                        os.fchown(output.fileno(), version[6], version[7])
                    os.fchmod(output.fileno(), stat.S_IMODE(version[5]))
                    with gzip.GzipFile(fileobj=output, mode="wb", mtime=0) as zipped:
                        def emit(text):
                            nonlocal size
                            block = text.encode("utf-8")
                            zipped.write(block)
                            digest.update(block)
                            size += len(block)
                        encoder = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"))
                        def encode(value):
                            for block in encoder.iterencode(value):
                                emit(block)
                        emit("{")
                        first_field, first_row = True, True
                        for event, name, row in _walk(raw):
                            if event in {"start", "value"}:
                                emit("" if first_field else ",")
                                first_field = False
                                encode(name)
                                emit(":")
                            if event == "start":
                                emit("[")
                                first_row = True
                            elif event == "end":
                                emit("]")
                            elif event == "value":
                                encode(row)
                                surviving = surviving or name not in _METADATA
                            else:
                                kept, removed = _trim(name, row, scope) if name in _SECTIONS else (row, False)
                                changed = changed or removed
                                if kept is not None or name not in _SECTIONS:
                                    emit("" if first_row else ",")
                                    first_row = False
                                    encode(kept)
                                    surviving = True
                        emit("}")
                    output.flush()
                    os.fsync(output.fileno())
                check_descriptor = os.open(temporary, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
                with os.fdopen(check_descriptor, "rb") as check:
                    if os.fstat(check.fileno()).st_size > _MAX_COMPRESSED:
                        raise ValueError("retired_features_archive_file_limit")
                    observed, observed_size = hashlib.sha256(), 0
                    with gzip.GzipFile(fileobj=check, mode="rb") as zipped:
                        while block := zipped.read(_CHUNK):
                            observed.update(block)
                            observed_size += len(block)
                    if (observed_size, observed.digest()) != (size, digest.digest()):
                        raise ValueError("retired_features_archive_verify_failed")
                    for _ in _walk(check):
                        pass
                _unchanged(directory, raw, path.name, version)
                if changed:
                    if surviving:
                        os.replace(temporary, path.name, src_dir_fd=directory, dst_dir_fd=directory)
                    else:
                        os.unlink(path.name, dir_fd=directory)
                    os.fsync(directory)
            finally:
                try:
                    os.unlink(temporary, dir_fd=directory)
                except FileNotFoundError:
                    pass
    except _ArchiveMissing:
        return


def drain_archives() -> None:
    """先索引整批身份、后逐文件清理，任何失败保留路径及关联身份供重试。"""
    postgres._guard_production_schema()
    queue = postgres.qualified(_QUEUE)
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s) AS name", (queue,))
            if not cur.fetchone()["name"]:
                return
        conn.commit()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_lock(hashtext(%s))", (queue,))
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(f"SELECT path FROM {queue} ORDER BY path")
                paths = [row["path"] for row in cur.fetchall()]
            conn.commit()
            raw_path = None
            try:
                for raw_path in paths:
                    _index(conn, _allowed_path(raw_path))
                _mark_relations(conn)
                for raw_path in paths:
                    with conn.cursor() as cur:
                        cur.execute(f"SELECT source_version FROM {queue} WHERE path=%s", (raw_path,))
                        item = cur.fetchone()
                    conn.commit()
                    if item is None:
                        continue
                    _rewrite(conn, _allowed_path(raw_path), item["source_version"])
                    with conn.cursor() as cur:
                        cur.execute(f"DELETE FROM {queue} WHERE path=%s", (raw_path,))
                    conn.commit()
                with conn.cursor() as cur:
                    cur.execute(f"DELETE FROM {postgres.qualified(_IDENTITIES)} WHERE NOT EXISTS (SELECT 1 FROM {queue})")
                conn.commit()
            except (OSError, ValueError, TypeError, RecursionError, EOFError, PostgresError) as exc:
                conn.rollback()
                if raw_path is not None:
                    with conn.cursor() as cur:
                        code = str(exc).split(":", 1)[0]
                        if not code.startswith("retired_features_archive_") or not re.fullmatch(r"[a-z_]+", code):
                            code = type(exc).__name__
                        cur.execute(f"UPDATE {queue} SET attempts=attempts+1,last_error_code=%s WHERE path=%s", (code, raw_path))
                    conn.commit()
                raise RuntimeError("retired_features_archive_cleanup_failed: 离线归档清理失败，原档及待处理标记可重试") from exc
        finally:
            try:
                # SQL 错误会留下 aborted transaction；先回滚，避免会话锁随连接回池。
                conn.rollback()
                with conn.cursor() as cur:
                    cur.execute("SELECT pg_advisory_unlock(hashtext(%s))", (queue,))
                conn.commit()
            except PostgresError:
                # 连接已断时丢弃该会话，不能把尚未确认解锁的连接还给池。
                conn.close()
