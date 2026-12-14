"""批量与结算测试的固定领域初始化；隔离检查先于读写。"""
from core.storage import postgres, records
from core.storage.operations import bulk, store, permits
from tests.storage_support.isolation import require_isolated


def initialize_account_records():
    require_isolated()
    records.init()


def initialize_bulk_store():
    require_isolated()
    bulk.init()


def reset_bulk_readiness():
    bulk.reset_ready()


def initialize_operation_store():
    require_isolated()
    store.init()


def reset_operation_readiness():
    store.reset_ready()


def initialize_execution_permits():
    require_isolated()
    permits.ensure_tables()


def close_test_pools():
    postgres.close_pools()
