"""账号日期的独立 SQL 读取及固定批量冻结边界。"""

from core.storage import postgres, records
from core.storage.accounts import query as compiler
from core.storage.operations import bulk_selections
from tests.storage_support.isolation import require_isolated


def freeze_date_selection(identity, specification):
    require_isolated()
    where, parameters = compiler.compile_query(specification)
    return bulk_selections.freeze_selection(identity, where_sql=where, params=parameters)


def timezone_date_values():
    require_isolated()
    from core.storage.account_dates import account_created_date_sql

    expression = account_created_date_sql()
    observed = []
    with postgres.connect() as connection, connection.cursor() as cursor:
        for zone in ("UTC", "America/Los_Angeles", "Asia/Tokyo"):
            cursor.execute("SELECT set_config('TimeZone', %s, true)", (zone,))
            cursor.execute(f"SELECT a.id, ({expression})::text FROM {postgres.qualified(records.ACCOUNTS.name)} a")
            observed.append((zone, dict(cursor.fetchall())))
    return observed
