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


def _roots():
    from config.env_loader import dotenv_loading_disabled
    testing = "unittest" in sys.modules or os.getenv("PYTEST_CURRENT_TEST") or os.getenv("TURB_TEST_DATABASE_LABEL")
    # 测试/禁用 dotenv 时绝不回落到源码目录中的真实 logs。
    roots = []
    if not (testing or dotenv_loading_disabled()) or os.getenv("TASK_RUN_LOG_ROOT") or os.getenv("TURB_RUNTIME_DIR"):
        roots.append(task_log_root())
    roots.extend(legacy_log_roots())
    return tuple(dict.fromkeys(root.resolve() / "task-center-archives" for root in roots))


def _allowed_path(raw):
    path = Path(raw)
    if not path.is_absolute() or ".." in path.parts or not _NAME.fullmatch(path.name) or path.parent not in _roots():
        raise ValueError("retired_features_archive_path: 归档不在允许目录或文件名无效")
    try:
        if not stat.S_ISDIR(path.parent.lstat().st_mode):
            raise ValueError("retired_features_archive_path: 归档目录不能是符号链接")
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("retired_features_archive_path: 归档必须是普通文件")
    except FileNotFoundError:
        pass
    return path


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


class _Reader:
    """标准库增量 JSON 读取器；缓存最多一个有上限的值和一个读取块。"""
    def __init__(self, stream):
        self.stream, self.buffer, self.position = stream, "", 0
        self.eof, self.total = False, 0
        self.decoder = json.JSONDecoder()

    def fill(self):
        if self.eof:
            return False
        self.buffer = self.buffer[self.position:]
        self.position = 0
        block = self.stream.read(_CHUNK)
        self.total += len(block)
        if self.total > _MAX_EXPANDED:
            raise ValueError("retired_features_archive_expanded_limit")
        self.eof = not block
        self.buffer += block
        return bool(block)

    def peek(self):
        while True:
            while self.position < len(self.buffer) and self.buffer[self.position] in " \t\r\n":
                self.position += 1
            if self.position < len(self.buffer):
                return self.buffer[self.position]
            if not self.fill():
                return ""

    def expect(self, character):
        if self.peek() != character:
            raise ValueError("retired_features_archive_invalid_json")
        self.position += 1

    def value(self):
        self.peek()
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buffer, self.position)
                # 一个数字可能刚好跨读取块边界；读到分隔符之后才接受它。
                if end == len(self.buffer) and not self.eof:
                    if self.fill():
                        continue
                    value, end = self.decoder.raw_decode(self.buffer, self.position)
                if end < len(self.buffer) and self.buffer[end] not in ":,]} \t\r\n":
                    # raw_decode 会把块尾的 1. 或 1e 暂时识别为 1；分隔符完整前不能接受。
                    if len(self.buffer) - self.position > _MAX_VALUE:
                        raise ValueError("retired_features_archive_value_limit")
                    if not self.fill():
                        raise ValueError("retired_features_archive_invalid_json")
                    continue
                if end - self.position > _MAX_VALUE:
                    raise ValueError("retired_features_archive_value_limit")
                self.position = end
                return value
            except json.JSONDecodeError as exc:
                if len(self.buffer) - self.position > _MAX_VALUE:
                    raise ValueError("retired_features_archive_value_limit") from exc
                if not self.fill():
                    raise ValueError("retired_features_archive_invalid_json") from exc


