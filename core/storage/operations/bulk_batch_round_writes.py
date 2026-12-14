"""重跑轮次的受理、冻结和准备收口。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, func, case, literal
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationSelection as Selection,
    OperationBatchControl as Control,
    OperationBatchRound as Round,
)

from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    add_counts,
    counts,
    guard,
    require_row,
    table,
)
from core.storage.operations.bulk_selections import (
    _source_target_filter,
    validate_member_scope,
)


from core.storage.operations.bulk_round_create import create_round as create_round


def freeze_round(round_id: int, *, owner_id: str | None = None, fence: int | None = None) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        identity = orm.required(cur, select(Round.batch_id).where(Round.id == round_id))
        batch_id = identity["batch_id"]
        guard(cur, batch_id)
        controls = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Control))
            .where(_mapped.Control.batch_id == batch_id)
            .with_for_update(),
        )
        row = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Round))
            .where(_mapped.Round.id == round_id)
            .with_for_update(),
        )
        if row["state"] != "preparing":
            return row
        if owner_id is not None and (row["owner_id"] != owner_id or row["fence"] != fence):
            raise BulkError("lease_lost", "轮次准备租约已失效")
        orm_result = orm.execute(
            cur,
            select(literal(1))
            .select_from(Round)
            .where(Round.batch_id == batch_id, Round.round_no < row["round_no"], Round.state == "preparing")
            .limit(1),
        )
        if orm_result.fetchone():
            orm_result = orm.execute(
                cur,
                update(Round)
                .values(
                    owner_id=None,
                    lease_until=None,
                    next_attempt_at=func.now() + func.make_interval(0, 0, 0, 0, 0, 0, 1),
                )
                .where(Round.id == round_id),
            )
            return dict(row, deferred=True)
        if row["control_action"] != "none":
            return bulk_batches._cancel_preparing(cur, row)
        selected = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Selection))
            .where(_mapped.Selection.id == row["member_selection_id"])
            .with_for_update(),
        )
        spec = dict(selected["query_spec"]["selection"])
        src = selected["query_spec"].get("source", {})
        if src.get("view") == "round":
            spec["round_id"] = src.get("round_id")
        validate_member_scope(cur, spec, controls)
        predicate, args = _source_target_filter(spec, controls, cur=cur)
        # 原轮查询和当前视图均在同一投影锁下固定；固定成功之前不切换current指针。
        cur.execute(
            f"""WITH members AS MATERIALIZED (
          SELECT root.*,CASE WHEN %s::bigint IS NOT NULL THEN %s::bigint ELSE COALESCE(root.latest_requested_round_id,%s) END AS source_round_id
          FROM {table("operation_selection_targets")} root
          WHERE root.selection_id=%s AND ({predicate}) ORDER BY root.id FOR UPDATE OF root
        ), inserted AS (
          INSERT INTO {table("operation_selection_targets")}
            (selection_id,target_kind,target_id,ordinal,canonical_target_id,source_target_round_id,
             source_run_id_snapshot,display_snapshot,match_evidence,baseline)
          SELECT %s,m.target_kind,m.target_id,row_number() OVER(ORDER BY m.ordinal),m.id,tr.id,
            (SELECT l.run_id_snapshot FROM {table("operation_batch_run_links")} l WHERE l.target_round_id=tr.id
              AND l.relation IN ('owned_root','owned_continuation') ORDER BY l.execution_generation DESC,l.id DESC LIMIT 1),
            m.display_snapshot,m.match_evidence,m.baseline
          FROM members m LEFT JOIN {table("operation_batch_target_rounds")} tr
            ON tr.round_id=m.source_round_id AND tr.canonical_target_id=m.id RETURNING canonical_target_id)
          SELECT count(*) AS total FROM inserted""",
            (
                int(src["round_id"]) if src.get("view") == "round" else None,
                int(src["round_id"]) if src.get("view") == "round" else None,
                controls["initial_round_id"],
                controls["selection_id"],
                *args,
                row["member_selection_id"],
            ),
        )
        total = int(cur.fetchone()["total"])
        cur.execute(
            f"""SELECT e.key,SUM(e.value::bigint)::bigint AS total
          FROM {table("operation_selection_targets")} root
          JOIN {table("operation_selection_targets")} member ON member.canonical_target_id=root.id
          CROSS JOIN LATERAL jsonb_each_text(root.current_contribution) e
          WHERE member.selection_id=%s GROUP BY e.key""",
            (row["member_selection_id"],),
        )
        delta = {x["key"]: -int(x["total"]) for x in cur.fetchall()}
        delta["pending_submit"] = delta.get("pending_submit", 0) + total
        new_counts = add_counts(controls["counts"], delta)
        cur.execute(
            f"""SELECT metric.key,SUM(metric.value::bigint)::bigint AS total
          FROM {table("operation_selection_targets")} member
          JOIN {table("operation_selection_targets")} root ON root.id=member.canonical_target_id
          JOIN {table("operation_batch_target_rounds")} current_target ON current_target.canonical_target_id=root.id
            AND current_target.round_id=COALESCE(root.latest_requested_round_id,%s)
          CROSS JOIN LATERAL jsonb_each_text(COALESCE(current_target.result->'_metrics','{{}}'::jsonb)) metric
          WHERE member.selection_id=%s GROUP BY metric.key""",
            (controls["initial_round_id"], row["member_selection_id"]),
        )
        new_metrics = dict(controls["metrics"])
        for metric in cur.fetchall():
            new_metrics[metric["key"]] = int(new_metrics.get(metric["key"], 0)) - int(metric["total"])
            if new_metrics[metric["key"]] < 0:
                raise BulkError("projection_metrics_invalid", "重跑维度统计出现负数", 500)

        member = _mapped.aliased(_mapped.Root)
        _mapped.operation(
            cur,
            update(_mapped.Root)
            .values(
                latest_requested_round_id=round_id,
                current_contribution=_mapped.cast({"pending_submit": 1}, _mapped.JSONB),
                current_projection_revision=_mapped.Root.current_projection_revision + 1,
            )
            .where(
                member.canonical_target_id == _mapped.Root.id,
                member.selection_id == row["member_selection_id"],
            ),
        )
        observed = selected["observed_summary_revision"]
        orm_result = orm.execute(
            cur,
            update(Selection)
            .values(
                status="consumed",
                selection_revision=1,
                total_count=total,
                selected_at=func.now(),
                consumed_by_round_id=round_id,
                basis_summary_revision=controls["summary_revision"],
                counts_changed_since_request=observed is not None
                and observed != controls["summary_revision"],
                owner_id=None,
                lease_until=None,
            )
            .where(Selection.id == row["member_selection_id"]),
        )
        orm_result = orm.execute(
            cur,
            update(Round)
            .values(
                state="active" if total else "completed",
                target_count=total,
                counts=orm.payload(counts(total=total)),
                frozen_at=func.now(),
                owner_id=None,
                lease_until=None,
                completion_reason="empty" if not total else None,
                completed_at=case((literal(total) == 0, func.now()), else_=None),
            )
            .where(Round.id == round_id)
            .returning(*orm.columns(Round)),
        )
        result = dict(orm_result.fetchone())
        orm_result = orm.execute(
            cur,
            update(Control)
            .values(
                counts=orm.payload(new_counts),
                metrics=orm.payload(new_metrics),
                summary_revision=Control.summary_revision + 1,
                projected_at=func.now(),
                updated_at=func.now(),
            )
            .where(Control.batch_id == batch_id),
        )
        from core.storage.operations.bulk_projection import _complete_rounds

        _complete_rounds(cur, batch_id)
        return result


def fail_round(
    round_id: int, *, error_code: str, owner_id: str | None = None, fence: int | None = None
) -> bool:
    """准备契约失败持久收口，不能留下永久 preparing；数据库故障由调用方重试。"""
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        identity = orm.required(cur, select(Round.batch_id).where(Round.id == round_id))
        guard(cur, identity["batch_id"])
        require_row(
            cur,
            _mapped.select(_mapped.Control.batch_id)
            .where(_mapped.Control.batch_id == identity["batch_id"])
            .with_for_update(),
        )
        row = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Round))
            .where(_mapped.Round.id == round_id)
            .with_for_update(),
        )
        if row["state"] != "preparing":
            return False
        if owner_id is not None and (row["owner_id"] != owner_id or row["fence"] != fence):
            return False
        orm.execute(
            cur,
            update(Selection)
            .values(
                status="failed", error_code=error_code, owner_id=None, lease_until=None, updated_at=func.now()
            )
            .where(Selection.id == row["member_selection_id"]),
        )
        orm.execute(
            cur,
            update(Round)
            .values(
                state="failed",
                preparation_error_code=error_code,
                owner_id=None,
                lease_until=None,
                completed_at=func.now(),
            )
            .where(Round.id == round_id),
        )
        from core.storage.operations.bulk_projection import _complete_rounds

        _complete_rounds(cur, identity["batch_id"])
        return True


def _cancel_preparing(cur, row: dict) -> dict:
    orm_result = orm.execute(
        cur,
        update(Selection)
        .values(status="failed", error_code="selection_cancelled", owner_id=None, lease_until=None)
        .where(Selection.id == row["member_selection_id"], Selection.status == "preparing"),
    )
    orm_result = orm.execute(
        cur,
        update(Round)
        .values(
            state="completed",
            completion_reason="cancelled_before_freeze",
            completed_at=func.now(),
            owner_id=None,
            lease_until=None,
            target_count=None,
        )
        .where(Round.id == row["id"])
        .returning(*orm.columns(Round)),
    )
    return dict(orm_result.fetchone())
