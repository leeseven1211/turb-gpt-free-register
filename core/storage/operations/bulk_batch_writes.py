"""批次受理与固定目标展开。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import update, insert, func
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationSelection as Selection,
    OperationBatchControl as Control,
    OperationBatchRound as Round,
)
from core.storage.orm.operation_entities import OperationBatch as Batch

import uuid

from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    counts,
    digest,
    dumps,
    guard,
    public_batch,
    receipt,
    request_guard,
    require_row,
    table,
    validate_key,
)


def create_batch(
    *,
    request_key: str,
    selection_id: int,
    selection_revision: int,
    operation_key: str,
    parameters: dict,
    config_revision: str,
    name: str = "",
    max_concurrency: int = 1,
    start_paused: bool = False,
) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    validate_key(request_key)
    if not 1 <= int(max_concurrency) <= 128:
        raise BulkError("invalid_concurrency", "批次并发必须在1到128之间", 422)
    if not isinstance(start_paused, bool):
        raise BulkError("parameter_invalid", "创建后暂停必须为布尔值", 422)
    payload = dict(
        selection_id=int(selection_id),
        selection_revision=selection_revision,
        operation_key=operation_key,
        parameters=parameters,
        config_revision=str(config_revision),
        name=name,
        max_concurrency=int(max_concurrency),
    )
    # 默认执行沿用原请求摘要，升级前已经受理的请求仍能找回。
    if start_paused:
        payload["start_paused"] = True
    hashed = digest(payload)
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        request_guard(cur, "batch", request_key)
        orm_result = orm.execute(cur, orm.all_columns(Control).where(Control.request_key == request_key))
        previous = receipt(orm_result.fetchone(), hashed)
        if previous:
            return public_batch(previous)
        selection = require_row(
            cur,
            _mapped.select(
                *_mapped.columns(_mapped.Selection),
                (_mapped.Selection.expires_at <= _mapped.func.now()).label("expired"),
            )
            .where(_mapped.Selection.id == selection_id)
            .with_for_update(),
        )
        if selection["status"] == "consumed":
            raise BulkError(
                "selection_consumed",
                "该名单已创建批次",
                detail={"existing_batch_id": selection["consumed_by_batch_id"]},
            )
        if selection["status"] == "expired" or selection["expired"]:
            raise BulkError("selection_expired", "账号范围快照已过期，请重新预览。", 410)
        if selection["status"] != "ready":
            raise BulkError("selection_not_ready", "选择名单未准备完成。")
        if selection["selection_revision"] != int(selection_revision):
            raise BulkError("selection_revision_changed", "选择名单版本不一致")
        if selection["action_key"] != operation_key or selection["parameters_hash"] != digest(parameters):
            raise BulkError("selection_parameters_changed", "功能或参数已改变，请重新预览")
        if selection["config_revision"] != str(config_revision):
            raise BulkError("config_revision_changed", "配置已改变，请重新预览")
        from core.bulk_operations.catalog import capture_settings

        latest = capture_settings(operation_key, parameters)
        if str(latest["config_revision"]) != str(config_revision):
            raise BulkError(
                "config_revision_changed",
                "配置已改变，请重新预览",
                detail={"effective_settings": latest["effective_settings"]},
            )
        availability = latest.get("availability") or {}
        if availability.get("available") is False:
            raise BulkError(
                "operation_unavailable",
                availability.get("reason") or "当前部署无法执行该功能",
                503,
                {"reason_code": availability.get("reason_code")},
            )
        total = int(selection["total_count"])
        if not total:
            raise BulkError("selection_empty", "没有符合条件的账号", 422)
        title = str(name).strip()[:120] or f"{operation_key} 批量任务"
        orm_result = orm.execute(
            cur,
            insert(Batch)
            .values(
                batch_uuid=uuid.uuid4().hex,
                source_system="bulk_manager",
                source_id=request_key,
                batch_type=operation_key,
                title=title,
                requested_count=total,
                created_by="bulk_manager",
                data=orm.payload({"manager_version": 1}),
            )
            .returning(Batch.id),
        )
        batch_id = orm_result.fetchone()["id"]
        orm_result = orm.execute(
            cur,
            insert(Control).values(
                batch_id=batch_id,
                manager_version=1,
                selection_id=selection_id,
                action_key=operation_key,
                action_version=selection["action_version"],
                result_version=1,
                parameters=orm.payload(parameters),
                config_snapshot=orm.payload(selection["config_snapshot"]),
                config_revision=config_revision,
                request_key=request_key,
                request_hash=hashed,
                state="active",
                desired_workers=max_concurrency,
                counts=orm.payload(counts(total=total)),
                is_paused=start_paused,
            ),
        )
        orm_result = orm.execute(
            cur,
            insert(Round)
            .values(
                batch_id=batch_id,
                round_no=1,
                request_kind="initial",
                request_key=request_key,
                request_hash=hashed,
                state="active",
                member_selection_id=selection_id,
                target_count=total,
                counts=orm.payload(counts(total=total)),
                frozen_at=func.now(),
            )
            .returning(Round.id),
        )
        round_id = orm_result.fetchone()["id"]
        orm_result = orm.execute(
            cur,
            update(Control)
            .values(initial_round_id=round_id)
            .where(Control.batch_id == batch_id)
            .returning(*orm.columns(Control)),
        )
        result = public_batch(dict(orm_result.fetchone()))
        orm_result = orm.execute(
            cur,
            update(Selection)
            .values(status="consumed", consumed_by_batch_id=batch_id, updated_at=func.now())
            .where(Selection.id == selection_id),
        )
        return dict(result, round_id=round_id, round_no=1, reused=False, expansion_state="pending")


def materialize_targets(batch_id: int, *, limit: int = 100) -> list[dict]:
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        guard(cur, batch_id)
        # FOR NO KEY UPDATE 与控制命令互斥，允许已物化的其他目标并发认领。
        controls = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Control))
            .where(_mapped.Control.batch_id == batch_id)
            .with_for_update(key_share=True),
        )
        rounds = orm.execute(
            cur,
            orm.all_columns(Round)
            .where(
                Round.batch_id == batch_id,
                Round.state.in_(("active", "settling")),
                Round.materialized_count < Round.target_count,
            )
            .order_by(Round.round_no)
            .limit(1)
            .with_for_update(),
        )
        row = rounds.fetchone()
        if not row:
            return []
        cancelled = row["unmaterialized_bucket"] == "cancelled"
        cur.execute(
            f"""WITH members AS (
          SELECT * FROM {table("operation_selection_targets")} WHERE selection_id=%s AND ordinal>%s
          ORDER BY ordinal LIMIT %s), inserted AS (
          INSERT INTO {table("operation_batch_target_rounds")}
            (batch_id,round_id,member_target_id,canonical_target_id,ordinal,admission_state,chain_state,
             chain_closed_at,result_version,outcome,applied_contribution,retry_from_target_round_id)
          SELECT %s,%s,id,COALESCE(canonical_target_id,id),ordinal,%s,%s,
            CASE WHEN %s THEN now() ELSE NULL END,%s,%s,%s::jsonb,source_target_round_id FROM members
          ON CONFLICT(round_id,canonical_target_id) DO NOTHING RETURNING *) SELECT * FROM inserted ORDER BY ordinal""",
            (
                row["member_selection_id"],
                row["materialization_cursor"],
                max(1, min(100, limit)),
                batch_id,
                row["id"],
                "cancelled" if cancelled else "pending_submit",
                "closed" if cancelled else "not_started",
                cancelled,
                controls["result_version"],
                "cancelled" if cancelled else "pending_submit",
                dumps({"cancelled" if cancelled else "pending_submit": 1}),
            ),
        )
        result = [dict(x) for x in cur.fetchall()]
        if result:
            orm.execute(
                cur,
                update(Round)
                .values(
                    materialized_count=Round.materialized_count + len(result),
                    materialization_cursor=max(x["ordinal"] for x in result),
                )
                .where(Round.id == row["id"]),
            )
        return result
