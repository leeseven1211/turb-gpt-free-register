"""原生执行的进度、资源和审计记录。"""
from __future__ import annotations
from sqlalchemy import Text, bindparam, case, func, or_, select, update
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.orm.operation_runtime_entities import OperationResource as Resource

import uuid
from contextlib import nullcontext
from core.operations import run_log as task_run_log
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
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
    with _common._connect() as conn:
        work = bulk_fact_work(conn) if state_value is not None else None
        managed = bulk_execution.lock_run(work, int(run_id)) if work is not None else None
        entity_row = entities.first(conn, select(Run.task_id, Run.log_file, Run.source_system, Run.progress_stage, Task.task_type).join(
            Task, Task.id == Run.task_id).where(Run.id == int(run_id)))
        found = entity_row
        if not found:
            raise LookupError("执行实例不存在")
        task_id = int(found["task_id"])
        category, code, _ = _common._error_fields(
            message if state_value == "failed" or level_value == "ERROR" else None,
            stage=stage_value, task_type=str(found.get("task_type") or ""),
            result_summary=clean_detail,
        )
        entity_row = entities.first(conn, insert(Event).values(
            event_uuid=event_uuid, task_id=task_id, run_id=int(run_id),
            source_system=str(found.get("source_system") or "native_operations"), source_id=event_uuid,
            level=level_value, stage=stage_value, event_type=event_type_value,
            message=task_run_log.redact_text(message, 1400), detail=entities.payload(clean_detail),
            error_category=category, error_code=code,
        ).returning(*entities.columns(Event)))
        event = dict(entity_row)
        if state_value is not None:
            entities.change(conn, update(Run).where(Run.id == int(run_id)).values(
                progress_stage=stage_value, progress_steps=func.jsonb_set(Run.progress_steps,
                    bindparam('path', [stage_value], type_=ARRAY(Text)),
                    func.to_jsonb(bindparam('state', state_value, type_=Text)), True), heartbeat_at=func.now()))
            entities.change(conn, update(Task).where(Task.id == task_id).values(
                current_stage=stage_value, updated_at=func.now()))
            # 批量结果取当前阶段作为失败位置，步骤明细只用于任务进度与审计。
            if managed and found["progress_stage"] != stage_value:
                bulk_execution.changed(work, managed)
        else:
            entities.change(conn, update(Run).where(Run.id == int(run_id)).values(heartbeat_at=func.now()))
            entities.change(conn, update(Task).where(Task.id == task_id).values(updated_at=func.now()))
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
    with _common._connect() as conn:
        work = bulk_fact_work(conn) if state_value is not None else None
        managed = bulk_execution.lock_run(work, int(run_id)) if work is not None else None
        entity_row = entities.first(conn, update(Run).where(Run.id == int(run_id),
            Run.status.in_(['running', 'cancelling'])).values(status='settling',
            settling_at=func.coalesce(Run.settling_at, func.now()), progress_stage='credential_confirm',
            heartbeat_at=func.now()).returning(Run.task_id))
        row = entity_row
        if not row:
            return False
        entities.change(conn, update(Task).where(Task.id == int(row["task_id"])).values(
            status='settling', current_stage='credential_confirm', updated_at=func.now()))
        bulk_execution.changed(work, managed)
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
        statement = insert(Resource).values(resource_uuid=resource_uuid, run_id=int(run_id),
            resource_type=str(resource_type), provider=str(provider), external_id=_common._text(external_id, 300),
            detail=entities.payload(detail or {}))
        entity_row = entities.first(conn, statement.on_conflict_do_update(
            index_elements=[Resource.run_id, Resource.resource_type, Resource.external_id],
            set_={'state': 'acquired', 'released_at': None, 'detail': statement.excluded.detail},
        ).returning(*entities.columns(Resource)))
        return _common._row(dict(entity_row)) or {}


def release_resource(resource_id: int, *, state: str = "released", detail: dict | None = None) -> bool:
    if _common.current_settlement_domain() is None:
        _schema.init_operation_schema()
    change = nullcontext()
    if state != "released":
        # 其他状态可能让已归还的资源重新阻塞。先找到所属执行，再进入写事务。
        with _common._connect() as conn, conn.cursor() as cur:
            entity_row = entities.first(conn, select(Resource.run_id).where(Resource.id == int(resource_id)))
            resource = entity_row
        if resource is None:
            return False
        change = _resource_change(resource["run_id"])
    with change, _common._connect() as conn, conn.cursor() as cur:
        patch = bindparam('detail', entities.payload(detail or {}), type_=JSONB)
        entity_count = entities.change(conn, update(Resource).where(Resource.id == int(resource_id),
            or_(str(state) != 'cancel_pending', Resource.state.not_in(['released', 'completed']))).values(
            state=str(state), released_at=func.now(), detail=case((patch == {}, Resource.detail),
            else_=Resource.detail.op('||')(patch))))
        return entity_count > 0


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
        entity_rows = entities.rows(conn, select(Resource.id, Resource.state).where(
            Resource.resource_type == 'sms_activation', Resource.provider == 'grizzly',
            Resource.external_id == activation_id).order_by(Resource.id).limit(2).with_for_update())
        resources = entity_rows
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

        entity_count = entities.change(conn, update(Resource).where(Resource.id == resource["id"]).values(
            state='released', released_at=func.now(),
            detail=Resource.detail.op('||')(entities.payload({"sms_cancellation_outcome": outcome}))))
        return entity_count > 0


def _insert_terminal_event(cur, run, *, run_id, status_value, message, error_message, category, code):
    """记录终态事件并返回原事务内生成的 ID。"""
    event_uuid = uuid.uuid4().hex
    final_message = message or error_message or {
        "success": "Codex 凭证已确认并保存",
        "attention_required": "OAuth callback 已提交，凭证仍待确认",
        "cancelled": "执行已在安全检查点取消",
        "deactivated": "账号已确认不可用",
    }.get(status_value, f"执行结束：{status_value}")
    entity_row = entities.first(cur.connection, insert(Event).values(
        event_uuid=event_uuid, task_id=int(run["task_id"]), run_id=int(run_id),
        source_system=str(run.get("source_system") or "native_operations"), source_id=event_uuid,
        level="INFO" if status_value == "success" else "WARNING", stage='complete',
        event_type=f"run.{status_value}", error_category=category, error_code=code,
        message=_common._text(final_message, 1400), detail=entities.payload({"status": status_value}),
    ).returning(Event.id))
    terminal_event_id = int(entity_row["id"])
    return terminal_event_id, event_uuid
