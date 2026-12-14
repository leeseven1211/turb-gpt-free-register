"""固定 SQL 场景，只回传已加载的观测值。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def schedule_facts_1():
    from core.storage import retired_archives as _archive_module

    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        return _archive_module.schedule_archives(conn)


def failed_transaction_does_not_schedule_and_does_not_modify_archive_facts_2():
    from core.storage import retired_archives as _archive_module

    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        _archive_module.schedule_archives(conn)
        raise RuntimeError("回滚")
