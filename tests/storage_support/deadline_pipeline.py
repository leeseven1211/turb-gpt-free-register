"""隔离验证期限游标的参数结果、事务、异常恢复及同步往返对照。"""
from statistics import median
from time import monotonic, perf_counter
from unittest.mock import patch

from psycopg import Connection
from psycopg.errors import LockNotAvailable, QueryCanceled
from psycopg.rows import dict_row
from sqlalchemy import Integer, Text, select, update
from sqlalchemy.orm import DeclarativeBase, mapped_column

from core.storage import postgres
from core.storage.orm import runtime_access as orm
from tests.storage_support.isolation import require_isolated


class _Base(DeclarativeBase):
    pass


class _Row(_Base):
    __tablename__ = "deadline_pipeline_probe"
    id = mapped_column(Integer, primary_key=True)
    value = mapped_column(Text)


def _synchronous(self, query, params=None, **kwargs):
    postgres._apply_deadline(self._cursor, self._deadline)
    self._cursor.execute(query, params, **kwargs)
    return self


def _cursor(connection, seconds=1):
    return postgres._DeadlineConnection(connection, monotonic() + seconds).cursor()


def check_results():
    require_isolated()
    report = {}
    with postgres.connect() as conn:
        for factory in (None, dict_row):
            with conn.cursor(row_factory=factory) as raw:
                cur = postgres._DeadlineCursor(raw.connection, raw, monotonic() + 1)
                cur.execute("SELECT %s::int AS value", (42,))
                expected = {"value": 42} if factory is dict_row else (42,)
                assert cur.fetchone() == expected
                assert cur.rowcount == 1 and cur.description[0].name == "value"
        report["tuple_dict_results"] = True
        with _cursor(conn) as cur:
            cur.execute("SELECT %s::int AS value", (42,), binary=True)
            assert cur.fetchone() == (42,)
            cur.execute("CREATE TEMP TABLE deadline_pipeline_probe (id integer PRIMARY KEY, value text) ON COMMIT DROP")
            cur.execute("INSERT INTO deadline_pipeline_probe VALUES (%s,%s) RETURNING id", (1, "before"))
            assert cur.fetchone() == (1,) and cur.rowcount == 1
            cur.executemany("INSERT INTO deadline_pipeline_probe VALUES (%s,%s)", [(2, "two"), (3, "three")])
            assert cur.rowcount == 2
            cur.execute("SELECT 10; SELECT 20", ())
            assert cur.fetchone() == (10,) and cur.nextset() and cur.fetchone() == (20,)
        report["binary_returning_executemany_emptyparams_multistatement"] = True
        wrapped = postgres._DeadlineConnection(conn, monotonic() + 2)
        assert orm.change(wrapped, update(_Row).where(_Row.id == 1).values(value="after")) == 1
        assert orm.first(wrapped, select(_Row.value).where(_Row.id == 1)) == {"value": "after"}
        report["orm_rowcount_and_results"] = True
        with conn.pipeline():
            with _cursor(conn) as cur:
                cur.execute("SELECT %s::int", (77,))
                assert cur.fetchone() == (77,)
        report["existing_pipeline_fallback"] = True
        with _cursor(conn) as cur:
            for value in range(8):
                cur.execute("SELECT %s::int", (value,))
                assert cur.fetchone() == (value,)
        report["prepare_threshold"] = True
    return report


def check_failures():
    require_isolated()
    report = {}
    with postgres.connect() as conn:
        with conn.cursor() as raw:
            raw.execute("CREATE TEMP TABLE deadline_pipeline_probe (id integer PRIMARY KEY, value text) ON COMMIT DROP")
            raw.execute("INSERT INTO deadline_pipeline_probe VALUES (1,'outer')")
        before = conn.info.transaction_status
        try:
            with conn.transaction(), _cursor(conn, .02) as cur:
                cur.execute("SELECT pg_sleep(%s)", (.08,))
        except QueryCanceled as error:
            report["query_cancelled"] = error.sqlstate
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM deadline_pipeline_probe WHERE id=1")
            assert cur.fetchone() == ("outer",)
        assert conn.info.transaction_status == before
        report["savepoint_preserves_outer_write"] = True
        with conn.cursor() as raw:
            try:
                cur = postgres._DeadlineCursor(conn, raw, monotonic() - 1)
                cur.execute("SELECT 1 / %s", (0,))
            except TimeoutError:
                report["expired_before_actual"] = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            assert cur.fetchone() == (1,)
    table = postgres.qualified("deadline_pipeline_locked")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"CREATE TABLE {table} (id integer PRIMARY KEY)")
        cur.execute(f"INSERT INTO {table} VALUES (1)")
    with postgres.connect() as holder, holder.cursor() as lock:
        lock.execute(f"SELECT id FROM {table} WHERE id=1 FOR UPDATE")
        with postgres.connect() as conn:
            try:
                with conn.transaction(), _cursor(conn) as cur:
                    cur.execute(f"SELECT id FROM {table} WHERE id=%s FOR UPDATE NOWAIT", (1,))
            except LockNotAvailable as error:
                report["lock_not_available"] = error.sqlstate
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                assert cur.fetchone() == (1,)
    assert report["query_cancelled"] == "57014" and report["lock_not_available"] == "55P03"
    return report


def compare_round_trips():
    require_isolated()
    original = postgres._DeadlineCursor.execute
    elapsed = {"synchronous": [], "pipeline": []}
    with postgres.connect() as conn:
        with conn.cursor() as raw:
            raw.execute("SELECT 1")
        for ordinal in range(10):
            order = ("synchronous", "pipeline") if ordinal % 2 else ("pipeline", "synchronous")
            for mode in order:
                method = _synchronous if mode == "synchronous" else original
                with conn.cursor() as raw:
                    cur = postgres._DeadlineCursor(conn, raw, monotonic() + 1)
                    started = perf_counter()
                    method(cur, "SELECT %s::int AS value", (ordinal,))
                    assert cur.fetchone() == (ordinal,)
                    elapsed[mode].append(perf_counter() - started)
    return {mode: {"n": len(values), "median_ms": round(median(values) * 1000, 4),
                   "total_ms": round(sum(values) * 1000, 4)} for mode, values in elapsed.items()}


def check_autocommit_fallback():
    require_isolated()
    with postgres.connect(autocommit=True) as conn, \
            patch.object(Connection, "pipeline", side_effect=AssertionError("自动提交不应进入pipeline")):
        with conn.cursor() as raw:
            cur = postgres._DeadlineCursor(conn, raw, monotonic() + 1)
            cur.execute("SELECT %s::int", (88,))
            assert cur.fetchone() == (88,)
    return {"autocommit_unchanged": True}