def _walk(raw):
    raw.seek(0)
    with gzip.GzipFile(fileobj=raw, mode="rb") as zipped:
        with io.TextIOWrapper(zipped, encoding="utf-8") as stream:
            reader = _Reader(stream)
            reader.expect("{")
            seen, version = set(), None
            first = True
            while reader.peek() != "}":
                if not first:
                    reader.expect(",")
                first = False
                name = reader.value()
                if not isinstance(name, str) or name in seen:
                    raise ValueError("retired_features_archive_duplicate_field")
                seen.add(name)
                reader.expect(":")
                if reader.peek() == "[":
                    reader.expect("[")
                    yield "start", name, None
                    first_row = True
                    while reader.peek() != "]":
                        if not first_row:
                            reader.expect(",")
                        first_row = False
                        row = reader.value()
                        if name in _SECTIONS and not isinstance(row, dict):
                            raise ValueError("retired_features_archive_invalid_row")
                        yield "row", name, row
                    reader.expect("]")
                    yield "end", name, None
                else:
                    if name in _SECTIONS:
                        raise ValueError("retired_features_archive_invalid_section")
                    value = reader.value()
                    if name == "version":
                        version = value
                    yield "value", name, value
            reader.expect("}")
            if reader.peek() or version != 1 or "tasks" not in seen:
                raise ValueError("retired_features_archive_invalid_envelope")


def _version(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_mode, info.st_uid, info.st_gid]


class _ArchiveMissing(FileNotFoundError):
    """只有首次打开时已缺失的归档可以作为幂等完成处理。"""


def _open_directory(path):
    # 从 / 逐级 NOFOLLOW 打开，不能让祖先目录的符号链接替换绕过允许根校验。
    descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for component in path.parts[1:]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


