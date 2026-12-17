"""完整三项事务的隔离夹具，避免冷规划使软分片抢先结束测试组。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage.operations import admission_work
from tests.storage_support.isolation import require_isolated


@contextmanager
def complete_test_group():
    require_isolated()
    original = admission_work.try_admit_managed_many

    def complete(requests, **kwargs):
        assert len(requests) == 3
        kwargs["soft_seconds"] = 2.0
        return original(requests, **kwargs)

    with patch.object(admission_work, "try_admit_managed_many", complete):
        yield
