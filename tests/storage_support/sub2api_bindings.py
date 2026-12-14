"""Sub2API 工作区关联的历史列、同步意图及任务状态夹具。"""
from psycopg.rows import dict_row

from core.storage import postgres, records, sub2api as store, sub2api_monitor as monitor_store
from tests.storage_support.isolation import require_isolated


def remove_legacy_scope_column():
    require_isolated()
    with postgres.connect() as connection:
        connection.execute(f"ALTER TABLE {store._table()} DROP COLUMN credential_scope")


def mark_blocked_credential_identity(job_id):
    require_isolated()
    with postgres.connect() as connection:
        connection.execute(f"UPDATE {store._table()} SET status='blocked_credential_identity' WHERE id=%s", (job_id,))


def mark_legacy_filename_success(job_id):
    require_isolated()
    with postgres.connect() as connection:
        connection.execute(f"UPDATE {store._table()} SET status='success' WHERE id=%s", (job_id,))


def clear_credential_scope(credential_id, target):
    require_isolated()
    with postgres.connect() as connection:
        connection.execute(f"UPDATE {store._table()} SET credential_scope=NULL WHERE credential_id=%s AND target_key=%s",
                           (credential_id, target))


def queue_binding_job_for_run(credential_id, target):
    require_isolated()
    with postgres.connect() as connection:
        connection.execute(f"UPDATE {store._table()} SET status='queued',run_id=1 WHERE credential_id=%s AND target_key=%s",
                           (credential_id, target))


def delete_codex_credential(credential_id):
    require_isolated()
    return records.delete_rows(records.CODEX_CREDENTIALS, [credential_id])


def queue_monitor_intent(backend, intent):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection:
        monitor_store.queue_sync_many(connection, backend, [intent])


def queue_monitor_intent_in_record_transaction(backend, intent):
    require_isolated()
    with records.transaction() as connection:
        monitor_store.queue_sync_many(connection, backend, [intent])
