"""原生执行的进度、资源和审计记录。"""
from __future__ import annotations

import uuid
from contextlib import nullcontext
from core.operations import run_log as task_run_log
from core.bulk_operations import execution as bulk_execution
from core.operations.stages import normalize_stage, normalize_step_state
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema


def append_runtime_event(
    run_id: int,
    *,
    stage: str,
    message: str,
    state: str | None = None,
    level: str = "INFO",
    event_type: str | None = None,
    detail: dict | None = None,
) -> dict:
    _schema.init_operation_schema()
    event_uuid = uuid.uuid4().hex
    stage_value = normalize_stage(stage)
    state_value = normalize_step_state(state) if state is not None else None
    if state is not None and state_value is None:
        raise ValueError(f"不支持的任务步骤状态: {state!r}")
    level_value = str(level or "INFO").upper()
    event_type_value = str(event_type or "").strip()[:120]
    if not event_type_value:
        event_type_value = (
            f"stage.{state_value}"
            if state_value is not None
            else "note.error" if level_value == "ERROR"
            else "note.warning" if level_value == "WARNING"
            else "note.info"
        )
    if event_type_value.startswith("stage."):
        event_state = normalize_step_state(event_type_value.removeprefix("stage."))
        if event_state is None:
            raise ValueError(f"不支持的阶段事件类型: {event_type_value!r}")
        if state_value is not None and state_value != event_state:
            raise ValueError("任务步骤状态与事件类型不一致")
        state_value = event_state
    clean_detail = dict(detail or {})
    clean_detail.setdefault("raw_stage", str(stage or "event"))
    if state_value is not None:
        clean_detail["step_state"] = state_value
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.fact_update(conn, int(run_id)):
        cur.execute(
            f"SELECT r.task_id, r.log_file, r.source_system, t.task_type "
            f"FROM {_common._table('operation_runs')} r JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id WHERE r.id=%s",
            (int(run_id),),
        )
        found = cur.fetchone()
        if not found:
            raise LookupError("执行实例不存在")
        task_id = int(found["task_id"])
        category, code, _ = _common._error_fields(
            message if state_value == "failed" or level_value == "ERROR" else None,
            stage=stage_value, task_type=str(found.get("task_type") or ""),
            result_summary=clean_detail,
        )
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_events')} (
                event_uuid, task_id, run_id, source_system, source_id,
                level, stage, event_type, message, detail, error_category, error_code
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
            RETURNING *
            """,
            (
                event_uuid, task_id, int(run_id), str(found.get("source_system") or "native_operations"),
                event_uuid, level_value,
                stage_value, event_type_value, task_run_log.redact_text(message, 1400), _common._json(clean_detail),
                category, code,
            ),
        )
        event = dict(cur.fetchone())
        if state_value is not None:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
                SET progress_stage=%s,
                    progress_steps=jsonb_set(progress_steps, %s, to_jsonb(%s::text), true),
                    heartbeat_at=now()
                WHERE id=%s
                """,
                (stage_value, [stage_value], state_value, int(run_id)),
            )
            cur.execute(
                f"UPDATE {_common._table('operation_tasks')} SET current_stage=%s, updated_at=now() WHERE id=%s",
                (stage_value, task_id),
            )
        else:
            cur.execute(
                f"UPDATE {_common._table('operation_runs')} SET heartbeat_at=now() WHERE id=%s",
                (int(run_id),),
            )
            cur.execute(
                f"UPDATE {_common._table('operation_tasks')} SET updated_at=now() WHERE id=%s",
                (task_id,),
            )
        result = _common._row(event) or {}
        log_file = found.get("log_file")
    task_run_log.append(
        log_file, level=level_value, message=message, task_id=task_id, run_id=int(run_id),
        stage=stage_value, event_type=event_type_value, fields=clean_detail,
        event_id=int(result["id"]), event_uuid=event_uuid,
        created_at=result.get("created_at"),
    )
    return result


def mark_run_settling(run_id: int) -> bool:
    """Callback 已交给远端后进入有界对账阶段；保留 cancel_requested_at。"""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.fact_update(conn, int(run_id)):
        cur.execute(
            f"""
            UPDATE {_common._table('operation_runs')}
            SET status='settling', settling_at=COALESCE(settling_at, now()),
                progress_stage='credential_confirm', heartbeat_at=now()
            WHERE id=%s AND status IN ('running', 'cancelling')
            RETURNING task_id
            """,
            (int(run_id),),
        )
        row = cur.fetchone()
        if not row:
            return False
        cur.execute(
            f"""
            UPDATE {_common._table('operation_tasks')}
            SET status='settling', current_stage='credential_confirm', updated_at=now()
            WHERE id=%s
            """,
            (int(row["task_id"]),),
        )
        return True


