"""重跑轮次的受理、冻结和准备收口。"""
from __future__ import annotations

from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    add_counts,
    counts,
    digest,
    dumps,
    guard,
    receipt,
    request_guard,
    require_row,
    table,
    validate_key,
)
from core.storage.operations.bulk_selections import (
    _source_target_filter,
    validate_member_scope,
)


def create_round(
    batch_id: int, *, request_key: str, source: dict, selection: dict, observed_summary_revision: int | None = None
) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    validate_key(request_key)
    hashed = digest({"source": source, "selection": selection, "observed_summary_revision": observed_summary_revision})
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        request_guard(cur, f"round:{batch_id}", request_key)
        cur.execute(
            f"SELECT * FROM {table('operation_batch_rounds')} WHERE batch_id=%s AND request_key=%s",
            (batch_id, request_key),
        )
        previous = receipt(cur.fetchone(), hashed)
        if previous:
            return previous
        controls = require_row(
            cur, f"SELECT * FROM {table('operation_batch_controls')} WHERE batch_id=%s FOR UPDATE", (batch_id,)
        )
        if source.get("view") == "round":
            require_row(
                cur,
                f"SELECT id FROM {table('operation_batch_rounds')} WHERE id=%s AND batch_id=%s",
                (source.get("round_id"), batch_id),
            )
        if controls["purge_started_at"]:
            raise BulkError("batch_history_expired", "该批次历史已进入清理，不能重跑")
        query = {"source": source, "selection": selection}
        cur.execute(
            f"""INSERT INTO {table("operation_selections")}
          (selection_kind,request_key,request_hash,query_version,query_spec,action_key,action_version,parameters,
           parameters_hash,config_revision,config_snapshot,status,expires_at,basis_batch_id,observed_summary_revision)
          VALUES ('retry_members',%s,%s,1,%s::jsonb,%s,%s,%s::jsonb,%s,%s,%s::jsonb,'preparing',
                  now()+interval '7 days',%s,%s) RETURNING id""",
            (
                f"round:{batch_id}:{request_key}",
                hashed,
                dumps(query),
                controls["action_key"],
                controls["action_version"],
                dumps(controls["parameters"]),
                digest(controls["parameters"]),
                controls["config_revision"],
                dumps(controls["config_snapshot"]),
                batch_id,
                observed_summary_revision
                if observed_summary_revision is not None
                else source.get("observed_summary_revision"),
            ),
        )
        selection_id = cur.fetchone()["id"]
        cur.execute(
            f"""INSERT INTO {table("operation_batch_rounds")}
          (batch_id,round_no,request_kind,request_key,request_hash,state,member_selection_id)
          VALUES (%s,%s,'manual_retry',%s,%s,'preparing',%s) RETURNING *""",
            (batch_id, controls["next_round_no"], request_key, hashed, selection_id),
        )
        result = dict(cur.fetchone(), reused=False)
        cur.execute(
            f"""UPDATE {table("operation_batch_controls")} SET next_round_no=next_round_no+1,
          state='active',control_revision=control_revision+1,updated_at=now() WHERE batch_id=%s""",
            (batch_id,),
        )
        return result


