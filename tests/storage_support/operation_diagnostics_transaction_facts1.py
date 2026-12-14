"""固定 SQL 场景，只回传已加载的观测值。"""

from contextlib import contextmanager
from core.storage.operations import common
from core.storage.operations import runtime
from tests.storage_support.isolation import require_isolated


def marker_write_failure_rolls_back_columns_facts_1():
    case_version_table = common._table("operation_schema_migrations")
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {case_version_table} ADD CHECK (version < 5)")


@contextmanager
def fence_and_outer_transaction_rollback_leave_no_diagnostic_facts_2(observation, run_id):
    require_isolated()
    with common._connect() as conn:
        row = runtime.finish_run(
            run_id, status="failed", diagnostic=observation, execution_id=f"execution-{run_id}", _settlement_conn=conn
        )
        yield row["diagnostic_revision"]
