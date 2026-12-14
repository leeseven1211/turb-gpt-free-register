"""固定 SQL 场景，只回传已加载的观测值。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def failed_transaction_does_not_schedule_or_delete_files_facts_1():
    from core.storage import retired_features as _retirement_module

    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        _retirement_module.apply_retirement(conn)
        raise RuntimeError("回滚")