def _resource_change(run_id):
    from core.operations import settlement
    from core.storage.operations import permits
    return settlement.resource_change(int(run_id), domain=permits._settlement_domain())


def register_resource(
    run_id: int, *, resource_type: str, provider: str = "", external_id: str = "",
    detail: dict | None = None,
) -> dict:
    _schema.init_operation_schema()
    resource_uuid = uuid.uuid4().hex
    # 写入一开始就撤回旧的隔离证明，直至数据库提交或回滚。
    with _resource_change(run_id), _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_resources')} (
                resource_uuid, run_id, resource_type, provider, external_id, detail
            ) VALUES (%s, %s, %s, %s, %s, %s::jsonb)
            ON CONFLICT (run_id, resource_type, external_id) DO UPDATE
            SET state='acquired', released_at=NULL, detail=EXCLUDED.detail
            RETURNING *
            """,
            (
                resource_uuid, int(run_id), str(resource_type), str(provider),
                _common._text(external_id, 300), _common._json(detail or {}),
            ),
        )
        return _common._row(dict(cur.fetchone())) or {}


def release_resource(resource_id: int, *, state: str = "released", detail: dict | None = None) -> bool:
    if _common.current_settlement_domain() is None:
        _schema.init_operation_schema()
    change = nullcontext()
    if state != "released":
        # 其他状态可能让已归还的资源重新阻塞。先找到所属执行，再进入写事务。
        with _common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT run_id FROM {_common._table('operation_resources')} WHERE id=%s", (int(resource_id),))
            resource = cur.fetchone()
        if resource is None:
            return False
        change = _resource_change(resource["run_id"])
    with change, _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {_common._table('operation_resources')}
            SET state=%s, released_at=now(),
                detail=CASE WHEN %s::jsonb = '{{}}'::jsonb THEN detail ELSE detail || %s::jsonb END
            WHERE id=%s
              AND (%s <> 'cancel_pending' OR state NOT IN ('released', 'completed'))
            """,
            (str(state), _common._json(detail or {}), _common._json(detail or {}), int(resource_id), str(state)),
        )
        return cur.rowcount > 0


def confirm_grizzly_sms_cancellation(activation_id: str, *, outcome: str) -> bool:
    """按远端终态确认对应接码资源释放。仍在使用且已收码时返回 False。"""
    activation_id = str(activation_id or "").strip()
    if not activation_id or len(activation_id) > 300:
        raise ValueError("接码订单标识无效")
    if outcome not in {"cancelled", "gone", "received"}:
        raise ValueError("接码订单缺少终态证据")
    if _common.current_settlement_domain() is None:
        _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT id, state FROM {_common._table('operation_resources')}
            WHERE resource_type='sms_activation' AND provider='grizzly' AND external_id=%s
            ORDER BY id LIMIT 2 FOR UPDATE
            """,
            (activation_id,),
        )
        resources = cur.fetchall()
        if not resources:
            return True
        if len(resources) != 1:
            raise RuntimeError("接码资源身份重复")
        resource = resources[0]
        state = resource["state"]
        if state in {"released", "completed"}:
            return True
        if state not in {"cancel_pending", "reconciliation_required", "cancelled"} and not (
            state == "acquired" and outcome in {"cancelled", "gone"}
        ):
            return False

        cur.execute(
            f"""
            UPDATE {_common._table('operation_resources')}
            SET state='released', released_at=now(), detail=detail || %s::jsonb
            WHERE id=%s
            """,
            (_common._json({"sms_cancellation_outcome": outcome}), resource["id"]),
        )
        return cur.rowcount > 0


def _insert_terminal_event(cur, run, *, run_id, status_value, message, error_message, category, code):
    """记录终态事件并返回原事务内生成的 ID。"""
    event_uuid = uuid.uuid4().hex
    final_message = message or error_message or {
        "success": "Codex 凭证已确认并保存",
        "attention_required": "OAuth callback 已提交，凭证仍待确认",
        "cancelled": "执行已在安全检查点取消",
        "deactivated": "账号已确认不可用",
    }.get(status_value, f"执行结束：{status_value}")
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_events')} (
            event_uuid, task_id, run_id, source_system, source_id,
            level, stage, event_type, error_category, error_code, message, detail
        ) VALUES (%s, %s, %s, %s, %s, %s, 'complete', %s,
                  %s, %s, %s, %s::jsonb)
        RETURNING id
        """,
        (
            event_uuid, int(run["task_id"]), int(run_id),
            str(run.get("source_system") or "native_operations"), event_uuid,
            "INFO" if status_value == "success" else "WARNING",
            f"run.{status_value}", category, code, _common._text(final_message, 1400),
            _common._json({"status": status_value}),
        ),
    )
    terminal_event_id = int(cur.fetchone()["id"])
    return terminal_event_id, event_uuid
