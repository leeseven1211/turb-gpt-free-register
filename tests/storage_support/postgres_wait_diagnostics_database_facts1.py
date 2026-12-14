"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def lock_timeout_preserves_driver_error_and_hides_statement_facts_1():
    require_isolated()
    table = postgres.qualified("test_private_wait_relation")
    with postgres.connect() as conn, conn.cursor() as cursor:
        cursor.execute(f"SELECT id FROM {table}")
        observed_1 = cursor.fetchone()
    return observed_1


def lock_timeout_preserves_driver_error_and_hides_statement_facts_2():
    require_isolated()
    table = postgres.qualified("test_private_wait_relation")
    with postgres.connect() as waiting, waiting.cursor() as other:
        other.execute("SET LOCAL lock_timeout = '80ms'")
        other.execute(f"SELECT id FROM {table}")
