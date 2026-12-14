"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def _account_json_reads_facts_1():
    require_isolated()
    function = postgres.qualified("observe_dashboard_json")
    sequence = postgres.qualified("dashboard_json_reads")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"CREATE SEQUENCE IF NOT EXISTS {sequence}")
        cur.execute(f"ALTER SEQUENCE {sequence} RESTART WITH 1")
        cur.execute(
            f"CREATE OR REPLACE FUNCTION {function}(value jsonb) RETURNS jsonb\n        LANGUAGE plpgsql VOLATILE AS $$\n        BEGIN\n            PERFORM nextval('{sequence}');\n            RETURN value;\n        END $$"
        )
