"""用真实批量操作打开未提交窗口，另一条隔离连接可并发尝试认领。"""
from contextlib import contextmanager, nullcontext
from unittest.mock import patch
from uuid import uuid4

from psycopg.errors import LockNotAvailable

from core.storage.operations import bulk, bulk_batches, bulk_control_requests, bulk_projection, bulk_runtime
from tests.storage_support.isolation import require_isolated


@contextmanager
def projecting_one(batch_id):
    require_isolated()
    with bulk_projection.connect() as conn:
        with patch.object(bulk_projection, "connect", return_value=nullcontext(conn)):
            processed = bulk.project_batch(batch_id, limit=1)
        assert processed == 1
        yield


@contextmanager
def materializing_one(batch_id):
    require_isolated()
    with bulk_batches.connect() as conn:
        with patch.object(bulk_batches, "connect", return_value=nullcontext(conn)):
            rows = bulk.materialize_targets(batch_id, limit=1)
        assert len(rows) == 1
        yield


@contextmanager
def applying_control(batch_id, action, *, rollback=False):
    require_isolated()
    with bulk_control_requests.connect() as conn:
        with patch.object(bulk_control_requests, "connect", return_value=nullcontext(conn)):
            bulk.request_control(
                batch_id, request_key=uuid4().hex, action=action, expected_control_revision=1,
            )
        yield
        if rollback:
            conn.rollback()


@contextmanager
def advancing_expand_cursor(batch_id):
    require_isolated()
    with bulk_runtime.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {bulk_runtime.table('operation_batch_controls')} "
            "SET last_expand_at=clock_timestamp() WHERE batch_id=%s", (batch_id,),
        )
        assert cur.rowcount == 1
        yield


@contextmanager
def expect_unrelated_lock_failure():
    require_isolated()
    error = LockNotAvailable("模拟后续轮次查询锁超时")
    with patch.object(bulk_runtime, "_earlier_chain_open", side_effect=error):
        try:
            yield
        except LockNotAvailable as exc:
            assert exc is error
        else:
            raise AssertionError("丢失轮次查询的原始锁异常")
