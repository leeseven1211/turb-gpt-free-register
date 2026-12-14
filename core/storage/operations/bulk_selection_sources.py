"""批次选择的旧来源、合法成员范围和结果筛选谓词。"""

from __future__ import annotations

from sqlalchemy import select, func
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationSelectionTarget as Member,
    OperationBatchRound as Round,
)

from core.operations.presentation import public_result_status
from core.storage.operations.bulk_common import (
    BulkError,
    plan_query_outcome_sql,
    positive_ids,
    public_reason_target_ids,
    table,
    target_status_sql,
)


_RESULT_FILTERS = {
    "query_outcome",
    "refresh_outcome",
    "validation_method",
    "refresh_driver",
    "token_expired",
    "needs_live_check",
    "account_plan_type",
    "plus_offer_kind",
    "confirmed_no_offer",
    "comparison",
    "confirmation",
    "material_state",
    "attempt_outcome",
    "credential_confirmation",
    "goal_satisfied",
}


def _source_target_filter(selection: dict, basis: dict, alias: str = "root", *, cur=None) -> tuple[str, list]:
    kind = selection.get("kind", "all")
    round_id = selection.get("round_id")
    round_scope = (
        f"""EXISTS(SELECT 1 FROM {table("operation_batch_rounds")} source_round
          JOIN {table("operation_selection_targets")} source_member ON source_member.selection_id=source_round.member_selection_id
          WHERE source_round.id=%s AND source_round.batch_id=%s
            AND COALESCE(source_member.canonical_target_id,source_member.id)={alias}.id)"""
        if round_id
        else "TRUE"
    )
    scope_args = [int(round_id), basis["batch_id"]] if round_id else []
    if kind in ("all", "all_targets"):
        return round_scope, scope_args
    if kind in ("targets", "ids"):
        return f"({alias}.id=ANY(%s::bigint[]) AND ({round_scope}))", [
            positive_ids(selection.get("target_ids", selection.get("ids", []))),
            *scope_args,
        ]
    if kind == "result_filter":
        from core.storage.operations import bulk_selections as selections

        outcomes = selection.get("states", selection.get("outcomes", selection.get("outcome", [])))
        if isinstance(outcomes, str):
            outcomes = [outcomes]
        if not outcomes:
            raise BulkError("invalid_result_filter", "必须选择结果分类", 422)
        outcomes = list(dict.fromkeys(public_result_status(value) for value in outcomes))
        reason_ids = (
            public_reason_target_ids(cur, basis["batch_id"], selection["reason_codes"])
            if cur is not None and selection.get("reason_codes")
            else None
        )
        result_conditions, result_args = selections.result_predicate(
            selection, "tr", reason_target_ids=reason_ids
        )
        if round_id:
            return (
                f"""EXISTS(SELECT 1 FROM {table("operation_batch_rounds")} source_round
                  JOIN {table("operation_selection_targets")} source_member
                    ON source_member.selection_id=source_round.member_selection_id
                  LEFT JOIN {table("operation_batch_target_rounds")} tr
                    ON tr.round_id=source_round.id
                    AND tr.canonical_target_id=COALESCE(source_member.canonical_target_id,source_member.id)
                  WHERE source_round.id=%s AND source_round.batch_id=%s
                    AND COALESCE(source_member.canonical_target_id,source_member.id)={alias}.id
                    AND {target_status_sql("COALESCE(tr.outcome,source_round.unmaterialized_bucket)")}=ANY(%s)
                    AND ({result_conditions}))""",
                [int(round_id), basis["batch_id"], outcomes, *result_args],
            )
        current_outcome = f"COALESCE(tr.outcome,(SELECT e.key FROM jsonb_each_text({alias}.current_contribution) e WHERE e.value::bigint>0 LIMIT 1),'pending_submit')"
        return (
            f"""EXISTS(SELECT 1 FROM {table("operation_batch_rounds")} source_round
              LEFT JOIN {table("operation_batch_target_rounds")} tr
                ON tr.canonical_target_id={alias}.id AND tr.round_id=source_round.id
              WHERE source_round.id=COALESCE({alias}.latest_requested_round_id,%s)
              AND {target_status_sql(current_outcome)}=ANY(%s) AND ({result_conditions}))""",
            [basis["initial_round_id"], outcomes, *result_args],
        )
    raise BulkError("invalid_result_filter", "不支持的批次成员筛选", 422)


