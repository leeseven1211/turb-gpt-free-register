"""代理夹具的固定锁、事务计数与历史兼容准备。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage import records
from core.storage.proxy import leases, pool
from tests.storage_support.isolation import require_isolated


def initialize_records(*, reset=False):
    require_isolated()
    if reset:
        records.reset_ready()
    records.init()


def plan_usage(exit_ip):
    require_isolated()
    with records.transaction() as conn:
        return leases.plan_check_exit_ip_count(conn, exit_ip)


def count_leased_endpoint_owners():
    require_isolated()
    with records.transaction() as conn:
        return records.count_rows(pool.LEASES, where="state = 'leased' AND endpoint_owner", conn=conn)


def remove_legacy_delivery_state(row_id):
    require_isolated()
    return records.patch_row(pool.LEASES, row_id, {}, remove_data_keys=("delivery_state",))


@contextmanager
def capacity_locked():
    require_isolated()
    with records.transaction() as conn:
        records.advisory_xact_lock(conn, "proxy-pool-capacity")
        yield


@contextmanager
def resource_locked(row_id):
    require_isolated()
    with records.transaction() as conn:
        records.get_row(pool.RESOURCES, row_id, conn=conn, for_update=True)
        yield


@contextmanager
def anchor_locked(lease_id):
    require_isolated()
    with records.transaction() as conn:
        records.get_row_by(pool.LEASES, "lease_id", lease_id, conn=conn, for_update=True)
        yield


@contextmanager
def paused_terminal_cleanup(entered, release, assert_wait):
    require_isolated()
    original = pool._purge_old_terminal

    def slow_cleanup(conn, resource):
        entered.set()
        assert_wait(release.wait(5))
        return original(conn, resource)

    with patch.object(pool, "_purge_old_terminal", side_effect=slow_cleanup):
        yield


def initialize_operation_records():
    require_isolated()
    from core.storage.operations import store
    store.reset_ready()
    store.init()
