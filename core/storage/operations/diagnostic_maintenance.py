"""历史诊断维护用的同事务查询与清单锁。"""
from __future__ import annotations

from core.storage.operations import common
from core.storage.operations import diagnostic_revisions as revisions
from core.storage.operations.diagnostic_history_sources import attach_registration_source_cur, history_input_fingerprint_sql
from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur


def read_run_cur(cur, run_id, *, lock=False):
    identity = int(revisions.positive_id(run_id))
    cur.execute(f"SELECT r.source_system FROM {common._table('operation_runs')} r WHERE r.id=%s" +
                (" FOR UPDATE OF r" if lock else ""), (identity,))
    owner = cur.fetchone()
    if owner is None:
        return None
    # 与最终 CAS 共用来源选择；原生 Run 不依赖任何可选旧来源表。
    sources = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=(owner["source_system"],))
    source_join, _ = sources
    summary = "s.source_summary" if source_join else "r.result_summary"
    message = "s.effective_error_message" if source_join else "r.error_message"
    cur.execute(f"SELECT r.*, t.task_type, t.attempt_id, {summary} AS effective_summary, "
        f"{message} AS effective_message, {diagnostic_validity_sql(run_alias='r', sources=sources)} AS diagnostic_check "
        f"FROM {common._table('operation_runs')} r JOIN {common._table('operation_tasks')} t ON t.id=r.task_id {source_join} "
        "WHERE r.id=%s", (identity,))
    row = cur.fetchone()
    return attach_registration_source_cur(cur, dict(row)) if row else None


def input_fingerprint_cur(cur, run):
    cur.execute(f"SELECT {history_input_fingerprint_sql(run_alias='r')} AS fingerprint "
                f"FROM {common._table('operation_runs')} r WHERE r.id=%s", (run["id"],))
    return cur.fetchone()["fingerprint"]


def set_readonly_cur(cur):
    cur.execute("SET TRANSACTION READ ONLY")


def terminal_ids_cur(cur, *, after, limit):
    cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE id>%s "
                f"AND (status IN ({common._TERMINAL_STATUS_SQL}) OR "
                "(source_system='registration_jobs' AND status IN ('request_unknown','manual_reconcile'))) ORDER BY id LIMIT %s", (after, limit))
    return [str(row["id"]) for row in cur.fetchall()]


def revision_run_cur(cur, audit_id):
    cur.execute(f"SELECT run_id FROM {common._table('operation_diagnostic_revisions')} WHERE id=%s", (audit_id,))
    return cur.fetchone()


def lock_batch_cur(cur, batch_key):
    cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{common._schema_name()}:diagnostic-manifest:{batch_key}",))


def previous_change_cur(cur, key):
    cur.execute(f"SELECT * FROM {common._table('operation_diagnostic_revisions')} WHERE change_key=%s", (key,))
    return cur.fetchone()


def count_applied_cur(cur, batch_key):
    cur.execute(f"SELECT to_revision FROM {common._table('operation_diagnostic_revisions')} WHERE batch_key=%s", (batch_key,))
    return len(cur.fetchall())
