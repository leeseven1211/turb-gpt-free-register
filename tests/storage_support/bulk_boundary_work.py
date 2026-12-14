"""批量边界的合成连接探针，业务测试只读取能力和失效事实。"""
from unittest.mock import MagicMock, patch
from tests.storage_support.offline_orm_statements import bind_cursor, compiled_boundary

from core.storage.operations import bulk_mutations, bulk_work, bulk_control_work
from core.storage.operations.bulk_fact_work import bulk_fact_work


def chunk_callback_boundary(*, fail=False):
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value.fetchone.return_value = None
    facts = {}

    def apply(chunk, parameters, *, conn):
        facts.update(chunk=chunk, cursor=hasattr(conn, "cursor"), commit=hasattr(conn, "commit"))
        facts["work"] = conn
        if fail:
            raise RuntimeError("callback failure")
        return [{"target": 7, "status": "updated"}]

    cursor = connection.cursor.return_value.__enter__.return_value
    bind_cursor(cursor)
    with compiled_boundary(), patch.object(bulk_mutations.common, "_connect") as connect, patch.object(
        bulk_mutations, "_chunk_command", return_value={"chunk": [7]}
    ), patch.object(bulk_mutations, "_execution_fence"):
        connect.return_value.__enter__.return_value = connection
        try:
            facts["result"] = bulk_mutations.execute_chunk(
                3, 0, run_id=5, execution_id="worker", apply_chunk=apply, parameters={})
        except RuntimeError as error:
            facts["error"] = str(error)
    work = facts.pop("work")
    try:
        bulk_work._connection(work)
        facts["expired"] = False
    except RuntimeError:
        facts["expired"] = True
    return facts


def control_callback_boundary():
    connection = object()
    facts = {}
    with bulk_control_work.control_scope(connection) as work, patch(
        "core.storage.operations.store.request_run_cancel", return_value={"status": "cancelled"}
    ) as cancel:
        facts["cursor"] = hasattr(work, "cursor")
        facts["result"] = work.cancel_run(4, reason="test")
        facts["original_connection"] = cancel.call_args.kwargs["conn"] is connection
        facts["identity"] = cancel.call_args.args
    try:
        work.cancel_run(4, reason="test")
        facts["expired"] = False
    except RuntimeError:
        facts["expired"] = True
    return facts


def managed_claim_boundary():
    connection = object()
    work = bulk_fact_work(connection)
    facts = {"same_work": work is bulk_fact_work(work), "cursor": hasattr(work, "cursor")}
    with patch("core.storage.operations.bulk_execution.managed_identity", return_value=8), patch(
        "core.storage.operations.bulk.ensure_managed_claim", return_value={"id": 8}
    ) as claim, patch("core.storage.operations.bulk_execution.lock_run_account_then_task") as lock:
        facts["result"] = work.lock_run(6, claim=True)
    facts["original_connection"] = claim.call_args.args[0] is connection
    facts["claim_run"] = claim.call_args.args[1]
    facts["lock_run"] = lock.call_args.args[1]
    facts["claim_lock"] = lock.call_args.kwargs["claim"]
    return facts


def fallback_preflight_boundary(*, legacy=False):
    from core.storage.operations import bulk_preflight, plan_preflight
    from core.storage.operations.bulk_execution_work import execution_scope

    connection = object()
    targets = [{'id': 31, 'target_id': 7}]
    settings = {'auto_refresh_at_enabled': False}
    expected = [{'target_id': 31, 'status': 'ready'}]
    facts = {}
    with execution_scope(connection, read_only=True) as work, patch.object(
        bulk_preflight, 'plan_check_receipts', return_value=expected
    ) as prepare:
        value = connection if legacy else work
        facts['result'] = plan_preflight.fallback_receipts(targets, value, settings=settings)
        facts['original_connection'] = prepare.call_args.kwargs['conn'] is connection
        facts['targets'] = prepare.call_args.args[0]
        facts['settings'] = prepare.call_args.kwargs['settings']
        facts['cursor'] = hasattr(work, 'cursor')
    try:
        plan_preflight.fallback_receipts(targets, work, settings=settings)
        facts['expired'] = False
    except RuntimeError:
        facts['expired'] = True
    return facts


def reject_sql_selection_override(selection_id):
    from core.storage.operations.bulk_selection_freeze import freeze_account_selection
    return freeze_account_selection(selection_id, where_sql="TRUE")
