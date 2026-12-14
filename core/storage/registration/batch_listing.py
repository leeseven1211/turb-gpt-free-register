"""注册批次的可见槽位、目录统计和目录缓存。"""
from __future__ import annotations

import threading
import time
from copy import deepcopy

from core.storage.operations.result_projection import public_result_status_sql
from core.storage import postgres as postgres_store, records as record_store
from core.storage.query_support import _text
from core.storage.registration.list_projection import (
    _PROGRESS_JOB_COLUMNS,
    _PROGRESS_SUMMARY_DATA_SQL,
    _PROGRESS_SUMMARY_STAGE_COLUMNS,
    _progress_data_sql,
)


_PROGRESS_BATCHES_CACHE: dict[tuple, tuple[float, tuple[int, str, int], list[dict]]] = {}
_PROGRESS_BATCHES_CACHE_LOCK = threading.RLock()
_PROGRESS_BATCHES_CACHE_MAX = 16
_PROGRESS_BATCHES_CACHE_TTL = 60.0


def clear_progress_batches_cache() -> None:
    """清空注册批次目录摘要缓存。"""
    with _PROGRESS_BATCHES_CACHE_LOCK:
        _PROGRESS_BATCHES_CACHE.clear()


def _batch_candidates_sql(jobs: str) -> str:
    # 先按现有批次和根任务索引确定候选行，再读取候选任务的进度 JSON。
    # 仅当显式根任务的批次为 NULL 或根任务缺失时才使用当前任务的批次。
    return f"""
            SELECT j.id, selected.batch_id, COALESCE(root.created_at, j.created_at) AS slot_created_at
              FROM selected_batch selected
              JOIN {jobs} root ON root.batch_id = selected.batch_id
              JOIN {jobs} j ON j.root_job_id = root.id
            UNION ALL
            SELECT j.id, selected.batch_id, COALESCE(root.created_at, j.created_at) AS slot_created_at
              FROM selected_batch selected
              JOIN {jobs} j ON j.batch_id = selected.batch_id
              LEFT JOIN {jobs} root ON root.id = j.root_job_id
             WHERE root.batch_id IS NULL
    """


