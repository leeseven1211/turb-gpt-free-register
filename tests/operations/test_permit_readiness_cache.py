"""许可初始化热命中无锁无查询，冷启动和显式重置仍可重试。"""
from concurrent.futures import ThreadPoolExecutor
from tests.storage_support import permit_readiness as facts


def test_warm_ready_returns_before_lock_and_connection():
    with facts.probe() as probe:
        probe.ready()
        probe.warm_without_lock_or_io()
        assert probe.calls() == (0, 0)


def test_concurrent_cold_start_initializes_once():
    with facts.probe() as probe, ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: facts.ensure(), range(16)))
        assert probe.calls() == (1, 1)


def test_failed_commit_is_not_cached_and_next_call_retries():
    with facts.probe() as probe:
        probe.failed_once()
        assert probe.calls() == (2, 2)


def test_schema_reset_invalidates_only_current_domain():
    with facts.probe() as probe:
        facts.ensure()
        probe.schema = "test_other_ready"
        facts.ensure()
        probe.reset()
        facts.ensure()
        assert probe.calls() == (3, 3)
        probe.schema = "test_ready"
        facts.ensure()
        assert probe.calls() == (3, 3)


def test_database_switch_and_child_pid_use_independent_keys():
    with facts.probe() as probe:
        facts.ensure()
        probe.database = "isolated-second-database"
        facts.ensure()
        assert probe.calls() == (2, 2)
        probe.database = "isolated-ready-database"
        probe.pid += 1
        facts.ensure()
        assert probe.calls() == (3, 3)
        facts.ensure()
        assert probe.calls() == (3, 3)
