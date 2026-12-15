"""读取注册批次目录、当前尝试和展开详情所需的历史记录。"""
from __future__ import annotations

from sqlalchemy import func, select

from core.operations.presentation import public_result_status
from core.registration.batch_progress import ACTIVE_JOB_STATUSES, group_progress_batch
from core.storage import postgres as postgres_store, records as record_store
from core.storage.orm.record_entities import MODELS
from core.storage.orm.session import orm_read_session
from core.storage.query_support import _connect, _q
from core.storage.registration.batch_listing import (
    _batch_candidates_sql,
    _read_progress_batches,
    _read_progress_rows,
)
from core.storage.registration.progress_reads import registration_log_bindings


def _aggregate(conn) -> dict:
    """新建批次确认使用全局未完成数，不受当前批次影响。"""
    job = MODELS["registration_jobs"]
    relation = f"{postgres_store.schema_name()}.operation_runs"
    statement = select(
        func.count().label("total"),
        func.max(job.updated_at).label("latest"),
        func.count().filter(job.status.in_(("pending", "running", "stopping"))).label("active"),
        select(func.to_regclass(relation)).scalar_subquery().label("operation_runs_relation"),
    ).select_from(job)
    with orm_read_session(conn) as session:
        return dict(session.execute(statement).mappings().one())


def list_jobs(*, progress_batch_id: str = "", progress_detail: bool = True) -> dict:
    from core.registration import service

    jobs = _q(record_store.JOBS)
    batch_candidates = _batch_candidates_sql(jobs)
    with _connect() as conn, conn.cursor() as cur:
        aggregate = _aggregate(conn)
        rows = _read_progress_rows(
            cur, jobs, batch_candidates, progress_batch_id=progress_batch_id,
            progress_detail=progress_detail, has_operation_runs=bool(aggregate.get("operation_runs_relation")),
        )
        batches = _read_progress_batches(cur, jobs, batch_candidates, aggregate)

    batch = group_progress_batch(rows)
    # 先用原始状态判定重跑资格，再投影公开结果。历史尝试不额外查询重跑证据。
    retry = service.get_retry_info_bulk(batch.current)
    for row in batch.rows:
        info = retry.get(int(row["id"]), {})
        row.update(info)
        status = row.get("status")
        row["display_status"] = public_result_status(info.get("display_status") or status, row)
        row["status"] = public_result_status(status, row)

    # 展开时活动卡片会加载完整进度。折叠时成功卡片只需保留日志入口。
    binding_rows = batch.current
    if progress_detail:
        binding_rows = [row for row in binding_rows if row.get("status") not in ACTIVE_JOB_STATUSES]
    diag_ids = None if progress_detail else {
        int(row["id"]) for row in binding_rows if str(row.get("status") or "").lower() != "success"
    }
    bindings = registration_log_bindings([row["id"] for row in binding_rows], diagnostic_ids=diag_ids)
    for row in binding_rows:
        row.update(bindings.get(int(row["id"]), {}))
    return {
        "ok": True,
        "total": int(aggregate["total"] or 0),
        "status_counts": {"active": int(aggregate["active"] or 0)},
        "batch": batch,
        "progress_batches": batches,
    }
