"""账号和终态历史的隔离合成建数。"""
from __future__ import annotations

import uuid
from typing import Any


def _seed_accounts(*, rows: int, record_store: Any, postgres_store: Any) -> list[int]:
    """Insert real row-level account records and return their database IDs."""
    from .isolation import require_isolated
    require_isolated()
    record_store.init()
    from psycopg.rows import dict_row

    from core.storage.records import ACCOUNTS

    account_ids: list[int] = []
    with postgres_store.connect(row_factory=dict_row) as connection:
        for index in range(rows):
            account_ids.append(
                int(
                    record_store.insert_row(
                        ACCOUNTS,
                        {
                            "email": f"performance-{index}@example.test",
                            "email_source": "synthetic",
                            "archived": False,
                            "account_status": "active",
                            "plan_type": "free",
                            "current_plan_type": "free",
                        },
                        conn=connection,
                    )
                )
            )
    return account_ids


def _seed_terminal_operation_history(
    *, rows: int, operation: Any, postgres_store: Any, account_ids: list[int],
) -> dict[str, int]:
    """在同一事务集合写入终态历史，独立来源不会进入 dispatcher 领取范围。"""
    from .isolation import require_isolated
    require_isolated()
    if rows < 2000:
        raise ValueError("任务中心历史压力要求至少 2000 条终态 task/run")
    if not account_ids:
        raise ValueError("任务中心历史压力需要至少一个合成账号")

    batch = operation.create_runtime_batch(
        batch_type="performance_history",
        title="Synthetic terminal task history for list benchmark",
        requested_count=rows,
        trigger="performance_history",
        data={"synthetic": True, "network": "none", "terminal_history": True},
    )
    batch_id = int(batch["id"])
    token = uuid.uuid4().hex
    from .history_statements import history_statements
    from core.storage.orm.session import orm_session
    statements = history_statements(rows=rows, token=token, batch_id=batch_id, account_ids=account_ids)
    with postgres_store.connect() as connection, orm_session(connection) as session:
        for statement in statements[:-1]:
            session.execute(statement, execution_options={"synchronize_session": False})
        counts = session.execute(statements[-1]).one()

    task_count, run_count, linked_count = (int(value) for value in counts)
    expected = {"tasks": rows, "runs": rows, "linked_runs": rows}
    actual = {"tasks": task_count, "runs": run_count, "linked_runs": linked_count}
    if actual != expected:
        raise RuntimeError(f"合成任务历史 bulk seed 数量异常: expected={expected} actual={actual}")
    return {"batch_id": batch_id, **actual}
