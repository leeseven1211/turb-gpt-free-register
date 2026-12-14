"""固定表身份与筛选的隔离合成记录，不透传 SQL 或连接。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated


def count_proxy_leases():
    require_isolated()
    return records.count_rows(records.PROXY_LEASES)


def count_proxy_pool_resources():
    require_isolated()
    return records.count_rows(records.PROXY_POOL_RESOURCES)


def create_proxy_leases(payload):
    require_isolated()
    return records.insert_row(records.PROXY_LEASES, payload)


def create_proxy_pool_resources(payload):
    require_isolated()
    return records.insert_row(records.PROXY_POOL_RESOURCES, payload)


def find_proxy_leases_by_lease_id(value):
    require_isolated()
    return records.get_row_by(records.PROXY_LEASES, 'lease_id', value)


def find_proxy_pool_resources_by_resource_id(value):
    require_isolated()
    return records.get_row_by(records.PROXY_POOL_RESOURCES, 'resource_id', value)


def list_proxy_leases_active():
    require_isolated()
    return records.list_rows(records.PROXY_LEASES, where='"state" IN (\'pending\', \'leased\', \'recent\')')


def list_proxy_pool_resources_failed():
    require_isolated()
    return records.list_rows(records.PROXY_POOL_RESOURCES, where="state = 'failed'")


def snapshot_proxy_leases(row_id):
    require_isolated()
    return records.get_row(records.PROXY_LEASES, row_id)


def snapshot_proxy_pool_resources(row_id):
    require_isolated()
    return records.get_row(records.PROXY_POOL_RESOURCES, row_id)


def update_proxy_leases(row_id, changes):
    require_isolated()
    return records.patch_row(records.PROXY_LEASES, row_id, changes)


def update_proxy_pool_resources(row_id, changes):
    require_isolated()
    return records.patch_row(records.PROXY_POOL_RESOURCES, row_id, changes)