def result_predicate(spec: dict, alias: str = "tr", *, reason_target_ids=None) -> tuple[str, list]:
    clauses = []
    args = []
    reasons = spec.get("reason_codes")
    if reasons:
        if (
            not isinstance(reasons, (list, tuple))
            or len(reasons) > 30
            or any(not isinstance(value, str) or not value or len(value) > 120 for value in reasons)
        ):
            raise BulkError("invalid_result_filter", "错误分类必须是最多30项的字符串数组", 422)
        clauses.append(
            f"{alias}.id=ANY(%s::bigint[])"
            if reason_target_ids is not None
            else f"{alias}.reason_code=ANY(%s)"
        )
        args.append(reason_target_ids if reason_target_ids is not None else list(reasons))
    filters = spec.get("result_filters") or {}
    if not isinstance(filters, dict) or set(filters) - _RESULT_FILTERS:
        raise BulkError("invalid_result_filter", "包含不支持的结果字段", 422)
    for key, raw in filters.items():
        values = raw if isinstance(raw, list) else [raw]
        if not values or len(values) > 30:
            raise BulkError("invalid_result_filter", "结果条件数量无效", 422)
        if any(not isinstance(value, (str, int, float, bool)) or len(str(value)) > 200 for value in values):
            raise BulkError("invalid_result_filter", "结果条件必须为有限长度的标量值", 422)
        expression = f"{alias}.result->'result'->>%s"
        if key in {
            "query_outcome",
            "refresh_outcome",
            "attempt_outcome",
            "confirmation",
            "credential_confirmation",
        }:
            state = target_status_sql(f"{alias}.outcome", alias)
            if key == "query_outcome":
                from core.storage.operations import bulk_selections as selections

                converted = plan_query_outcome_sql(state, selections.source_summary_sql(alias))
            elif key == "attempt_outcome":
                converted = state
            else:
                not_executed = (
                    f"WHEN ({state}) IN ('not_executed','cancelled') THEN 'not_executed' "
                    if key == "refresh_outcome"
                    else f"WHEN ({state})='not_executed' OR (({state})='cancelled' AND "
                    f"{alias}.result->>'schema' LIKE 'token_refresh.%%') THEN 'not_executed' "
                    if key == "confirmation"
                    else ""
                )
                converted = (
                    f"CASE WHEN ({state}) IN ('queued','running','waiting','pending_submit','waiting_account') THEN 'pending' "
                    f"{not_executed}ELSE 'failed' END"
                )
            expression = (
                f"CASE WHEN ({expression}) IN ('attention_required','request_unknown','unconfirmed','unknown','not_confirmed') "
                f"THEN ({converted}) ELSE ({expression}) END"
            )
            # 字段键在 CASE 中出现两次，参数顺序必须与 SQL 占位符相同。
            args.extend([key] * expression.count("%s"))
            values = [public_result_status(value) for value in values]
        else:
            args.append(key)
        clauses.append(f"{expression}=ANY(%s)")
        args.append([str(x).lower() if isinstance(x, bool) else str(x) for x in values])
    return " AND ".join(clauses) if clauses else "TRUE", args


def validate_member_scope(cur, selection: dict, basis: dict) -> None:
    source_round = None
    if selection.get("round_id"):
        source_round = orm.required(
            cur,
            select(Round.id, Round.member_selection_id, Round.target_count).where(
                Round.id == int(selection["round_id"]), Round.batch_id == basis["batch_id"]
            ),
        )
        if source_round["target_count"] is None:
            raise BulkError("source_round_not_ready", "来源轮次尚未固定账号范围，不能复制或重跑", 409)
    if selection.get("kind") in ("targets", "ids"):
        ids = positive_ids(selection.get("target_ids", selection.get("ids", [])))
        orm_result = orm.execute(
            cur,
            select(func.count().label("total"))
            .select_from(Member)
            .where(Member.selection_id == basis["selection_id"], array_member(Member.id, ids)),
        )
        if int(orm_result.fetchone()["total"]) != len(ids):
            raise BulkError("target_outside_batch", "显式目标不属于来源批次", 422)
        if source_round:
            orm_result = orm.execute(
                cur,
                select(func.count().label("total"))
                .select_from(Member)
                .where(
                    Member.selection_id == source_round["member_selection_id"],
                    array_member(func.coalesce(Member.canonical_target_id, Member.id), ids),
                ),
            )
            if int(orm_result.fetchone()["total"]) != len(ids):
                raise BulkError("target_outside_round", "显式目标不属于指定来源轮次", 422)


def validate_result_filter(spec):
    """复用冻结时的校验规则，业务层不取得 SQL 或参数。"""
    result_predicate(spec)
