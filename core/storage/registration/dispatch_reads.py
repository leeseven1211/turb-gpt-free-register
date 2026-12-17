"""注册派发和自动重试使用的候选集合读取。"""
from __future__ import annotations

from psycopg.rows import dict_row
from sqlalchemy import Text, and_, case, cast, column, exists, func, select, true
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import aliased

from core.storage import postgres, records
from core.storage.orm.operation_commands import jsonb_object
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm
from core.storage.task_query_context import readonly_task_query


def _ready(ready, nested):
    return func.coalesce(ready, nested["registration_dispatch_ready"].astext, "true") != "false"


def _dispatch_rows(job):
    # 一次拆出必要的 JSONB 键，避免每取一个键都解压整份进度与配置。
    # 双重编码的旧行仍由原行表解码器处理，旧行的可见性沿用原 SQL 条件。
    is_object = func.jsonb_typeof(job.data) == "object"
    fields = ("config_snapshot", "data", "batch_workers",
              "log_file", "registration_account_task_id")
    payload = func.jsonb_to_record(case((is_object, job.data), else_=cast({}, JSONB))).table_valued(
        column("registration_dispatch_ready", Text), *(column(name, JSONB) for name in fields)
    ).render_derived(name="payload", with_types=True)
    item = payload.c
    # 顶层即使是空快照也优先。仅在它不是对象时才使用旧的嵌套快照。
    driver = case(
        (func.jsonb_typeof(item.config_snapshot) == "object", item.config_snapshot["registration_driver"]),
        else_=item.data[("config_snapshot", "registration_driver")],
    )
    statement = select(
        job.id, job.status, job.job_type, job.batch_id, job.attempt_id, job.root_job_id, job.account_id, job.email,
        item.batch_workers, item.log_file, item.registration_account_task_id, driver.label("driver"),
        case((~is_object, job.data)).label("legacy"),
    ).join_from(job, payload, true()).where(
        job.status == "pending",
        _ready(item.registration_dispatch_ready, item.data),
    ).order_by(job.id)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        rows = orm.execute_rows(cur, statement)
    for row in rows:
        legacy = row.pop("legacy")
        driver = row.pop("driver")
        if legacy is not None:
            decoded = records.merge_row(records.JOBS, {"data": legacy})
            for key in ("batch_workers", "log_file", "registration_account_task_id"):
                row[key] = decoded.get(key)
            snapshot = decoded.get("config_snapshot")
            if not isinstance(snapshot, dict):
                nested = decoded.get("data")
                snapshot = nested.get("config_snapshot") if isinstance(nested, dict) else None
            driver = snapshot.get("registration_driver") if isinstance(snapshot, dict) else None
        row["config_snapshot"] = {"registration_driver": driver}
    return rows


def pending_jobs(*, for_dispatch: bool = False) -> list[dict]:
    """常规读取仍返回完整 Job，派发预筛只携带额度与旧 worker 回退所需字段。"""
    job = MODELS["registration_jobs"]
    if for_dispatch:
        if not readonly_task_query():
            records.init()
        return _dispatch_rows(job)
    ready = _ready(job.data["registration_dispatch_ready"].astext, job.data["data"])
    return records.list_rows(records.JOBS, where=and_(job.status == "pending", ready), order_by="id")


def auto_retry_candidates(max_attempts: int, *, scan_limit: int, for_scan: bool = False) -> list[dict]:
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        job = MODELS["registration_jobs"]
        child = aliased(job)
        fields = [job.id, job.email, job.status, job.job_type, job.data,
                  func.coalesce(job.job_retry_attempt, 0).label("retry_attempt")]
        if for_scan:
            detail = jsonb_object("completed_at", job.data["completed_at"],
                                  "auto_retry_disabled", job.data["auto_retry_disabled"],
                                  "auto_retry_count", job.data["auto_retry_count"])
            fields = [job.id, case((func.jsonb_typeof(job.data) == "object", detail), else_=job.data).label("data")]
        return orm.rows(cur, job, job.status == "failed", job.job_type.in_(["registration", "registration_resume"]),
            ~exists(select(child.id).where(child.parent_job_id == job.id)),
            func.coalesce(job.job_retry_attempt, 0) < int(max_attempts), fields=fields,
            order=(job.id.desc(),), limit=scan_limit)
