"""历史账号事件与注册事实事件的兼容投影。"""
from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import aliased

from core.operations.stages import normalize_stage
from core.storage import postgres, registration
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.operations.projection_account_events import _upsert_account_event as _upsert_account_event
from core.storage.operations.projection_event_writer import write_events
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_entities import OperationBatch as Batch
from core.storage.orm.record_entities import MODELS
from core.storage.orm.registration_entities import (
    RegistrationEvent as Fact, RegistrationFact as Attempt, RegistrationRun as Run,
)
from core.storage.registration import projection_pending


def _compat_registration_event_detail(event: dict) -> tuple[str, str, dict, str | None, str | None]:
    raw_detail = _common._decode(event.get("detail"))
    detail = dict(raw_detail) if isinstance(raw_detail, dict) else {}
    event_type = str(event.get("event_type") or "checkpoint")[:120]
    level = str(event.get("level") or "INFO").upper()
    stage = str(detail.get("stage") or detail.get("current_stage") or event.get("checkpoint") or "event")
    # 旧详情中的业务字段保留，补齐当前事件展示所需的兼容键。
    compatibility = {
        "stage": stage, "raw_stage": stage,
        "state_before": detail.get("state_before"),
        "state_after": detail.get("state_after"),
        "duration_ms": detail.get("duration_ms"),
        "wait_reason": detail.get("wait_reason"),
        "error": detail.get("error"),
    }
    detail.update(compatibility)
    error_value = compatibility["error"]
    if isinstance(error_value, dict):
        error_value = error_value.get("message") or error_value.get("code") or str(error_value)
    error_value = str(error_value or "").strip() or (str(event.get("message") or "").strip() if level == "ERROR" else "")
    return normalize_stage(stage), event_type, detail, error_value or None, level


def _registration_event_candidates(cur, batch_source_id: str) -> list[dict]:
    """按三个来源索引取候选，再用旧 COALESCE 归属规则复核。"""
    jobs = _common._table("registration_jobs")
    events = _common._table("registration_events")
    attempts = _common._table("registration_attempts")
    runs = _common._table("registration_runs")
    cur.execute(
        f"""
        WITH batch_jobs AS (
            SELECT id FROM {jobs} WHERE batch_id=%s
        ), roots AS (
            SELECT a.id FROM batch_jobs j JOIN {attempts} a ON a.root_job_id=j.id
            UNION ALL
            SELECT a.id FROM batch_jobs j JOIN {attempts} a ON a.source_root_job_id=j.id
            WHERE a.root_job_id IS NULL
        ), candidate_ids AS (
            SELECT e.id
            FROM batch_jobs j JOIN {events} e ON e.job_id=j.id
            UNION
            SELECT e.id
            FROM batch_jobs j JOIN {runs} rr ON rr.job_id=j.id
            JOIN {events} e ON e.run_id=rr.id
            WHERE e.job_id IS NULL
            UNION
            SELECT e.id
            FROM roots a JOIN {events} e ON e.attempt_id=a.id
        )
        SELECT e.*, rr.job_id AS run_job_id
        FROM candidate_ids c JOIN {events} e ON e.id=c.id
        LEFT JOIN {runs} rr ON rr.id=e.run_id
        LEFT JOIN {attempts} a ON a.id=e.attempt_id
        LEFT JOIN {jobs} direct_job ON direct_job.id=COALESCE(e.job_id, rr.job_id)
        LEFT JOIN {jobs} root_job ON root_job.id=COALESCE(a.root_job_id, a.source_root_job_id)
        WHERE COALESCE(direct_job.batch_id, root_job.batch_id)=%s
        ORDER BY e.id FOR UPDATE OF e
        """,
        (batch_source_id, batch_source_id),
    )
    return [dict(row) for row in cur.fetchall()]


def _registration_event_mapping(cur, events: list[dict]) -> tuple[dict[int, int], dict[str, int]]:
    attempt_ids = sorted({int(event["attempt_id"]) for event in events})
    tasks = {}
    for offset in range(0, len(attempt_ids), 1000):
        cur.execute(
            f"""
            SELECT DISTINCT ON (t.attempt_id) t.attempt_id, t.id
            FROM {_common._table('operation_tasks')} t
            WHERE t.attempt_id=ANY(%s::bigint[])
            ORDER BY t.attempt_id, CASE WHEN t.task_type='registration' THEN 0 ELSE 1 END, t.id DESC
            """,
            (attempt_ids[offset:offset + 1000],),
        )
        tasks.update((int(row["attempt_id"]), int(row["id"])) for row in cur.fetchall())
    # 按来源 Job 取历史 Run，不借用当前任务的 last_run_id。
    job_ids = sorted({str(job_id) for event in events
                      if int(event["attempt_id"]) in tasks
                      and (job_id := event.get("job_id") or event.get("run_job_id")) is not None})
    runs = {}
    for offset in range(0, len(job_ids), 1000):
        cur.execute(
            f"""
            SELECT DISTINCT ON (source_id) source_id, id
            FROM {_common._table('operation_runs')}
            WHERE source_system='registration_jobs' AND source_id=ANY(%s::text[])
            ORDER BY source_id, id DESC
            """,
            (job_ids[offset:offset + 1000],),
        )
        runs.update((str(row["source_id"]), int(row["id"])) for row in cur.fetchall())
    return tasks, runs


