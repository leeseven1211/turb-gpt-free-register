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