def _read_progress_rows(
    cur, jobs: str, batch_candidates: str, *,
    progress_batch_id: str, view: str, progress_detail: bool, has_operation_runs: bool,
) -> list[dict]:
    progress_data = _progress_data_sql(has_operation_runs) if progress_detail else _PROGRESS_SUMMARY_DATA_SQL
    progress_stage_columns = "" if progress_detail else _PROGRESS_SUMMARY_STAGE_COLUMNS
    selected_batch_id = _text(progress_batch_id)
    if selected_batch_id:
        selected_batch_sql = "SELECT %s::text"
        selected_batch_params = (selected_batch_id,)
    else:
        selected_batch_sql = f"""
            SELECT COALESCE(latest_root.batch_id, latest.batch_id)
              FROM {jobs} latest
              LEFT JOIN {jobs} latest_root ON latest_root.id = COALESCE(latest.root_job_id, latest.id)
             WHERE NULLIF(COALESCE(latest_root.batch_id, latest.batch_id), '') IS NOT NULL
             ORDER BY latest.id DESC LIMIT 1
        """
        selected_batch_params = ()
    if view == "batch" and not progress_detail:
        cur.execute(
            f"""
            WITH selected_batch(batch_id) AS ({selected_batch_sql}),
            candidates AS MATERIALIZED ({batch_candidates}),
            slot_summary AS (
                SELECT COALESCE(j.root_job_id, j.id) AS slot_root_id,
                       candidate.batch_id AS effective_batch_id,
                       MIN(j.created_at) AS slot_min_created_at,
                       MAX(COALESCE(j.job_retry_attempt, 0)) AS slot_max_retry_attempt,
                       MIN(j.job_batch_index) FILTER (WHERE j.root_job_id IS NULL) AS root_batch_index
                  FROM candidates candidate
                  JOIN {jobs} j ON j.id = candidate.id
                 GROUP BY 1, 2
            ),
            current_slot AS (
                SELECT DISTINCT ON (COALESCE(j.root_job_id, j.id))
                       j.id,
                       COALESCE(j.root_job_id, j.id) AS slot_root_id,
                       candidate.batch_id AS effective_batch_id
                  FROM candidates candidate
                  JOIN {jobs} j ON j.id = candidate.id
                 ORDER BY COALESCE(j.root_job_id, j.id),
                          COALESCE(j.job_retry_attempt, 0) DESC,
                          j.id DESC
            )
            SELECT {_PROGRESS_JOB_COLUMNS},
                   ({progress_data}) AS data,
                   cs.effective_batch_id,
                   ss.slot_min_created_at,
                   ss.slot_max_retry_attempt,
                   ss.root_batch_index
                   {progress_stage_columns}
              FROM current_slot cs
              JOIN slot_summary ss
                ON ss.slot_root_id = cs.slot_root_id
               AND ss.effective_batch_id = cs.effective_batch_id
              JOIN {jobs} j ON j.id = cs.id
             ORDER BY COALESCE(ss.root_batch_index, j.job_batch_index, 0), j.id
            """,
            selected_batch_params,
        )
    else:
        cur.execute(
            f"""
            WITH selected_batch(batch_id) AS ({selected_batch_sql}),
            candidates AS MATERIALIZED ({batch_candidates})
            SELECT {_PROGRESS_JOB_COLUMNS},
                   ({progress_data}) AS data,
                   candidate.batch_id AS effective_batch_id
                   {progress_stage_columns}
              FROM candidates candidate
              JOIN {jobs} j ON j.id = candidate.id
             ORDER BY COALESCE(j.job_batch_index, 0), j.id
            """,
            selected_batch_params,
        )
    progress_rows = []
    for raw_progress in cur.fetchall():
        merged_progress = record_store.merge_row(record_store.JOBS, raw_progress)
        if raw_progress.get("effective_batch_id"):
            merged_progress["effective_batch_id"] = str(raw_progress.get("effective_batch_id"))
        if not progress_detail:
            merged_progress["recorded_progress"] = raw_progress["recorded_progress"]
        if "slot_min_created_at" in raw_progress and raw_progress.get("slot_min_created_at") is not None:
            merged_progress["slot_min_created_at"] = raw_progress["slot_min_created_at"]
        if "slot_max_retry_attempt" in raw_progress and raw_progress.get("slot_max_retry_attempt") is not None:
            merged_progress["slot_retry_count"] = int(raw_progress["slot_max_retry_attempt"] or 0)
        if "root_batch_index" in raw_progress and raw_progress.get("root_batch_index") is not None:
            merged_progress["slot_batch_index"] = int(raw_progress["root_batch_index"])
        progress_rows.append(merged_progress)
    return progress_rows


