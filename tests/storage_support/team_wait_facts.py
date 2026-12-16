"""Team 等待展示用例的隔离事实准备。"""
from __future__ import annotations

from sqlalchemy import update

from core import operation_task_store
from core.storage.orm.runtime_access import change
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from tests.storage_support.isolation import require_isolated
from tests.storage_support.operations_query_facts import create_query_task


def create_waiting_case(*, reason="waiting_child", parent_status="queued", child_status="running",
                        source="team_management", child_round_matches=True, ordinal=0, total=1,
                        newer_run=False, child_summary=None):
    require_isolated()
    parent_id, parent_runs = create_query_task(
        "wait-parent", task_type="team_member_remove", status=parent_status, runs=2 if newer_run else 1,
    )
    child_id, child_runs = create_query_task("wait-child", task_type="team_member_remove", status=child_status,
                                           summary=child_summary)
    parent_run = parent_runs[0]
    child_run = child_runs[0]
    data = {"team_id": 3, "unique_count": total, "remove_ordinal": ordinal,
            "remove_round_run_id": parent_run, "remove_child_task_id": child_id,
            "remove_child_run_id": child_run, "last_requeue_reason": reason}
    with operation_task_store._connect() as conn:
        change(conn, update(Task).where(Task.id.in_([parent_id, child_id])).values(source_system=source, team_id=3))
        change(conn, update(Task).where(Task.id == child_id).values(parent_task_id=parent_id, root_task_id=parent_id))
        change(conn, update(Run).where(Run.id.in_([*parent_runs, child_run])).values(source_system=source))
        change(conn, update(Run).where(Run.id == parent_run).values(data=data))
        change(conn, update(Run).where(Run.id == child_run).values(data={
            "identity_child": True, "coordinator_run_id": parent_run if child_round_matches else parent_run + 5000,
        }))
    return parent_id, parent_runs, child_id, child_run
