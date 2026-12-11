"""批次受理与固定目标展开。"""
from __future__ import annotations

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
        cur.execute(f"SELECT * FROM {table('operation_batch_controls')} WHERE request_key=%s", (request_key,))
        previous = receipt(cur.fetchone(), hashed)
        if previous:
            return public_batch(previous)
        selection = require_row(
            cur,
            f"SELECT *,expires_at<=now() AS expired FROM {table('operation_selections')} WHERE id=%s FOR UPDATE",
            (selection_id,),
        )
        if selection["status"] == "consumed":
            raise BulkError(
                "selection_consumed", "该名单已创建批次", detail={"existing_batch_id": selection["consumed_by_batch_id"]}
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
        cur.execute(
            f"""INSERT INTO {table("operation_batches")}
          (batch_uuid,source_system,source_id,batch_type,title,requested_count,created_by,data)
          VALUES (%s,'bulk_manager',%s,%s,%s,%s,'bulk_manager',%s::jsonb) RETURNING id""",
            (uuid.uuid4().hex, request_key, operation_key, title, total, dumps({"manager_version": 1})),
        )
        batch_id = cur.fetchone()["id"]
        cur.execute(
            f"""INSERT INTO {table("operation_batch_controls")}
          (batch_id,manager_version,selection_id,action_key,action_version,result_version,parameters,
           config_snapshot,config_revision,request_key,request_hash,state,desired_workers,counts,is_paused)
          VALUES (%s,1,%s,%s,%s,1,%s::jsonb,%s::jsonb,%s,%s,%s,'active',%s,%s::jsonb,%s)""",
            (
                batch_id,
                selection_id,
                operation_key,
                selection["action_version"],
                dumps(parameters),
                dumps(selection["config_snapshot"]),
                config_revision,
                request_key,
                hashed,
                max_concurrency,
                dumps(counts(total=total)),
                start_paused,
            ),
        )
        cur.execute(
            f"""INSERT INTO {table("operation_batch_rounds")}
          (batch_id,round_no,request_kind,request_key,request_hash,state,member_selection_id,target_count,counts,frozen_at)
          VALUES (%s,1,'initial',%s,%s,'active',%s,%s,%s::jsonb,now()) RETURNING id""",
            (batch_id, request_key, hashed, selection_id, total, dumps(counts(total=total))),
        )
        round_id = cur.fetchone()["id"]
        cur.execute(
            f"UPDATE {table('operation_batch_controls')} SET initial_round_id=%s WHERE batch_id=%s RETURNING *",
            (round_id, batch_id),
        )
        result = public_batch(dict(cur.fetchone()))
        cur.execute(
            f"""UPDATE {table("operation_selections")} SET status='consumed',consumed_by_batch_id=%s,
          updated_at=now() WHERE id=%s""",
            (batch_id, selection_id),
        )
        return dict(result, round_id=round_id, round_no=1, reused=False, expansion_state="pending")


def materialize_targets(batch_id: int, *, limit: int = 100) -> list[dict]:
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        guard(cur, batch_id)
        controls = require_row(
            cur, f"SELECT * FROM {table('operation_batch_controls')} WHERE batch_id=%s FOR UPDATE", (batch_id,)
        )
        cur.execute(
            f"""SELECT * FROM {table("operation_batch_rounds")} WHERE batch_id=%s AND state IN ('active','settling')
          AND materialized_count<target_count ORDER BY round_no LIMIT 1 FOR UPDATE""",
            (batch_id,),
        )
        row = cur.fetchone()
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
            cur.execute(
                f"""UPDATE {table("operation_batch_rounds")} SET materialized_count=materialized_count+%s,
              materialization_cursor=%s WHERE id=%s""",
                (len(result), max(x["ordinal"] for x in result), row["id"]),
            )
        return result