def _read_progress_batches(
    cur, jobs: str, batch_candidates: str, aggregate: dict, *, view: str, public_status: bool,
) -> list[dict]:
    batch_status_sql = (
        public_result_status_sql("j.status", requested_status_expression="j.job_requested_status")
        if public_status else "j.status"
    )
    batches_sql = f"""
        WITH selected_batch AS MATERIALIZED (
            SELECT COALESCE(root.batch_id, j.batch_id) AS batch_id, MAX(j.id) AS latest_job_id
              FROM {jobs} j
              LEFT JOIN {jobs} root ON root.id = j.root_job_id
             WHERE NULLIF(COALESCE(root.batch_id, j.batch_id), '') IS NOT NULL
             GROUP BY 1
             ORDER BY MAX(j.id) DESC
             LIMIT 30
        ), candidates AS ({batch_candidates}), mapped AS (
            SELECT j.id, {batch_status_sql} AS status,
                   COALESCE(j.job_retry_attempt, 0) AS retry_attempt,
                   candidate.batch_id AS effective_batch_id,
                   BOOL_OR(j.parent_job_id IS NOT NULL) OVER (PARTITION BY candidate.batch_id) AS batch_has_retries,
                   COALESCE(j.root_job_id, j.id) AS slot_root_id,
                   candidate.slot_created_at
              FROM candidates candidate
              JOIN {jobs} j ON j.id = candidate.id
        ), current_slot AS (
            SELECT DISTINCT ON (effective_batch_id, slot_root_id) *
              FROM mapped
             ORDER BY effective_batch_id, slot_root_id,
                      retry_attempt DESC, id DESC
        )
        SELECT effective_batch_id AS batch_id,
               selected.latest_job_id,
               MIN(slot_created_at) AS created_at,
               COUNT(*) AS total,
               COUNT(*) FILTER (WHERE status = 'success') AS success,
               COUNT(*) FILTER (WHERE status = 'failed') AS failed,
               COUNT(*) FILTER (WHERE status = 'partial_success') AS partial_success,
               COUNT(*) FILTER (WHERE status = 'request_unknown') AS request_unknown,
               COUNT(*) FILTER (WHERE status = 'manual_reconcile') AS manual_reconcile,
               COUNT(*) FILTER (WHERE status = 'stopped') AS stopped,
               COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled,
               COUNT(*) FILTER (WHERE status = 'running') AS running,
               COUNT(*) FILTER (WHERE status = 'stopping') AS stopping,
               COUNT(*) FILTER (WHERE status = 'pending') AS pending,
               BOOL_OR(batch_has_retries) AS is_retry
          FROM current_slot
          JOIN selected_batch selected ON selected.batch_id = current_slot.effective_batch_id
         GROUP BY effective_batch_id, selected.latest_job_id
         ORDER BY selected.latest_job_id DESC
        """
    cached_batches = None
    batches_cache_key = None
    batches_watermark = None
    if view == "batch":
        batches_cache_key = (postgres_store.schema_name(), bool(public_status))
        batches_watermark = (
            int(aggregate["total"] or 0),
            str(aggregate["latest"] or ""),
            int(aggregate.get("active") or 0),
        )
        now_mono = time.monotonic()
        with _PROGRESS_BATCHES_CACHE_LOCK:
            entry = _PROGRESS_BATCHES_CACHE.get(batches_cache_key)
            if entry and entry[1] == batches_watermark and (now_mono - entry[0]) < _PROGRESS_BATCHES_CACHE_TTL:
                cached_batches = deepcopy(entry[2])
    if cached_batches is not None:
        progress_batches = cached_batches
    else:
        cur.execute(batches_sql)
        progress_batches = []
        for batch in cur.fetchall():
            counts = {
                key: int(batch.get(key) or 0)
                for key in ("success", "failed", "partial_success", "request_unknown", "manual_reconcile", "stopped", "cancelled", "running", "stopping", "pending")
            }
            if public_status:
                counts.pop("request_unknown", None)
                counts.pop("manual_reconcile", None)
            counts["active"] = sum(counts[key] for key in ("running", "stopping", "pending"))
            progress_batches.append({
                "batch_id": str(batch.get("batch_id") or ""),
                "latest_job_id": int(batch.get("latest_job_id") or 0),
                "created_at": str(batch.get("created_at") or ""),
                "total": int(batch.get("total") or 0),
                "kind": "registration",
                "has_retries": bool(batch.get("is_retry")),
                "status_counts": counts,
            })
        if view == "batch" and batches_cache_key is not None and batches_watermark is not None:
            now_mono = time.monotonic()
            with _PROGRESS_BATCHES_CACHE_LOCK:
                if len(_PROGRESS_BATCHES_CACHE) >= _PROGRESS_BATCHES_CACHE_MAX:
                    _PROGRESS_BATCHES_CACHE.pop(next(iter(_PROGRESS_BATCHES_CACHE)))
                _PROGRESS_BATCHES_CACHE[batches_cache_key] = (
                    now_mono, batches_watermark, deepcopy(progress_batches),
                )
    return progress_batches
