"""固定记录与操作存储生命周期，保留运行时替换。"""
from core.storage import records
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def operation_init():
    require_isolated()
    return store.init()


def operation_reset_ready():
    require_isolated()
    return store.reset_ready()


def record_init():
    require_isolated()
    return records.init()


def record_reset_ready():
    require_isolated()
    return records.reset_ready()

def reset_postgres_cache():
    from core.storage import postgres
    postgres.reset_cache()


def initialize_team_schema():
    require_isolated()
    from core.storage.teams import schema
    schema.reset_ready()
    schema.init()

def initialize_legacy_task_store():
    require_isolated()
    from core import account_task_store
    return account_task_store.init()
