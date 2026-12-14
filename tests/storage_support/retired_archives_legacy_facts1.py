"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def pending_files_bridge_drains_archives_without_bootstrap_queue_statement_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT to_regclass(%s) AS name", (postgres.qualified("retired_feature_bootstrap_cleanup"),))
        return cursor.fetchall() if cursor.description else []
