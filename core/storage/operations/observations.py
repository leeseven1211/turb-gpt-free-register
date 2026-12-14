"""为当前或已投影执行追加独立诊断证据。"""
from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Mapping

from core.operations import run_log
from core.operations.diagnostics.contracts import serialize_observation
from core.operations.runtime import DIAGNOSTIC_OBSERVATION_EVENT_TYPE
from core.operations.stages import normalize_stage
from core.storage.operations import common
from sqlalchemy import bindparam, insert, literal, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import aliased
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.orm.operation_commands import columns, first, jsonb_object
from core.storage.orm.record_statements import trusted_clause


logger = logging.getLogger(__name__)


def _insert_observation(
    scope_sql: str, scope_args: tuple, *, stage: str, message: str, diagnostic: Mapping | None,
) -> dict | None:
    observation = serialize_observation(diagnostic)
    if observation is None:
        return None
    event_uuid = uuid.uuid4().hex
    stage = normalize_stage(stage)
    event_type = DIAGNOSTIC_OBSERVATION_EVENT_TYPE
    text = run_log.redact_text(message, 1400)
    detail = json.dumps(
        {"raw_stage": stage, "diagnostic": observation},
        ensure_ascii=False, allow_nan=False, separators=(",", ":"),
    )
    with common._connect() as conn, conn.cursor() as cur:
        r = aliased(Run, name="r")
        target = select(r.id.label("run_id"), r.task_id, r.run_uuid, r.execution_id, r.source_system, r.log_file).where(
            trusted_clause(scope_sql, scope_args),
        ).with_for_update().cte("target")
        details = bindparam("observation_detail", json.loads(detail), type_=JSONB).op("||")(
            jsonb_object("run_uuid", target.c.run_uuid, "execution_id", target.c.execution_id))
        values = select(literal(event_uuid), target.c.task_id, target.c.run_id, target.c.source_system,
            literal(event_uuid), literal("INFO"), literal(stage), literal(event_type), literal(text), details)
        inserted = insert(Event).from_select(
            ["event_uuid", "task_id", "run_id", "source_system", "source_id", "level", "stage", "event_type", "message", "detail"], values,
        ).returning(*columns(Event)).cte("inserted")
        event = common._row(first(conn, select(inserted, target.c.log_file).join(target, target.c.run_id == inserted.c.run_id)))
        if event is None:
            raise LookupError("没有对应的任务诊断观察执行记录")
        log_file = event.pop("log_file")
        run = first(conn, select(*columns(Run), Task.task_type, Task.attempt_id).join(
            Task, Task.id == Run.task_id,
        ).where(Run.id == event["run_id"]))
        context = {**run, "run_id": run["id"]}
        declared_scope = observation.get("scope") or {}
        if (run["status"] in common._TERMINAL_STATUSES
                and all(value is None or str(value) == str(context.get(key)) for key, value in declared_scope.items())):
            from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur

            # 相同正式观察重放只保留新事件，不撤销随后已核验的人工诊断。
            identity = {key: None if context.get(key) is None else str(context[key]) for key in (
                "task_type", "task_id", "run_id", "run_uuid", "execution_id", "attempt_id",
            )}
            cur.execute(f"""SELECT e.detail->'diagnostic' AS diagnostic
                FROM {common._table('operation_events')} e
                WHERE e.task_id=%s AND e.run_id=%s AND e.id<%s AND e.event_type='diagnostic.observation'
                    AND NOT EXISTS (
                        SELECT 1 FROM jsonb_each(CASE WHEN jsonb_typeof(e.detail->'diagnostic'->'scope')='object'
                            THEN e.detail->'diagnostic'->'scope' ELSE '{{}}'::jsonb END) declared(key,value)
                        WHERE declared.value<>'null'::jsonb
                            AND declared.value #>> '{{}}' IS DISTINCT FROM (%s::jsonb)->>declared.key)
                ORDER BY e.id DESC LIMIT 1""",
                (event["task_id"], event["run_id"], event["id"], json.dumps(identity)))
            previous = cur.fetchone()
            if ((run.get("diagnostic") is None and not run.get("diagnostic_revision"))
                    or previous is None or previous["diagnostic"] != observation):
                maintain_terminal_diagnostic_cur(
                    cur, run=run, observation=observation, legacy=run,
                    rule_id="terminal_observation", reason="正式终态观察补证后维护已保存诊断",
                )
    if log_file and not run_log.append(
        log_file, level="INFO", message=text,
        task_id=event["task_id"], run_id=event["run_id"], stage=stage,
        event_type=event_type, event_id=event["id"], event_uuid=event_uuid,
        source_system=event["source_system"], created_at=event["created_at"],
    ):
        logger.warning("任务诊断观察日志写入失败 (task_diagnostic_observation_log_write_failed)")
    return event


def record_native_observation(
    run_id: int, *, execution_id: str, stage: str, message: str, diagnostic: Mapping | None,
) -> dict | None:
    """校验并追加仍归属于当前执行的观察。"""
    return _insert_observation(
        "r.id=%s AND r.execution_id=%s AND r.status IN ('running', 'cancelling')",
        (int(run_id), str(execution_id)),
        stage=stage, message=message, diagnostic=diagnostic,
    )


def record_legacy_observation(
    task_id: int, *, stage: str, message: str, diagnostic: Mapping | None,
) -> dict | None:
    """通过旧来源的唯一标识找到对应 Run，保留旧阶段上报路径。"""
    return _insert_observation(
        "r.source_system='account_action_tasks' AND r.source_id=%s "
        f"AND EXISTS (SELECT 1 FROM {common._table('account_action_tasks')} legacy WHERE legacy.id=%s)",
        (str(int(task_id)), int(task_id)),
        stage=stage, message=message, diagnostic=diagnostic,
    )
