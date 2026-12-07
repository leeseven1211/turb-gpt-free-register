from functools import partial
import logging
from unittest.mock import patch

import pytest

from config import proxy as proxy_config
from core.proxy import pool as proxy_pool
from core.registration import service


def test_proxy_wait_timeout_normalization():
    assert service._normalize_proxy_wait_timeout(None) == 600
    assert service._normalize_proxy_wait_timeout("900") == 900
    assert service._normalize_proxy_wait_timeout(-1) == 0
    assert service._normalize_proxy_wait_timeout(999999) == 86400


def test_job_proxy_wait_timeout_reads_snapshot():
    assert service._job_proxy_wait_timeout({"config_snapshot": {"proxy_wait_timeout": 300}}) == 300
    assert service._job_proxy_wait_timeout({"data": {"config_snapshot": {"proxy_wait_timeout": 120}}}) == 120
    assert service._job_proxy_wait_timeout({}) == 600


@pytest.mark.parametrize("timeout", [0, 1])
def test_batch_zero_waits_for_inventory_while_positive_budget_expires(timeout):
    """注册批次的 0 必须持续等待，即使代理池全局配置了有限等待时间。"""
    clock = [0.0]
    lease = object()

    def wait_for_inventory(_seconds):
        clock[0] += 65.0

    acquire = partial(
        proxy_pool.acquire, provider="proxy_pool",
        static_urls=["http://192.0.2.1:8080"],
    )
    with patch.object(proxy_config, "PROXY_POOL_WAIT_TIMEOUT", 10), \
            patch.object(proxy_pool, "start"), patch.object(proxy_pool, "_profiles", {}), \
            patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
            patch.object(proxy_pool._stop, "wait", side_effect=wait_for_inventory), \
            patch.object(proxy_pool.store, "claim", side_effect=[None, None, lease]), \
            patch.object(service, "check_stop_requested"):
        kwargs = {
            "acquire_proxy": acquire, "job_id": 1, "batch_id": None,
            "batch_size": 1, "batch_workers": 1,
            "progress_callback": lambda _message: None,
            "log_logger": logging.getLogger(__name__),
            "timeout": service._job_proxy_wait_timeout({
                "config_snapshot": {"proxy_wait_timeout": timeout},
            }),
        }
        if timeout:
            with pytest.raises(proxy_pool.ProxyPoolTimeout):
                service._acquire_registration_proxy_with_retries(**kwargs)
        else:
            assert service._acquire_registration_proxy_with_retries(**kwargs) is lease
            assert clock[0] == 130.0
