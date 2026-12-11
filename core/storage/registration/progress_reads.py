"""注册作业的历史进度和日志诊断关联读取。"""
from __future__ import annotations

from core.storage import postgres as postgres_store, records as record_store
from core.storage.query_support import _connect, _q
from core.storage.registration.list_projection import _PROGRESS_JOB_COLUMNS, _PROGRESS_SUMMARY_DATA_SQL
from core.storage.task_query_context import MISSING_SCHEMA_ERRORS


def registration_progress_history(job_id: int) -> tuple[dict | None, list[dict]]:
    """读取指定执行及同一批次根任务的历史摘要。"""
    jobs = _q(record_store.JOBS)
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"""
            WITH selected AS (
                SELECT j.id, COALESCE(j.root_job_id, j.id) AS root_id,
                       COALESCE(root.batch_id, j.batch_id) AS batch_id
                  FROM {jobs} j
                  LEFT JOIN {jobs} root ON root.id = j.root_job_id
                 WHERE j.id = %s
            )
            SELECT {_PROGRESS_JOB_COLUMNS}, selected.batch_id AS effective_batch_id,
                   CASE WHEN j.id = selected.id THEN j.data ELSE ({_PROGRESS_SUMMARY_DATA_SQL}) END AS data
              FROM selected
              JOIN {jobs} j ON j.id = selected.id OR j.root_job_id = selected.root_id
                            OR (j.id = selected.root_id AND j.root_job_id IS NULL)
              LEFT JOIN {jobs} root ON root.id = j.root_job_id
             WHERE COALESCE(root.batch_id, j.batch_id) IS NOT DISTINCT FROM selected.batch_id
             ORDER BY COALESCE(j.job_retry_attempt, 0), j.id
            """, (job_id,))
        attempts = []
        selected_job = None
        for raw in cur.fetchall():
            row = record_store.merge_row(record_store.JOBS, raw)
            row["effective_batch_id"] = raw["effective_batch_id"]
            attempts.append(row)
            if row["id"] == job_id:
                selected_job = row
        return selected_job, attempts


def registration_log_bindings(
    job_ids: list[int],
    *,
    diagnostic_ids: set[int] | None = None,
) -> dict[int, dict]:
    """批量返回日志入口及已保存的规范诊断，不在页面读取时核验证据。"""
    from core import operation_task_store
    from core.storage.operations.diagnostic_reads import apply_read_state, stored_diagnostic_sql

    ids = sorted({str(int(job_id)) for job_id in job_ids if int(job_id) > 0})
    if not ids or not postgres_store.enabled():
        return {}
    runs = operation_task_store._table("operation_runs")
    tasks = operation_task_store._table("operation_tasks")
    try:
        with _connect() as conn, conn.cursor() as cur:
            if diagnostic_ids is None:
                cur.execute(
                    f"SELECT DISTINCT ON (r.source_id) r.source_id, r.task_id AS operation_task_id, r.id AS operation_run_id, "
                    f"r.diagnostic_revision, r.diagnostic, {stored_diagnostic_sql(run_alias='r')} AS diagnostic_check FROM {runs} r "
                    f"JOIN {tasks} t ON t.id = r.task_id "
                    "WHERE r.source_system = 'registration_jobs' AND r.source_id = ANY(%s) "
                    "AND COALESCE(t.data->>'deleted_by_user', 'false') <> 'true' "
                    "ORDER BY r.source_id, r.id DESC",
                    (ids,),
                )
                bindings = {}
                for row in cur.fetchall():
                    bindings[int(row.pop('source_id'))] = apply_read_state(dict(row))
                return bindings
            diag_str_ids = sorted({str(int(job_id)) for job_id in diagnostic_ids if int(job_id) > 0})
            if not diag_str_ids:
                cur.execute(
                    f"SELECT DISTINCT ON (r.source_id) r.source_id, r.task_id AS operation_task_id, r.id AS operation_run_id "
                    f"FROM {runs} r "
                    f"JOIN {tasks} t ON t.id = r.task_id "
                    "WHERE r.source_system = 'registration_jobs' AND r.source_id = ANY(%s) "
                    "AND COALESCE(t.data->>'deleted_by_user', 'false') <> 'true' "
                    "ORDER BY r.source_id, r.id DESC",
                    (ids,),
                )
                return {int(row.pop('source_id')): dict(row) for row in cur.fetchall()}
            cur.execute(
                f"SELECT DISTINCT ON (r.source_id) r.source_id, r.task_id AS operation_task_id, r.id AS operation_run_id, "
                f"CASE WHEN r.source_id = ANY(%s) THEN r.diagnostic_revision END AS diagnostic_revision, "
                f"CASE WHEN r.source_id = ANY(%s) THEN r.diagnostic END AS diagnostic, "
                f"CASE WHEN r.source_id = ANY(%s) THEN ({stored_diagnostic_sql(run_alias='r')}) END AS diagnostic_check "
                f"FROM {runs} r "
                f"JOIN {tasks} t ON t.id = r.task_id "
                "WHERE r.source_system = 'registration_jobs' AND r.source_id = ANY(%s) "
                "AND COALESCE(t.data->>'deleted_by_user', 'false') <> 'true' "
                "ORDER BY r.source_id, r.id DESC",
                (diag_str_ids, diag_str_ids, diag_str_ids, ids),
            )
            diag_set = set(diag_str_ids)
            bindings = {}
            for row in cur.fetchall():
                sid = str(row.pop('source_id'))
                payload = dict(row)
                if sid in diag_set:
                    bindings[int(sid)] = apply_read_state(payload)
                else:
                    bindings[int(sid)] = {
                        "operation_task_id": payload.get("operation_task_id"),
                        "operation_run_id": payload.get("operation_run_id"),
                    }
            return bindings
    except MISSING_SCHEMA_ERRORS:
        return {}
