"""批次详情、固定目标分页及历史轮次读取。"""

from __future__ import annotations

from sqlalchemy import select, func, or_, BigInteger, literal
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationSelection as Selection,
    OperationBatchControl as Control,
    OperationBatchRound as Round,
    OperationTargetRound as Target,
    OperationRunLink as Link,
    OperationProjectionOutbox as Outbox,
)
from core.storage.orm.operation_entities import OperationRun as Run, OperationBatch as Batch

from core.operations.presentation import public_result_status
from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    preserve_partial_counts,
    preserve_partial_counts_many,
    public_batch,
    public_reason_target_ids,
    public_round,
    public_target_result,
    table,
    target_status_sql,
)
from core.storage.operations.bulk_selections import result_predicate


def get_batch(batch_id: int) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.require_readable()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        row = orm.required(
            cur,
            select(
                *[column for column in orm.columns(Control) if column.key != "created_at"],
                Batch.title.label("name"),
                Batch.created_at,
                Selection.query_spec,
                Selection.selected_at,
            )
            .join(Batch, Batch.id == Control.batch_id)
            .join(Selection, Selection.id == Control.selection_id)
            .where(Control.batch_id == batch_id),
        )
        orm_result = orm.execute(
            cur,
            orm.all_columns(Round)
            .where(Round.batch_id == batch_id)
            .order_by(Round.round_no.desc())
            .limit(21),
        )
        rounds = [dict(x) for x in orm_result.fetchall()]
        result = public_batch(preserve_partial_counts(cur, row))
        result["rounds"] = [
            public_round(value) for value in preserve_partial_counts_many(cur, rounds[:20], by_round=True)
        ]
        result["rounds_has_more"] = len(rounds) > 20
        result["rounds_next_after_no"] = rounds[19]["round_no"] if len(rounds) > 20 else None
        orm_result = orm.execute(
            cur,
            select(
                func.extract("epoch", func.now() - Outbox.created_at).label("lag_seconds"),
                Outbox.error_code,
                Outbox.attempts,
                Outbox.available_at,
            )
            .join(Target, Target.id == Outbox.target_round_id)
            .where(
                Target.batch_id == batch_id,
                Outbox.consumer_kind == "bulk_target",
                Outbox.processed_at.is_(None),
            )
            .order_by(Outbox.id)
            .limit(1),
        )
        pending = orm_result.fetchone()
        lag = max(0, float(pending["lag_seconds"])) if pending else 0
        result["projection"] = {
            "state": "failed"
            if pending and pending["error_code"]
            else "delayed"
            if lag > 2
            else "syncing"
            if pending
            else "current",
            "lag_seconds": lag,
            "pending": bool(pending),
            "error_code": pending["error_code"] if pending else None,
            "attempts": pending["attempts"] if pending else 0,
            "next_retry_at": pending["available_at"] if pending else None,
        }
        result["selection_id"] = row["selection_id"]
        saved = row.get("query_spec") or {}
        source = saved.get("source", {})
        public_source = {
            key: source[key] for key in ("kind", "batch_id", "view", "round_id") if key in source
        }
        result["selection_summary"] = {
            "source": public_source,
            "query": saved.get("query")
            if saved.get("source", {}).get("kind") in ("query", "account_query")
            else None,
            "selected_at": row.get("selected_at"),
            "target_count": result["target_count"],
        }
        return result