@contextmanager
def _opened(path, expected=None):
    try:
        directory = _open_directory(path.parent)
    except FileNotFoundError as exc:
        raise _ArchiveMissing() from exc
    try:
        try:
            descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        except FileNotFoundError as exc:
            raise _ArchiveMissing() from exc
        with os.fdopen(descriptor, "rb") as raw:
            info = os.fstat(raw.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_COMPRESSED:
                raise ValueError("retired_features_archive_file_limit")
            fcntl.flock(raw.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            version = _version(info)
            if expected is not None and expected != version:
                raise ValueError("retired_features_archive_changed")
            yield directory, raw, version
    finally:
        os.close(directory)


def _unchanged(directory, raw, name, version):
    if _version(os.fstat(raw.fileno())) != version or _version(os.stat(name, dir_fd=directory, follow_symlinks=False)) != version:
        raise ValueError("retired_features_archive_changed")


def _string(value):
    return None if value is None else str(value)


def _identity(section, row):
    if section == "tasks":
        kind, identifier, row_uuid, retired = "task", row.get("id"), row.get("task_uuid"), row.get("task_type") in _RETIRED
    elif section == "runs":
        kind, identifier, row_uuid, retired = "run", row.get("id"), row.get("run_uuid"), False
    elif section == "batches":
        kind, identifier, row_uuid, retired = "batch", row.get("id"), row.get("batch_uuid"), row.get("batch_type") in _RETIRED
    elif section == "batch_items":
        kind, row_uuid, retired = "link", None, False
        identifier = json.dumps([row.get("task_id"), row.get("run_id"), row.get("batch_id")], separators=(",", ":"))
    else:
        return None
    identifier = _string(identifier) if identifier is not None else "uuid:" + str(row_uuid or "")
    if identifier == "uuid:":
        raise ValueError("retired_features_archive_missing_identity")
    return (kind, identifier, _string(row_uuid), _string(row.get("task_id")), _string(row.get("task_uuid")),
            _string(row.get("run_id")), _string(row.get("batch_id")), _string(row.get("source_system")),
            _string(row.get("source_id")), retired)


def _index(conn, path):
    try:
        with _opened(path) as (directory, raw, version):
            identities = {}
            for event, name, row in _walk(raw):
                if event == "row" and name in {"tasks", "runs", "batches", "batch_items"}:
                    item = _identity(name, row)
                    key = item[:2]
                    if key in identities and identities[key] != item:
                        raise ValueError("retired_features_archive_conflicting_identity")
                    identities[key] = item
            _unchanged(directory, raw, path.name, version)
    except _ArchiveMissing:
        # 上次逐文件动作可能成功、但其队列删除尚未提交，保留已保存身份供其它分片使用。
        return
    with conn.cursor() as cur:
        # 发布混合档后、删除队列提交前可能退出。原始身份必须保留到整批完成，
        # 不能用重试时已净化的文件覆盖它；外部改写若复用身份则拒绝猜测归属。
        cur.execute(f"SELECT kind,identity,uuid,task_id,task_uuid,run_id,batch_id,source_system,source_id,retired "
                    f"FROM {postgres.qualified(_IDENTITIES)} WHERE path=%s", (str(path),))
        previous = {tuple(row.values())[:2]: tuple(row.values()) for row in cur.fetchall()}
        pending = []
        for key, item in identities.items():
            if key not in previous:
                pending.append(item)
                continue
            old = previous[key]
            if old[:-1] != item[:-1] or item[0] in {"task", "batch"} and old[-1] != item[-1]:
                raise ValueError("retired_features_archive_conflicting_identity")
        if pending:
            cur.executemany(f"INSERT INTO {postgres.qualified(_IDENTITIES)} "
                            "(path,kind,identity,uuid,task_id,task_uuid,run_id,batch_id,source_system,source_id,retired) "
                            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                            ((str(path), *item) for item in pending))
        cur.execute(f"UPDATE {postgres.qualified(_QUEUE)} SET source_version=%s WHERE path=%s", (Jsonb(version), str(path)))
    conn.commit()


def _mark_relations(conn):
    table = postgres.qualified(_IDENTITIES)
    with conn.cursor() as cur:
        # 临时生命周期的新表尚无统计信息，先采样，确保跨档关联使用身份索引。
        cur.execute(f"ANALYZE {table}")
        cur.execute(f"SELECT 1 FROM {table} WHERE kind='task' GROUP BY identity HAVING bool_or(retired) AND NOT bool_and(retired) "
                    f"UNION ALL SELECT 1 FROM {table} WHERE kind='task' AND uuid IS NOT NULL GROUP BY uuid "
                    "HAVING bool_or(retired) AND NOT bool_and(retired) LIMIT 1")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_identity")
        cur.execute(f"""SELECT 1 FROM {table} r WHERE r.kind='run'
            AND EXISTS (SELECT 1 FROM {table} t WHERE t.kind='task' AND t.retired AND
                ((r.task_id IS NOT NULL AND t.identity=r.task_id) OR (r.task_uuid IS NOT NULL AND t.uuid=r.task_uuid)))
            AND EXISTS (SELECT 1 FROM {table} t WHERE t.kind='task' AND NOT t.retired AND
                ((r.task_id IS NOT NULL AND t.identity=r.task_id) OR (r.task_uuid IS NOT NULL AND t.uuid=r.task_uuid))) LIMIT 1""")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_owner")
        cur.execute(f"""UPDATE {table} r SET retired=EXISTS(SELECT 1 FROM {table} t WHERE t.kind='task' AND t.retired
            AND ((r.task_id IS NOT NULL AND t.identity=r.task_id) OR (r.task_uuid IS NOT NULL AND t.uuid=r.task_uuid)))
            WHERE r.kind='run'""")
        cur.execute(f"SELECT 1 FROM {table} WHERE kind='run' GROUP BY identity HAVING bool_or(retired) AND NOT bool_and(retired) "
                    f"UNION ALL SELECT 1 FROM {table} WHERE kind='run' AND uuid IS NOT NULL GROUP BY uuid "
                    "HAVING bool_or(retired) AND NOT bool_and(retired) LIMIT 1")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_identity")
        cur.execute(f"""SELECT 1 FROM {table} l WHERE l.kind='link'
            AND EXISTS (SELECT 1 FROM {table} p WHERE p.retired AND
                ((p.kind='task' AND p.identity=l.task_id) OR (p.kind='run' AND p.identity=l.run_id)))
            AND EXISTS (SELECT 1 FROM {table} p WHERE NOT p.retired AND
                ((p.kind='task' AND p.identity=l.task_id) OR (p.kind='run' AND p.identity=l.run_id))) LIMIT 1""")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_owner")
        cur.execute(f"""UPDATE {table} l SET retired=EXISTS(SELECT 1 FROM {table} parent WHERE parent.retired AND
            ((parent.kind='task' AND l.task_id IS NOT NULL AND parent.identity=l.task_id)
             OR (parent.kind='run' AND l.run_id IS NOT NULL AND parent.identity=l.run_id))) WHERE l.kind='link'""")
    conn.commit()


def _references(raw):
    values, sources = set(), set()
    dedicated = False
    for event, name, row in _walk(raw):
        if event != "row" or name not in _SECTIONS:
            continue
        dedicated = dedicated or name in _DEDICATED
        for key in ("task_id", "run_id", "task_uuid", "run_uuid", "batch_id"):
            if row.get(key) is not None:
                values.add(str(row[key]))
        if name in {"tasks", "runs", "batches"} and row.get("id") is not None:
            values.add(str(row["id"]))
        if name == "run_logs" and str(row.get("log_ref", "")).startswith("run:"):
            values.add(str(row["log_ref"])[4:])
        if name == "dependencies":
            for prefix in ("parent", "child"):
                system, identifier = row.get(prefix + "_source_system"), row.get(prefix + "_source_id")
                if system is not None and identifier is not None:
                    sources.add((str(system), str(identifier)))
        if name == "diagnostic_manifests":
            manifest = row.get("manifest")
            if isinstance(manifest, dict) and isinstance(manifest.get("entries"), list):
                for entry in manifest["entries"]:
                    proposal = entry.get("proposal") if isinstance(entry, dict) else None
                    if isinstance(proposal, dict):
                        values.update(str(proposal[key]) for key in ("task_id", "run_id", "task_uuid", "run_uuid") if proposal.get(key) is not None)
    return values, sources, dedicated


def _scope(conn, values, sources):
    table = postgres.qualified(_IDENTITIES)
    result = {key: set() for key in ("task", "task_uuid", "run", "run_uuid", "batch", "source", "kept_task", "kept_task_uuid", "kept_run", "kept_run_uuid")}
    with conn.cursor() as cur:
        cur.execute(f"SELECT kind,identity,uuid,retired FROM {table} WHERE kind IN ('task','run') "
                    "AND (identity=ANY(%s) OR uuid=ANY(%s))", (list(values), list(values)))
        for row in cur.fetchall():
            if row["retired"]:
                result[row["kind"]].add(row["identity"])
                if row["uuid"]:
                    result[row["kind"] + "_uuid"].add(row["uuid"])
            else:
                result["kept_" + row["kind"]].add(row["identity"])
                if row["uuid"]:
                    result["kept_" + row["kind"] + "_uuid"].add(row["uuid"])
        cur.execute(f"""SELECT DISTINCT candidate.id FROM (
            SELECT identity AS id FROM {table} WHERE kind='batch' AND retired AND identity=ANY(%s)
            UNION SELECT batch_id AS id FROM {table} WHERE kind='task' AND retired AND batch_id=ANY(%s)
            ) candidate WHERE NOT EXISTS (SELECT 1 FROM {table} kept WHERE kept.kind IN ('task','run','link')
                AND NOT kept.retired AND kept.batch_id=candidate.id)""", (list(values), list(values)))
        result["batch"].update(row["id"] for row in cur.fetchall())
        for system, identifier in sources:
            cur.execute(f"SELECT retired FROM {table} WHERE kind='task' AND source_system=%s "
                        "AND (source_id=%s OR identity=%s)", (system, identifier, identifier))
            rows = cur.fetchall()
            if rows and all(row["retired"] for row in rows):
                result["source"].add((system, identifier))
    conn.commit()
    return result


def _related(row, scope):
    old_task = _string(row.get("task_id")) in scope["task"] or _string(row.get("task_uuid")) in scope["task_uuid"]
    old_run = _string(row.get("run_id")) in scope["run"] or _string(row.get("run_uuid")) in scope["run_uuid"]
    if (old_task or old_run) and (_string(row.get("task_id")) in scope["kept_task"]
                                or _string(row.get("task_uuid")) in scope["kept_task_uuid"]
                                or _string(row.get("run_id")) in scope["kept_run"]
                                or _string(row.get("run_uuid")) in scope["kept_run_uuid"]):
        raise ValueError("retired_features_archive_conflicting_owner")
    return old_task or old_run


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
