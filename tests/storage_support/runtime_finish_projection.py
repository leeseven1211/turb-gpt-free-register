"""终态事务的有限离线替身，只观察同步投影调用，不连接数据库。"""
from contextlib import ExitStack, nullcontext
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.storage.operations import runtime_terminal as terminal


def finish_projection_calls(*, settlement):
    connection = SimpleNamespace(cursor=lambda: nullcontext(object()))
    run = {"id": 7, "task_id": 3, "status": "running", "batch_id": 12,
           "task_type": "plan_check", "source_system": "synthetic", "data": {},
           "parent_task_id": None, "execution_id": "original", "progress_stage": "query"}
    completed = {**run, "status": "success", "result_summary": {}}
    refresh, log, notify = Mock(), Mock(), Mock()
    with ExitStack() as stack:
        for owner, name, value in (
            (terminal._schema, "init_operation_schema", Mock()),
            (terminal._common, "_connect", lambda: nullcontext(connection)),
            (terminal._common, "_row", lambda row: dict(row)),
            (terminal.bulk_execution, "lock_run", Mock(return_value=None)),
            (terminal.entities, "first", Mock(side_effect=[run, completed])),
            (terminal.entities, "change", Mock(return_value=1)),
            (terminal, "read_legacy_stage_context", Mock(return_value={})),
            (terminal, "legacy_terminal_error_fields", Mock(return_value=((None, None, None), {}))),
            (terminal, "_insert_terminal_event", Mock(return_value=(9, "terminal-event"))),
            (terminal._projection, "_refresh_batches", refresh),
            (terminal.task_run_log, "append", log),
            (terminal, "_notify_parent_dependency_after_finish", notify),
        ):
            stack.enter_context(patch.object(owner, name, value))
        result = terminal.finish_run(7, status="success", execution_id="original",
                                     _settlement_conn=connection if settlement else None)
    return {"result": result, "refresh": refresh.call_count, "log": log.call_count,
            "notify": notify.call_count}
