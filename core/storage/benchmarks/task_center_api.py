"""任务中心 API 基准的隔离历史数据和事件。"""
from sqlalchemy import BigInteger, Text, bindparam, case, cast, column, func, insert, literal, null, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.sql.elements import Grouping

from core.storage import postgres
from core.storage.orm.legacy_task_entities import LegacyTask, LegacyEvent
from core.storage.orm.operation_entities import OperationTask, OperationEvent
from core.storage.orm.session import orm_session

from .isolation import require_isolated


def _series(size):
    return func.generate_series(1, size).table_valued(column("n", BigInteger)).render_derived().c.n


def _seed_legacy_history(*, rows: int, events: int, account_ids: list[int], postgres) -> int:
    """只写独立 schema 的旧任务终态与事件，不经过提交、投影或 dispatcher。"""
    require_isolated()
    n = _series(rows)
    remainder = func.mod(n, 6)
    account_array = Grouping(bindparam("account_ids", account_ids, type_=ARRAY(BigInteger)))
    statuses = Grouping(bindparam("statuses", ["success", "failed", "interrupted", "attention_required",
                                        "partial_success", "unsupported"], type_=ARRAY(Text)))
    fields = {
        "task_uuid": literal("legacy-api-task-") + cast(n, Text),
        "task_type": case((func.mod(n, 3) == 0, "token_refresh"), else_="account_setup_retry"),
        "account_id": account_array[func.mod(n, len(account_ids)) + 1],
        "email_snapshot": literal("legacy-history-") + cast(n, Text) + "@example.test",
        "trigger": literal("performance_history"), "status": statuses[remainder + 1],
        "result_summary": func.jsonb_build_object("synthetic", True, "ordinal", n, "failure_stage", "network",
            "outcome", case((remainder == 3, "request_unknown"), else_="recorded")),
        "error": case((remainder == 0, null()), else_="synthetic network timeout"),
        "queued_at": literal("2026-01-01T00:00:00"), "started_at": literal("2026-01-01T00:00:01"),
        "finished_at": literal("2026-01-01T00:00:02"), "duration_ms": literal(1000), "log_file": literal(""),
    }
    with postgres.connect() as conn, conn.cursor() as cursor:
        with orm_session(conn) as session:
            session.execute(insert(LegacyTask).from_select(list(fields), select(*fields.values())))
            task_id = int(session.scalar(select(func.max(LegacyTask.id)).where(LegacyTask.status == "attention_required")))
            n = _series(events)
            event = {
                "task_id": literal(task_id), "created_at": literal("2026-01-01T00:00:01"),
                "level": literal("INFO"), "stage": literal("network"),
                "message": literal("合成旧任务事件 ") + cast(n, Text),
                "detail": func.jsonb_build_object("synthetic", True, "ordinal", n),
                "event_type": literal("note.info"), "visibility": literal("timeline"),
            }
            session.execute(insert(LegacyEvent).from_select(list(event), select(*event.values())))
        for table in ("registered_accounts", "account_action_tasks", "account_action_events"):
            cursor.execute("ANALYZE " + postgres.qualified(table))
    return task_id


def seed_events(events):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cursor:
        with orm_session(conn) as session:
            task_id, run_id = session.execute(select(OperationTask.id, OperationTask.last_run_id).order_by(
                OperationTask.id.desc()).limit(1)).first()
            n = _series(events)
            event = {
                "event_uuid": literal("task-api-event-") + cast(n, Text), "task_id": literal(task_id),
                "run_id": literal(run_id), "source_system": literal("performance_history"),
                "source_id": literal("task-api-event-") + cast(n, Text), "level": literal("INFO"),
                "stage": literal("complete"), "event_type": literal("note.info"),
                "message": literal("合成任务事件 ") + cast(n, Text),
                "detail": func.jsonb_build_object("synthetic", True, "ordinal", n),
            }
            session.execute(insert(OperationEvent).from_select(list(event), select(*event.values())))
        for table in ("registered_accounts", "operation_tasks", "operation_runs", "operation_events"):
            cursor.execute("ANALYZE " + postgres.qualified(table))
    return task_id


def seed_legacy_history(*, rows, events, account_ids):
    return _seed_legacy_history(rows=rows, events=events, account_ids=account_ids, postgres=postgres)
