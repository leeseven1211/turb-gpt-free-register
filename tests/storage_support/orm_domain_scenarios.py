"""ORM 领域回归的固定底层夹具，业务断言仍在测试。"""

from core.storage import postgres, records
from core.storage.operations import permits
from core.storage.sales import shops, sources
from tests.storage_support.isolation import require_isolated


def ensure_permit_tables():
    require_isolated()
    permits.ensure_tables()


def admit_single(execution_key, execution_id):
    require_isolated()
    policy = lambda connection: ([{"kind": "global", "key": "all", "limit": 1, "units": 1}], 3, [])
    claim = lambda connection, generation: {"id": 1}
    return permits.try_admit(
        execution_key=execution_key,
        task_type="synthetic",
        execution_id=execution_id,
        run_id=None,
        batch_key="",
        owner=permits.current_owner(),
        metadata={},
        policy=policy,
        claim=claim,
    )


def observe_waiting_requests(requests):
    require_isolated()
    policy = lambda connection: [([{"kind": "global", "key": "all", "limit": 1}], 1, []) for _ in requests]
    return permits.observe_waiting_many(requests, policy=policy)


def write_collection_fixture():
    require_isolated()
    postgres.save_collection("synthetic-null", None)
    postgres.save_collection("synthetic-data", {"中文": [None, False, 1]})


def read_null_collection():
    require_isolated()
    return postgres.load_collection("synthetic-null")


def read_data_collection():
    require_isolated()
    return postgres.load_collection("synthetic-data")


def rollback_shop_and_source(shop_id):
    require_isolated()
    with records.transaction() as connection:
        shops.patch_shop(shop_id, {"name": "回滚名称"}, conn=connection)
        sources.save_source({"id": "rolledback"}, conn=connection)
        raise RuntimeError("回滚")
