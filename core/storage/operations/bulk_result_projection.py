"""批量仓储的公开结果、筛选表达式及历史计数。"""
from __future__ import annotations

from core.storage.operations.result_projection import public_result_status_sql
from core.operations.presentation import public_result_status


def source_summary_sql(alias: str = "tr") -> str:
    """只引用目标原轮最近的所属 Run，后续账号状态不参与历史结果。"""
    from core.storage.operations import bulk_common

    return f"""(SELECT r.result_summary FROM {bulk_common.table('operation_batch_run_links')} l
      JOIN {bulk_common.table('operation_runs')} r ON r.id=l.run_id_snapshot
      WHERE l.target_round_id={alias}.id AND l.relation IN ('owned_root','owned_continuation')
      ORDER BY l.execution_generation DESC,l.id DESC LIMIT 1)"""


def target_status_sql(expression: str, alias: str = "tr") -> str:
    from core.storage.operations import bulk_common

    return public_result_status_sql(expression, bulk_common.source_summary_sql(alias))


def plan_query_outcome_sql(state_expression: str, summary_expression: str) -> str:
    """按套餐投影的成功国家事实还原旧查询结果，仅供公开读取筛选。"""
    active = "'queued','running','waiting','settling','cancelling','stopping','pending_submit','waiting_account'"
    return f"""(SELECT CASE WHEN state IN ({active}) THEN 'pending'
      WHEN eligible AND total>0 AND succeeded=total AND NOT partial THEN 'success'
      WHEN eligible THEN 'partial_success'
      WHEN state IN ('not_executed','cancelled') THEN 'not_executed' ELSE 'failed' END
      FROM (SELECT facts.*,
        CASE WHEN eligible AND initial_total=0 THEN 1 ELSE initial_total END AS total,
        CASE WHEN eligible AND initial_total=0 THEN 1
          WHEN eligible AND NOT has_success_count AND NOT partial AND state='success' THEN initial_total
          ELSE initial_succeeded END AS succeeded
        FROM (SELECT original.*,
          state IN ('success','partial_success') AND
            COALESCE(summary->'ok' NOT IN ('null'::jsonb,'false'::jsonb,'0'::jsonb,'\"\"'::jsonb,'[]'::jsonb,'{{}}'::jsonb),FALSE) AS eligible,
          COALESCE(summary->'plan_check_partial' NOT IN
            ('null'::jsonb,'false'::jsonb,'0'::jsonb,'\"\"'::jsonb,'[]'::jsonb,'{{}}'::jsonb),FALSE) AS partial,
          COALESCE(NULLIF(COALESCE(NULLIF(summary->>'country_total_count','')::bigint,0),0),
            jsonb_array_length(CASE WHEN jsonb_typeof(summary->'plan_check_countries')='array'
              THEN summary->'plan_check_countries' ELSE '[]'::jsonb END)) AS initial_total,
          COALESCE(NULLIF(summary->>'country_success_count','')::bigint,0) AS initial_succeeded,
          summary->'country_success_count' IS NOT NULL AND summary->'country_success_count'<>'null'::jsonb AS has_success_count
          FROM (SELECT ({state_expression}) AS state,COALESCE(({summary_expression}),'{{}}'::jsonb) AS summary) original
        ) facts
      ) completed)"""


def public_reason_target_ids(cur, batch_id: int, reason_codes) -> list[int]:
    """只有按原因筛选时读取本批证据，筛选采用与页面相同的分类结果。"""
    from core.storage.operations import bulk_common

    wanted = set(reason_codes)
    cur.execute(f"""SELECT tr.id,tr.outcome,tr.result,tr.reason_code,
      source.result_summary,source.error_message,source.error_code,source.cancel_reason
      FROM {bulk_common.table('operation_batch_target_rounds')} tr
      LEFT JOIN LATERAL (SELECT r.result_summary,r.error_message,r.error_code,r.cancel_reason
        FROM {bulk_common.table('operation_batch_run_links')} l JOIN {bulk_common.table('operation_runs')} r ON r.id=l.run_id_snapshot
        WHERE l.target_round_id=tr.id AND l.relation IN ('owned_root','owned_continuation')
        ORDER BY l.execution_generation DESC,l.id DESC LIMIT 1) source ON TRUE
      WHERE tr.batch_id=%s""", (batch_id,))
    matched = []
    while rows := cur.fetchmany(500):
        for row in rows:
            value = public_target_result(dict(row["result"] or {}, state=row["outcome"]),
                summary=row["result_summary"], message=row["error_message"], error_code=row["error_code"] or row["reason_code"],
                cancel_reason=row["cancel_reason"])
            if (value.get("reason") or {}).get("code") in wanted:
                matched.append(row["id"])
    return matched


def partial_counts_sql(scope: str, *, by_round: bool = False) -> str:
    """在调用方限定的批次或轮次集合内，按原目标所属 Run 聚合修正数量。"""
    from core.storage.operations import bulk_common

    identity = "tr.round_id" if by_round else "tr.batch_id"
    current = "" if by_round else "AND tr.round_id=COALESCE(root.latest_requested_round_id,c.initial_round_id)"
    # 历史轮不读父表字段；tr 的两个 NOT NULL/RESTRICT 外键已保证父行存在。
    # 当前批次仍需父表指针，才能选中各目标最近请求的轮次。
    parents = "" if by_round else f"""
      JOIN {bulk_common.table('operation_selection_targets')} root ON root.id=tr.canonical_target_id
      JOIN {bulk_common.table('operation_batch_controls')} c ON c.batch_id=tr.batch_id"""
    # 固定候选后再读 Run，防止优化器把证据子查询提前到范围筛选之前。
    return f"""WITH partial_candidates AS MATERIALIZED (
      SELECT tr.id,{identity} AS scope_id FROM {bulk_common.table('operation_batch_target_rounds')} tr {parents}
      WHERE ({scope}) {current} AND tr.outcome='attention_required')
      SELECT tr.scope_id,count(*) AS n FROM partial_candidates tr
      WHERE ({bulk_common.source_summary_sql()})->>'requested_status'='partial_success'
      GROUP BY tr.scope_id"""


