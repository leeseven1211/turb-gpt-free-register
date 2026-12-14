"""代理 ORM 用例固定最小建数，不向测试暴露表规格。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated
from tests.storage_support.orm_rows import required_payload
from tests.storage_support.proxy_record_facts import snapshot_proxy_leases as lease_snapshot


def create_lease(payload):
    require_isolated()
    return records.insert_row(records.PROXY_LEASES, {**required_payload(records.PROXY_LEASES), **payload})


def create_fetching_resource():
    require_isolated()
    return records.insert_row(records.PROXY_POOL_RESOURCES, {
        **required_payload(records.PROXY_POOL_RESOURCES), "state": "fetching",
    })
