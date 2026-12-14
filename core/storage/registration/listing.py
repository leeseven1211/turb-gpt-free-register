"""注册作业表格及进度视图分页。"""
from __future__ import annotations

from core.storage.operations.result_projection import public_result_status_sql
from core.operations.presentation import public_result_status
from core.storage import postgres as postgres_store, records as record_store
from core.storage.query_support import PageRequest, _connect, _facet_dict, _q, _revision
from core.storage.registration.batch_listing import (
    _batch_candidates_sql,
    _read_progress_batches,
    _read_progress_rows,
)
from core.storage.registration.list_projection import (
    _JOB_DISPLAY_STATUS,
    _JOB_TABLE_DATA_SQL,
    _PROGRESS_JOB_COLUMNS,
    _job_where,
)
from core.storage.registration.progress_reads import registration_log_bindings


def _job_revision_fingerprint(rows: list[dict]) -> list[tuple]:
    """提取任务列表/批次可见状态窄指纹，避免对整批大字典做 sort_keys 序列化。"""
    return [
        (
            row.get("id"),
            row.get("updated_at"),
            row.get("status"),
            row.get("display_status"),
            row.get("retryable"),
            row.get("retry_action"),
            row.get("account_id"),
            row.get("email"),
            row.get("progress_stage"),
            row.get("operation_run_id"),
            row.get("diagnostic_revision"),
            row.get("diagnostic_state"),
            row.get("slot_retry_count"),
        )
        for row in rows
    ]