def _project_registration_events(cur, events: list[dict]) -> tuple[int, set[int]]:
    # 两个入口都在取事实时按主键升序加锁。等待结束后用新语句快照读取映射，
    # 写入时再恢复历史事件顺序，避免迟到的旧映射把已经补齐的 Run 覆盖为空。
    events.sort(key=lambda event: (event['created_at'], event['id']))
    tasks, runs = _registration_event_mapping(cur, events)
    values, ready = [], set()
    for event in events:
        task_id = tasks.get(int(event["attempt_id"]))
        if task_id is None:
            continue
        source_job = event.get("job_id") or event.get("run_job_id")
        operation_run_id = runs.get(str(source_job)) if source_job is not None else None
        stage, event_type, detail, error, level = _compat_registration_event_detail(event)
        category, code, _ = _common._error_fields(error, stage=stage, task_type="registration")
        source_event_id = str(event.get("event_uuid") or event.get("id"))
        values.append({
            "event_uuid": _common._uuid("event", f"registration_events:{source_event_id}"),
            "task_id": task_id, "run_id": operation_run_id,
            "source_system": "registration_events", "source_id": source_event_id,
            "created_at": event.get("created_at") or _common._now(), "level": level, "stage": stage,
            "event_type": event_type, "error_category": category, "error_code": code,
            "message": _common._text(event.get("message") or error or event_type, 1600),
            "detail": _common._decode(_common._json(detail)),
        })
        # 旧导出可以没有来源 Job。已有来源但 Run 尚未映射时先保持可见，留待重放补齐。
        if source_job is None or operation_run_id is not None:
            ready.add(int(event["id"]))
    return write_events(cur, values), ready


def _project_registration_fact_events(cur, batch_id: int) -> int:
    """按批次核对注册事实。兼容尚未初始化事实表的旧库。"""
    batch = orm.first(cur, Batch, Batch.id == int(batch_id), fields=[Batch.source_system, Batch.source_id])
    if not batch or str(batch.get("source_system") or "") != "registration_batches":
        return 0
    cur.execute("SELECT to_regclass(%s) AS name", (f"{_common._schema_name()}.registration_events",))
    if not cur.fetchone()["name"]:
        return 0
    events = _registration_event_candidates(cur, str(batch.get("source_id") or ""))
    count, ready = _project_registration_events(cur, events)
    missing = {int(row['id']) for row in events} - ready
    if (missing and _common._schema_name() == postgres.schema_name()
            and registration._READY_KEY == f"{postgres.database_url()}::{postgres.schema_name()}"):
        # 升级前没有来源待办。仍持有事实行锁，同批重复核对只补尚未入队的来源。
        pending = projection_pending.Pending
        existing = orm.rows(cur, pending, pending.kind == 'fact', array_member(pending.source_id, missing),
                            fields=[pending.source_id])
        missing.difference_update(row['source_id'] for row in existing)
        projection_pending.enqueue_many(cur.connection, 'fact', sorted(missing))
    return count


def project_fact_ids(cur, ids: list[int]) -> set[int]:
    """确认映射稳定或已清理的来源，保留仍待映射的事实。"""
    if not ids:
        return set()
    statement = (
        select(*orm.columns(Fact), Run.job_id.label("run_job_id"))
        .outerjoin(Run, Run.id == Fact.run_id)
        .where(array_member(Fact.id, ids))
        .order_by(Fact.id).with_for_update(of=Fact)
    )
    events = orm.execute_rows(cur, statement)
    # 来源主键不会复用，清理后无需再试，也不应改动已投影的历史。
    removed = set(ids).difference(event["id"] for event in events)
    return removed | _project_registration_events(cur, events)[1]


def fact_projection_jobs(cur, ids: list[int]) -> list[int]:
    """仅用于刷新目标状态，事件本身仍按原始 Job 或 Run 归属。"""
    if not ids:
        return []
    job = MODELS['registration_jobs']
    direct = aliased(job)
    roots = (
        select(Fact.attempt_id, func.coalesce(
            direct.root_job_id, direct.id, Attempt.root_job_id, Attempt.source_root_job_id,
        ).label('root_id'))
        .select_from(Fact).join(Attempt, Attempt.id == Fact.attempt_id)
        .outerjoin(Run, (Run.id == Fact.run_id) & (Run.attempt_id == Fact.attempt_id))
        .outerjoin(direct, (direct.id == func.coalesce(Fact.job_id, Run.job_id))
                   & or_(direct.attempt_id == Fact.attempt_id, direct.attempt_id.is_(None)))
        .where(array_member(Fact.id, ids)).distinct().subquery()
    )
    statement = (
        select(func.max(job.id).label('job_id')).select_from(roots).join(job, or_(
            job.root_job_id == roots.c.root_id, (job.root_job_id.is_(None) & (job.id == roots.c.root_id)),
        )).where(or_(job.attempt_id == roots.c.attempt_id, job.attempt_id.is_(None)))
        .group_by(roots.c.attempt_id, roots.c.root_id)
    )
    return sorted({int(row['job_id']) for row in orm.execute_rows(cur, statement)})