def list_targets(
    batch_id: int,
    *,
    round_id: int | None = None,
    limit: int = 50,
    after_ordinal: int = 0,
    outcomes=None,
    q: str = "",
    reason_codes=None,
    result_filters=None,
) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.require_readable()
    size = max(1, min(100, int(limit)))
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        controls = orm.required(cur, orm.all_columns(Control).where(Control.batch_id == batch_id))
        if round_id:
            rnd = orm.required(
                cur, orm.all_columns(Round).where(Round.id == round_id, Round.batch_id == batch_id)
            )
            selection_id = rnd["member_selection_id"]
            join_round = "%s"
            join_args = [round_id]
            outcome = f"COALESCE(tr.outcome,'{rnd['unmaterialized_bucket']}')"
        else:
            selection_id = controls["selection_id"]
            join_round = "COALESCE(m.latest_requested_round_id,%s)"
            join_args = [controls["initial_round_id"]]
            outcome = "COALESCE(tr.outcome,(SELECT e.key FROM jsonb_each_text(m.current_contribution) e WHERE e.value::bigint=1 LIMIT 1),'pending_submit')"
        outcome = target_status_sql(outcome)
        clauses = ["m.selection_id=%s", "m.ordinal>%s"]
        args = [*join_args, selection_id, after_ordinal]
        if outcomes:
            clauses.append(f"{outcome}=ANY(%s)")
            args.append(
                [
                    public_result_status(value)
                    for value in ([outcomes] if isinstance(outcomes, str) else outcomes)
                ]
            )
        if q:
            clauses.append("(m.display_snapshot->>'email' ILIKE %s OR m.target_id::text=%s)")
            args.extend(["%" + str(q)[:120] + "%", str(q)[:120]])
        reason_ids = public_reason_target_ids(cur, batch_id, reason_codes) if reason_codes else None
        extra, extra_args = result_predicate(
            {"reason_codes": reason_codes, "result_filters": result_filters}, reason_target_ids=reason_ids
        )
        clauses.append(extra)
        args.extend(extra_args)
        cur.execute(
            f"""SELECT COALESCE(m.canonical_target_id,m.id) AS id,m.target_id AS account_id,m.target_id,
          m.ordinal,m.display_snapshot,m.baseline,m.match_evidence,tr.id AS target_round_id,tr.round_id,
          {outcome} AS outcome,COALESCE(tr.result,'{{}}'::jsonb) AS result,tr.reason_code,
          tr.chain_state,tr.chain_started_at,tr.chain_closed_at,tr.applied_revision AS result_revision
          FROM {table("operation_selection_targets")} m LEFT JOIN {table("operation_batch_target_rounds")} tr
            ON tr.canonical_target_id=COALESCE(m.canonical_target_id,m.id) AND tr.round_id={join_round}
          WHERE {" AND ".join(clauses)} ORDER BY m.ordinal LIMIT %s""",
            (*args, size + 1),
        )
        rows = [dict(x) for x in cur.fetchall()]
        target_ids = [x["target_round_id"] for x in rows[:size] if x["target_round_id"]]
        if target_ids:
            orm_result = orm.execute(
                cur,
                select(
                    Link.target_round_id,
                    Link.task_id_snapshot.label("task_id"),
                    Link.run_id_snapshot.label("run_id"),
                    Run.result_summary.label("source_summary"),
                    Run.error_message.label("source_message"),
                    Run.error_code.label("source_error_code"),
                    Run.cancel_reason.label("source_cancel_reason"),
                )
                .outerjoin(Run, Run.id == Link.run_id_snapshot)
                .where(
                    array_member(Link.target_round_id, target_ids),
                    Link.relation.in_(["owned_root", "owned_continuation"]),
                )
                .distinct(Link.target_round_id)
                .order_by(Link.target_round_id, Link.execution_generation.desc(), Link.id.desc()),
            )
            links = {x["target_round_id"]: dict(x) for x in orm_result.fetchall()}
            for item in rows:
                item.update(links.get(item["target_round_id"], {}))
        for item in rows:
            source_summary = item.pop("source_summary", None)
            item["result"] = public_target_result(
                dict(item["result"], state=item["outcome"]),
                summary=source_summary,
                message=item.pop("source_message", None),
                error_code=item.pop("source_error_code", None),
                cancel_reason=item.pop("source_cancel_reason", None),
            )
            if item["result"].get("reason"):
                item["reason_code"] = item["result"]["reason"]["code"]
        return {
            "items": rows[:size],
            "summary_revision": controls["summary_revision"],
            "page": {
                "has_more": len(rows) > size,
                "next_cursor": rows[size - 1]["ordinal"] if len(rows) > size else None,
            },
        }


def get_round(batch_id: int, round_id: int) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.require_readable()
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        row = orm.required(
            cur, orm.all_columns(Round).where(Round.id == round_id, Round.batch_id == batch_id)
        )
        return public_round(preserve_partial_counts(cur, row, round_id=round_id))


def list_rounds(batch_id: int, *, limit: int = 100, after_round_no: int | None = None) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.require_readable()
    size = max(1, min(100, limit))
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        orm.required(cur, select(Control.batch_id).where(Control.batch_id == batch_id))
        orm_result = orm.execute(
            cur,
            orm.all_columns(Round)
            .where(
                Round.batch_id == batch_id,
                or_(
                    literal(after_round_no, BigInteger).is_(None),
                    Round.round_no < literal(after_round_no, BigInteger),
                ),
            )
            .order_by(Round.round_no.desc())
            .limit(size + 1),
        )
        raw_rows = [dict(row) for row in orm_result.fetchall()]
        rows = [public_round(row) for row in preserve_partial_counts_many(cur, raw_rows, by_round=True)]
        return {
            "items": rows[:size],
            "page": {
                "has_more": len(rows) > size,
                "next_cursor": rows[size - 1]["round_no"] if len(rows) > size else None,
            },
        }