def freeze_round(round_id: int, *, owner_id: str | None = None, fence: int | None = None) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        identity = require_row(cur, f"SELECT batch_id FROM {table('operation_batch_rounds')} WHERE id=%s", (round_id,))
        batch_id = identity["batch_id"]
        guard(cur, batch_id)
        controls = require_row(
            cur, f"SELECT * FROM {table('operation_batch_controls')} WHERE batch_id=%s FOR UPDATE", (batch_id,)
        )
        row = require_row(cur, f"SELECT * FROM {table('operation_batch_rounds')} WHERE id=%s FOR UPDATE", (round_id,))
        if row["state"] != "preparing":
            return row
        if owner_id is not None and (row["owner_id"] != owner_id or row["fence"] != fence):
            raise BulkError("lease_lost", "轮次准备租约已失效")
        cur.execute(
            f"""SELECT 1 FROM {table("operation_batch_rounds")} WHERE batch_id=%s
          AND round_no<%s AND state='preparing' LIMIT 1""",
            (batch_id, row["round_no"]),
        )
        if cur.fetchone():
            cur.execute(
                f"""UPDATE {table("operation_batch_rounds")} SET owner_id=NULL,lease_until=NULL,
              next_attempt_at=now()+interval '1 second' WHERE id=%s""",
                (round_id,),
            )
            return dict(row, deferred=True)
        if row["control_action"] != "none":
            return bulk_batches._cancel_preparing(cur, row)
        selected = require_row(
            cur, f"SELECT * FROM {table('operation_selections')} WHERE id=%s FOR UPDATE", (row["member_selection_id"],)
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

        cur.execute(
            f"""UPDATE {table("operation_selection_targets")} root SET latest_requested_round_id=%s,
          current_contribution='{{"pending_submit":1}}'::jsonb,current_projection_revision=root.current_projection_revision+1
          FROM {table("operation_selection_targets")} member WHERE member.canonical_target_id=root.id AND member.selection_id=%s""",
            (round_id, row["member_selection_id"]),
        )
        observed = selected["observed_summary_revision"]
        cur.execute(
            f"""UPDATE {table("operation_selections")} SET status='consumed',selection_revision=1,total_count=%s,
          selected_at=now(),consumed_by_round_id=%s,basis_summary_revision=%s,counts_changed_since_request=%s,
          owner_id=NULL,lease_until=NULL WHERE id=%s""",
            (
                total,
                round_id,
                controls["summary_revision"],
                observed is not None and observed != controls["summary_revision"],
                row["member_selection_id"],
            ),
        )
        cur.execute(
            f"""UPDATE {table("operation_batch_rounds")} SET state=%s,target_count=%s,counts=%s::jsonb,
          frozen_at=now(),owner_id=NULL,lease_until=NULL,completion_reason=%s,
          completed_at=CASE WHEN %s=0 THEN now() ELSE NULL END WHERE id=%s RETURNING *""",
            (
                "active" if total else "completed",
                total,
                dumps(counts(total=total)),
                "empty" if not total else None,
                total,
                round_id,
            ),
        )
        result = dict(cur.fetchone())
        cur.execute(
            f"""UPDATE {table("operation_batch_controls")} SET counts=%s::jsonb,metrics=%s::jsonb,summary_revision=summary_revision+1,
          projected_at=now(),updated_at=now() WHERE batch_id=%s""",
            (dumps(new_counts), dumps(new_metrics), batch_id),
        )
        from core.storage.operations.bulk_projection import _complete_rounds

        _complete_rounds(cur, batch_id)
        return result


def fail_round(round_id: int, *, error_code: str, owner_id: str | None = None, fence: int | None = None) -> bool:
    """准备契约失败持久收口，不能留下永久 preparing；数据库故障由调用方重试。"""
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        identity = require_row(cur, f"SELECT batch_id FROM {table('operation_batch_rounds')} WHERE id=%s", (round_id,))
        guard(cur, identity["batch_id"])
        require_row(
            cur,
            f"SELECT batch_id FROM {table('operation_batch_controls')} WHERE batch_id=%s FOR UPDATE",
            (identity["batch_id"],),
        )
        row = require_row(cur, f"SELECT * FROM {table('operation_batch_rounds')} WHERE id=%s FOR UPDATE", (round_id,))
        if row["state"] != "preparing":
            return False
        if owner_id is not None and (row["owner_id"] != owner_id or row["fence"] != fence):
            return False
        cur.execute(
            f"""UPDATE {table("operation_selections")} SET status='failed',error_code=%s,
          owner_id=NULL,lease_until=NULL,updated_at=now() WHERE id=%s""",
            (error_code, row["member_selection_id"]),
        )
        cur.execute(
            f"""UPDATE {table("operation_batch_rounds")} SET state='failed',preparation_error_code=%s,
          owner_id=NULL,lease_until=NULL,completed_at=now() WHERE id=%s""",
            (error_code, round_id),
        )
        from core.storage.operations.bulk_projection import _complete_rounds

        _complete_rounds(cur, identity["batch_id"])
        return True


def _cancel_preparing(cur, row: dict) -> dict:
    cur.execute(
        f"""UPDATE {table("operation_selections")} SET status='failed',error_code='selection_cancelled',
      owner_id=NULL,lease_until=NULL WHERE id=%s AND status='preparing' """,
        (row["member_selection_id"],),
    )
    cur.execute(
        f"""UPDATE {table("operation_batch_rounds")} SET state='completed',completion_reason='cancelled_before_freeze',
      completed_at=now(),owner_id=NULL,lease_until=NULL,target_count=NULL WHERE id=%s RETURNING *""",
        (row["id"],),
    )
    return dict(cur.fetchone())
