"""性能基准的限定建数与初始化能力；数据库模块不进入工具调用方。"""
from core.storage import postgres, records
from core.storage.operations import store
from .isolation import require_isolated
from .performance_seed import _seed_accounts, _seed_terminal_operation_history


def seed_accounts(rows):
    require_isolated()
    return _seed_accounts(rows=rows, record_store=records, postgres_store=postgres)


def seed_history(*, rows, account_ids):
    require_isolated()
    return _seed_terminal_operation_history(rows=rows, operation=store, postgres_store=postgres,
                                            account_ids=account_ids)


def initialize_operations():
    require_isolated()
    store.init()


def initialize_legacy():
    require_isolated()
    from core.storage.operations import legacy_task_store
    records.init()
    legacy_task_store.init()


def initialize_task_center():
    initialize_legacy()
    store.init()