def _apply_partial_counts(row: dict, partial: int) -> dict:
    """只复制需修正的计数，避免共享输入被二次扣减。"""
    if partial:
        row = dict(row, counts=dict(row["counts"]))
        row["counts"]["attention_required"] -= partial
        row["counts"]["partial_success"] = row["counts"].get("partial_success", 0) + partial
    return row


def preserve_partial_counts_many(cur, rows: list[dict], *, by_round: bool = False) -> list[dict]:
    """列表中的历史计数最多执行一次集合查询，现代计数无需查 Run。"""
    identities = [row["id"] if by_round else row.get("batch_id") or row.get("id") for row in rows]
    wanted = list({identity for identity, row in zip(identities, rows)
                   if int((row.get("counts") or {}).get("attention_required", 0))})
    if not wanted:
        return rows
    identity = "tr.round_id" if by_round else "tr.batch_id"
    # 单值等式让 generic plan 保留单范围估计；多值仍用数组，避免展开 IN 抬高 JIT 成本。
    scope = f"{identity}=%s::bigint" if len(wanted) == 1 else f"{identity}=ANY(%s::bigint[])"
    params = (wanted[0],) if len(wanted) == 1 else (wanted,)
    cur.execute(partial_counts_sql(scope, by_round=by_round), params)
    partials = {row["scope_id"]: int(row["n"]) for row in cur.fetchall()}
    return [_apply_partial_counts(row, partials.get(identity, 0)) for identity, row in zip(identities, rows)]


def preserve_partial_counts(cur, row: dict, *, round_id=None) -> dict:
    """兼容单行读取：旧汇总从同次 Run 找回明确的部分成功数量。"""
    if not int((row.get("counts") or {}).get("attention_required", 0)):
        return row
    if round_id:
        scoped = preserve_partial_counts_many(cur, [dict(row, id=round_id)], by_round=True)[0]
        return dict(row, counts=scoped["counts"]) if scoped["counts"] is not row.get("counts") else row
    return preserve_partial_counts_many(cur, [row])[0]


def public_target_result(value: dict, *, summary=None, message=None, error_code=None, cancel_reason=None) -> dict:
    """历史物化结果按当前公开契约读取，具体原因从原 Run 取证。"""
    from core.operations.errors import classify_task_error
    from core.storage.operations.bulk_common import public_metrics

    result = dict(value)
    summary = summary or {}
    state = public_result_status(result.get("state"), summary)
    result["state"] = state
    if "source_status" in result:
        result["source_status"] = public_result_status(result["source_status"], summary)
    fields = dict(result.get("result") or {})
    for key in ("refresh_outcome", "query_outcome", "attempt_outcome", "confirmation", "credential_confirmation", "after_state"):
        if fields.get(key) in {"attention_required", "request_unknown", "unconfirmed", "unknown", "not_confirmed"}:
            if key == "query_outcome":
                from core.bulk_operations.results import _plan

                fields[key] = _plan(summary, state, {})["query_outcome"]
            elif key == "attempt_outcome":
                fields[key] = state
            elif state in {"queued", "running", "waiting", "pending_submit", "waiting_account"}:
                fields[key] = "pending"
            elif state == "not_executed" and key in {"refresh_outcome", "confirmation"}:
                fields[key] = "not_executed"
            elif state == "cancelled" and (key == "refresh_outcome" or (
                key == "confirmation" and str(result.get("schema") or "").startswith("token_refresh.")
            )):
                fields[key] = "not_executed"
            else:
                fields[key] = "failed"
    result["result"] = fields
    contribution = dict(result.get("contribution") or {})
    if contribution:
        contribution.update(state=state, dimensions=public_metrics(contribution.get("dimensions") or {}))
        result["contribution"] = contribution
    if result.get("_metrics") is not None:
        result["_metrics"] = public_metrics(result["_metrics"])
    reason = dict(result.get("reason") or {})
    if state in {"failed", "partial_success", "cancelled"}:
        code = error_code or reason.get("code") or summary.get("cause_code") or ""
        if state != "cancelled" and not code:
            code = "diagnostic_cause_unresolved"
        info = classify_task_error(message or code, error_code=code,
            task_type=str(result.get("schema") or "").split(".")[0],
            stage=summary.get("failure_stage") or reason.get("stage") or fields.get("failure_stage") or "",
            result_summary=summary, task_status=state, cancel_reason=cancel_reason or "") or {}
        if state != "cancelled" or info.get("code") == "user.interrupted":
            reason.update(code=info.get("code") or code, summary=info.get("summary"), display_code=info.get("display_code"),
                          stage=info.get("stage") or reason.get("stage"))
            if "failure_stage" in fields:
                fields["failure_stage"] = reason["stage"]
            result["reason"] = reason
    return result
