"""诊断内部契约的固定调用；仅供合成游标观察与纯查询编译。"""
from core.storage.operations import store, diagnostic_reads, diagnostic_bulk
from core.storage.operations import diagnostic_maintenance, diagnostics, projection
from core.storage.operations import registration_completion, terminal_errors
from core.storage.operations import bulk_common, bulk_control_facts
from tests.storage_support.offline_orm_statements import bind_cursor, compiled_boundary


def operation_filter_observation(*, task_type="", exclude="", result=""):
    return store._operation_task_where(task_type=task_type, exclude=exclude, result=result)


def terminal_diagnostics(cursor, *, observations, source_systems, include_legacy=True):
    bind_cursor(cursor)
    with compiled_boundary():
        return diagnostic_bulk.write_terminal_run_diagnostics_cur(
            cursor, observations=observations, source_systems=source_systems, include_legacy=include_legacy)


def maintenance_run(cursor, run_id, *, lock=False):
    bind_cursor(cursor)
    with compiled_boundary():
        return diagnostic_maintenance.read_run_cur(cursor, run_id, lock=lock)


def prepare_diagnostic(cursor, *, run, observation, legacy, include_legacy=True):
    return diagnostics.prepare_diagnostic_cur(cursor, run=run, observation=observation,
                                               legacy=legacy, include_legacy=include_legacy)


def selected_source(cursor, *, run_alias, source_systems):
    return diagnostic_reads.selected_diagnostic_source_cur(cursor, run_alias=run_alias, source_systems=source_systems)


def validity_observation(*, run_alias, sources):
    return diagnostic_reads.diagnostic_validity_sql(run_alias=run_alias, sources=sources)


def legacy_stage(cursor, run, summary):
    return terminal_errors.read_legacy_stage_context(cursor, run, summary)


def refresh_explicit_batches(cursor, batch_ids):
    return store._refresh_batches(cursor, batch_ids)


def lock_projection_queue(cursor, queue_id):
    return store._lock_existing_projection_queue(cursor, queue_id)


def reconcile_registration(cursor, run_id):
    return registration_completion.reconcile(cursor, run_id)


def reconcile_registration_job(cursor, job_id, *, account_id):
    return registration_completion.reconcile_parent_registration_job(cursor, job_id, account_id=account_id)


def preserve_partial_counts(cursor, rows, *, by_round=False):
    return bulk_common.preserve_partial_counts_many(cursor, rows, by_round=by_round)


def cancel_owned_runs(connection, target_round_ids, *, reason):
    with connection.cursor() as cursor:
        bind_cursor(cursor)
    with compiled_boundary():
        return bulk_control_facts.cancel_owned_runs_many(connection, target_round_ids, reason=reason)


def merged_account_fixture(value):
    from core.storage import records
    return records.merge_row(records.ACCOUNTS, value)


def locks_diagnostic_run(query):
    text = str(query).replace('"', '').lower()
    return 'for update of' in text and 'operation_runs' in text
