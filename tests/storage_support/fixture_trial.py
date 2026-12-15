"""仅在 FixtureTrialTests 独有的临时 schema 内对照普通行读写。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import re
from tempfile import mkdtemp
from threading import Event, Lock
from time import perf_counter
from unittest.mock import patch

from core import db
from core.storage import postgres, records, registration
from core.storage.operations import common, run_progress_reads as progress
from tests.storage_support import isolation


_MIGRATIONS = "record_store_schema_migrations"
_OBSERVATIONS = "account_token_observation_seq"
_COLLECTION = "fixture_trial"
_SENTINEL = -1


class TrialFailure(RuntimeError):
    """在两次写入已经提交后模拟用例失败。"""


@dataclass(frozen=True)
class Observation:
    initial_rows: int
    collection_visible: bool
    progress_visible: bool
    export_visible: bool
    first_id: int
    final_rows: int
    updated_note: str
    export_removed: bool
    cleanup_ms: float
    init_ms: float
    total_ms: float


def _reset_caches():
    isolation.reset_cache()
    registration.reset_ready()
    progress.clear_progress_snapshot_cache()


def _manifest(cur, schema):
    cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s ORDER BY tablename", (schema,))
    tables = tuple(row[0] for row in cur.fetchall())
    if _MIGRATIONS not in tables:
        raise RuntimeError("缺少记录表迁移标记")
    cur.execute(f"SELECT version FROM {postgres.qualified(_MIGRATIONS)} ORDER BY version")
    return tables, tuple(row[0] for row in cur.fetchall())


def _elapsed(start):
    return round((perf_counter() - start) * 1000, 3)


@contextmanager
def isolated_trial(schema: str):
    if not re.fullmatch(r"test_fixturetrialtests_[0-9a-f]{8}", schema):
        raise ValueError("本实验只能使用专属测试类的独立 schema")
    isolation.require_isolated(schema)
    # 退役迁移也检查旧任务表，不能让初始化触碰外层执行器的 schema。
    with patch.dict(os.environ, ACCOUNT_TASK_DB_SCHEMA=schema, OPERATION_TASK_DB_SCHEMA=schema):
        try:
            yield _FixtureTrial(schema)
        finally:
            _reset_caches()
            records.reset_ready()


class _FixtureTrial:
    def __init__(self, schema: str):
        self.schema = isolation.require_isolated(schema)
        if common._schema_name() != schema or os.environ.get("ACCOUNT_TASK_DB_SCHEMA") != schema:
            raise RuntimeError("任务表未绑定到试验 schema")
        self._busy = Lock()
        self._last_export = None
        records.init()
        with postgres.connect() as conn, conn.cursor() as cur:
            self._original = _manifest(cur, schema)
        if not self._original[1]:
            raise RuntimeError("首次初始化未完成迁移")

    def _reuse(self):
        isolation.require_isolated(self.schema)
        with postgres.connect() as conn, conn.cursor() as cur:
            records.advisory_xact_lock(conn, f"record-store-schema:{self.schema}")
            cur.execute(f"LOCK TABLE {postgres.qualified(_MIGRATIONS)} IN SHARE MODE NOWAIT")
            if _manifest(cur, self.schema) != self._original:
                raise RuntimeError("结构或迁移标记发生变化，禁止复用")
            tables = ", ".join(postgres.qualified(t) for t in self._original[0] if t != _MIGRATIONS)
            # 不级联到实验范围之外。独立序列不随 RESTART IDENTITY 自动归零。
            cur.execute(f"LOCK TABLE {tables} IN ACCESS EXCLUSIVE MODE NOWAIT")
            cur.execute(f"TRUNCATE {tables} RESTART IDENTITY")
            cur.execute(f"ALTER SEQUENCE {postgres.qualified(_OBSERVATIONS)} RESTART")

    def residue(self):
        isolation.require_isolated(self.schema)
        with progress._PROGRESS_SNAPSHOT_CACHE_LOCK:
            cached = _SENTINEL in progress._PROGRESS_SNAPSHOT_CACHE
        return (
            records.count_rows(records.ACCOUNTS),
            postgres.load_collection(_COLLECTION)[0], cached,
            self._last_export is not None and self._last_export.exists(),
        )

    def _write(self, label):
        first = records.insert_row(records.ACCOUNTS, {"email": "first@example.test"})
        records.insert_row(records.ACCOUNTS, {"email": "second@example.test"})
        records.patch_row(records.ACCOUNTS, first, {"note": label})
        postgres.save_collection(_COLLECTION, [label])
        with progress._PROGRESS_SNAPSHOT_CACHE_LOCK:
            progress._PROGRESS_SNAPSHOT_CACHE[_SENTINEL] = (0.0, (), {"trial": label})
        db._export_domain_pool()
        if not db._DOMAIN_EMAIL_JSON.is_file():
            raise AssertionError("未生成隔离导出")
        return first

    @contextmanager
    def _exclusive(self):
        isolation.require_isolated(self.schema)
        if not self._busy.acquire(blocking=False):
            raise RuntimeError("上一轮写入尚未结束")
        try:
            yield
        finally:
            self._busy.release()

    @contextmanager
    def _export(self):
        directory = Path(mkdtemp(prefix="turb-fixture-"))
        output = directory / "trial.json"
        self._last_export = output
        try:
            with patch.multiple(db, _DOMAIN_EMAIL_JSON=output, _DATA_DIR=directory, _LOG_DIR=directory):
                yield output
        finally:
            output.with_suffix(".json.tmp").unlink(missing_ok=True)
            output.unlink(missing_ok=True)
            directory.rmdir()

    def cycle(self, *, reuse: bool, label: str) -> Observation:
        with self._exclusive():
            started = perf_counter()
            if reuse:
                self._reuse()
            else:
                isolation.truncate_schema(self.schema)
                records.reset_ready()
            _reset_caches()
            cleanup_ms = _elapsed(started)
            init_start = perf_counter()
            records.init()
            init_ms = _elapsed(init_start)
            before = self.residue()
            with self._export() as output:
                first = self._write(label)
                saved = records.get_row(records.ACCOUNTS, first)
                count = records.count_rows(records.ACCOUNTS)
            return Observation(
                *before, first, count, saved["note"], not output.exists(),
                cleanup_ms, init_ms, _elapsed(started),
            )

    def next_observation(self) -> int:
        isolation.require_isolated(self.schema)
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT nextval(%s::regclass)", (postgres.qualified(_OBSERVATIONS),))
            return int(cur.fetchone()[0])

    def fail_after_write(self):
        with self._exclusive(), self._export():
            self._write("异常样本")
            self.next_observation()
            raise TrialFailure("预期的写入后异常")

    def invalidate_marker(self):
        with self._exclusive(), postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {postgres.qualified(_MIGRATIONS)} WHERE version = %s", (self._original[1][-1],))

    @contextmanager
    def background_writer(self):
        started, finish = Event(), Event()

        def write():
            isolation.require_isolated(self.schema)
            with records.transaction() as conn:
                records.insert_row(records.ACCOUNTS, {"email": "writer@example.test"}, conn=conn)
                started.set()
                if not finish.wait(15):
                    raise TimeoutError("后台写入未收到退出通知")

        with self._exclusive(), ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(write)
            try:
                if not started.wait(10):
                    raise TimeoutError("后台写入未就绪")
                yield
            finally:
                finish.set()
                future.result(timeout=10)
