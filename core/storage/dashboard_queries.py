"""仪表盘跨领域汇总查询。"""
from __future__ import annotations

from core.storage.operations.result_projection import public_result_status_sql
from core.storage import records as record_store
from core.storage.orm import cleanbiz_dashboard as dashboard_queries
from core.storage.email.listing import _pool_union
from core.storage.query_support import _connect, _q
from core.storage.registration.list_projection import _JOB_DISPLAY_STATUS


def dashboard_aggregates(*, public_status: bool = False, include_email_status: bool = True) -> dict:
    accounts = _q(record_store.ACCOUNTS)
    jobs = _q(record_store.JOBS)
    email_statistics = {}
    with _connect() as conn, conn.cursor() as cur:
        account_counts = dashboard_queries.account_counts(conn)
        plans = dashboard_queries.plans(conn)
        status_sql = (
            public_result_status_sql("p.display_status", requested_status_expression="p.job_requested_status")
            if public_status else "p.display_status"
        )
        cur.execute(
            f"""WITH dashboard_jobs AS MATERIALIZED (
                SELECT j.id AS job_id, j.status, j.created_at, j.account_id,
                       j.job_requested_status,
                       j.job_config_password_enabled, j.job_config_plan_check_enabled,
                       j.job_config_twofa_enabled, j.job_config_codex_enabled
                  FROM {jobs} j
            ),
            displayed_jobs AS MATERIALIZED (
                SELECT j.job_id, j.created_at, j.job_requested_status,
                       {_JOB_DISPLAY_STATUS} AS display_status
                  FROM dashboard_jobs j
                  LEFT JOIN {accounts} a ON a.id = j.account_id
            ),
            folded_jobs AS MATERIALIZED (
                SELECT p.created_at, {status_sql} AS status FROM displayed_jobs p
            )
            SELECT COALESCE(status, 'unknown') AS status, COUNT(*) AS count,
                   COUNT(*) FILTER (
                       WHERE LEFT(created_at, 10) = TO_CHAR(CURRENT_DATE, 'YYYY-MM-DD')
                   ) AS today_count
              FROM folded_jobs GROUP BY 1"""
        )
        job_rows = cur.fetchall()
        job_counts = {str(row["status"]): int(row["count"]) for row in job_rows}
        today_counts = {
            str(row["status"]): int(row["today_count"])
            for row in job_rows if row["today_count"]
        }
        if include_email_status:
            pool = _pool_union()
            cur.execute(f"SELECT source, COALESCE(status, 'available') AS status, COUNT(*) AS count FROM ({pool}) p GROUP BY source, status")
            email_statistics["email_status_rows"] = [dict(row) for row in cur.fetchall()]
        codex_row = dashboard_queries.codex_counts(conn)

    return {
        "accounts": {key: int(value or 0) for key, value in account_counts.items()} | {"plans": plans},
        "jobs": {"total": sum(job_counts.values()), "counts": job_counts, "today_counts": today_counts},
        **email_statistics,
        "codex": {
            "total": int(codex_row.get("total") or 0),
            "exported": int(codex_row.get("exported") or 0),
            "pending": int(codex_row.get("total") or 0) - int(codex_row.get("exported") or 0),
        },
    }
