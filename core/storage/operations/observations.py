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
        cur.execute(
            f"""
            WITH target AS (
                SELECT r.id AS run_id, r.task_id, r.run_uuid, r.execution_id, r.source_system, r.log_file
                FROM {common._table('operation_runs')} r WHERE {scope_sql}
            ), inserted AS (
                INSERT INTO {common._table('operation_events')} (
                    event_uuid, task_id, run_id, source_system, source_id, level, stage, event_type, message, detail
                )
                SELECT %s, task_id, run_id, source_system, %s, 'INFO', %s, %s, %s,
                       %s::jsonb || jsonb_build_object('run_uuid', run_uuid, 'execution_id', execution_id)
                FROM target
                RETURNING *
            )
            SELECT inserted.*, target.log_file FROM inserted JOIN target USING (run_id)
            """,
            (*scope_args, event_uuid, event_uuid, stage, event_type, text, detail),
        )
        event = common._row(cur.fetchone())
        if event is None:
            raise LookupError("没有对应的任务诊断观察执行记录")
        log_file = event.pop("log_file")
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