def list_jobs(request: PageRequest, *, progress_batch_id: str = "", view: str = "", include_facets: bool = True,
              public_status: bool = False, progress_detail: bool = True) -> dict:
    from core.registration import service as service

    jobs = _q(record_store.JOBS)
    accounts = _q(record_store.ACCOUNTS)
    display_status_sql = (
        public_result_status_sql(_JOB_DISPLAY_STATUS, requested_status_expression="j.job_requested_status")
        if public_status else _JOB_DISPLAY_STATUS
    )
    where, params = _job_where(request.filters, public_status=public_status)
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    from_sql = f" FROM {jobs} j LEFT JOIN {accounts} a ON a.id = j.account_id"
    raw_page = []
    facets = {}
    progress_rows = []
    progress_batches = []
    operation_runs_relation = f"{postgres_store.schema_name()}.operation_runs"
    with _connect() as conn, conn.cursor() as cur:
        if view == "batch":
            # 新建批次确认使用全局未完成数，不受表格筛选或所选批次影响。
            cur.execute(
                f"SELECT COUNT(*) AS total, MAX(updated_at) AS latest, "
                f"COUNT(*) FILTER (WHERE status IN ('pending','running','stopping')) AS active, "
                f"(SELECT to_regclass(%s)) AS operation_runs_relation FROM {jobs}",
                (operation_runs_relation,),
            )
            aggregate = cur.fetchone()
        else:
            cur.execute(
                f"SELECT COUNT(*) AS total, MAX(j.updated_at) AS latest, "
                f"(SELECT to_regclass(%s)) AS operation_runs_relation{from_sql}{clause}",
                (operation_runs_relation, *params),
            )
            aggregate = cur.fetchone()
            page_select = (
                f"{_PROGRESS_JOB_COLUMNS}, ({_JOB_TABLE_DATA_SQL}) AS data, "
                f"({display_status_sql}) AS projected_display_status"
                if view == "table"
                else f"j.*, ({display_status_sql}) AS projected_display_status"
            )
            cur.execute(
                f"SELECT {page_select}{from_sql}{clause} "
                "ORDER BY j.id DESC LIMIT %s OFFSET %s",
                (*params, request.limit, request.offset),
            )
            raw_page = cur.fetchall()
            if include_facets:
                facet_where, facet_params = _job_where(
                    {key: value for key, value in request.filters.items() if key != "status"}, public_status=public_status)
                facet_clause = f" WHERE {' AND '.join(facet_where)}" if facet_where else ""
                cur.execute(
                    f"""
                    SELECT CASE WHEN GROUPING(status_value) = 0 THEN 'status' ELSE 'email_source' END AS facet,
                           COALESCE(status_value, source_value) AS value, COUNT(*) AS count
                      FROM (
                          SELECT ({display_status_sql}) AS status_value,
                                 LOWER(COALESCE(j.job_email_source, '')) AS source_value
                            {from_sql}{facet_clause}
                      ) AS candidates
                     GROUP BY GROUPING SETS ((status_value), (source_value))
                    """,
                    facet_params,
                )
                facets = _facet_dict(cur.fetchall())
        if view != "table":
            batch_candidates = _batch_candidates_sql(jobs)
            progress_rows = _read_progress_rows(
                cur, jobs, batch_candidates, progress_batch_id=progress_batch_id,
                view=view, progress_detail=progress_detail,
                has_operation_runs=bool(aggregate.get("operation_runs_relation")),
            )
            progress_batches = _read_progress_batches(
                cur, jobs, batch_candidates, aggregate, view=view, public_status=public_status,
            )
    page_rows = [record_store.merge_row(record_store.JOBS, row) for row in raw_page]
    projected = {int(raw["id"]): str(raw.get("projected_display_status") or "") for raw in raw_page}
    # 批次里同一个 root 可能有多次重试；重试按钮只属于当前 slot。历史
    # attempt 只需要紧凑元数据，不能为 400+ 行全部读取账号和 Attempt。
    slot_rows: dict[int, list[dict]] = {}
    for row in progress_rows:
        root_id = int(row.get("root_job_id") or row.get("id") or 0)
        slot_rows.setdefault(root_id, []).append(row)
    current_progress_rows: list[dict] = []
    for attempts in slot_rows.values():
        attempts.sort(key=lambda row: (int(row.get("retry_attempt") or 0), int(row.get("id") or 0)))
        current_progress_rows.append(attempts[-1])
    retry_rows = {
        int(row.get("id") or 0): row
        for row in [*page_rows, *current_progress_rows]
    }
    retry = service.get_retry_info_bulk(list(retry_rows.values()))
    # 列表和批次可能各有同一任务的独立字典；统一计算后更新两处展示对象。
    for row in [*page_rows, *progress_rows]:
        info = retry.get(int(row.get("id") or 0), {})
        row.update(info)
        if not info.get("display_status"):
            row["display_status"] = projected.get(int(row.get("id") or 0), row.get("status"))
    if public_status:
        # 恢复资格始终使用上面的原始记录计算，公开状态只在返回前收口。
        for row in page_rows:
            row["status"] = projected.get(int(row.get("id") or 0)) or public_result_status(row.get("status"), row)
            row["display_status"] = row["status"]
        for row in progress_rows:
            row["status"] = public_result_status(row.get("status"), row)
            row["display_status"] = public_result_status(row.get("display_status"), row)
    total = int(aggregate["total"] or 0)
    status_counts = {item["value"]: int(item["count"]) for item in facets.get("status", [])}
    status_counts["active"] = (
        int(aggregate["active"] or 0) if view == "batch"
        else sum(status_counts.get(key, 0) for key in ("pending", "running", "stopping"))
    )
    if view in {'table', 'batch'} or not progress_detail:
        binding_rows = page_rows if view == "table" else current_progress_rows
        if view == 'batch' and progress_detail:
            # 活动卡片会读取完整进度；其余可见的终态卡片只需当前诊断。
            binding_rows = [row for row in binding_rows if row.get('status') not in {
                'pending', 'running', 'stopping', 'cancelling', 'settling', 'waiting',
            }]
        # 折叠批次轮询对已成功卡片只保留日志入口，跳过冗长诊断树，展开详情时再读完整诊断。
        diag_ids = (
            {int(row["id"]) for row in binding_rows if str(row.get("status") or "").lower() != "success"}
            if view == "batch" and not progress_detail
            else None
        )
        bindings = registration_log_bindings([row["id"] for row in binding_rows], diagnostic_ids=diag_ids)
        for row in binding_rows:
            row.update(bindings.get(int(row["id"]), {}))
    return {
        "ok": True,
        "items": page_rows,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(
            total,
            aggregate["latest"],
            _job_revision_fingerprint([*page_rows, *progress_rows]),
        ),
        **({"facets": facets, "status_counts": status_counts} if include_facets or view == "batch" else {}),
        "progress_rows": progress_rows,
        "progress_batches": progress_batches,
    }
