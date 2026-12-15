"""账号集合流程的 SQL 计数与分块观测。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage.operations import bulk_submission
from core.storage.operations import common
from tests.storage_support.email_secret_reads import _CursorCounter
from tests.storage_support.isolation import require_isolated


class OperationQueryCapture:
    def __init__(self, statements):
        self._connect = common._connect
        self._statements = statements

    @contextmanager
    def observe(self):
        require_isolated()
        @contextmanager
        def counted():
            with self._connect() as connection:
                yield _CursorCounter(connection, self._statements)
        with patch.object(common, "_connect", counted):
            yield


@contextmanager
def observe_spec_chunks(*, fail_after_write=False):
    require_isolated()
    sizes = []
    original = bulk_submission.create_specs
    def create(specs, *, conn):
        sizes.append(len(specs))
        result = original(specs, conn=conn)
        if fail_after_write:
            raise RuntimeError("块提交前故障")
        return result
    with patch.object(bulk_submission, "create_specs", create):
        yield sizes
