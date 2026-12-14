"""账号名单冻结、同语句证据快照及预检写入。"""
from __future__ import annotations

import time
from contextlib import contextmanager
from functools import partial

from core.bulk_operations.preflight_policy import PLAN_CHECK_POLICY, effective_settings
from core.storage import records
from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import BulkError, dumps, guard, public_selection, require_row, table


_DISPLAY = "jsonb_build_object('email',COALESCE(email,''),'created_at',created_at)"
_MATCH = """jsonb_build_object('created_at',created_at,'promotion',account_promotion_value,
  'reason_code',CASE WHEN email IS NULL THEN 'account_missing' WHEN deactivated THEN 'account_deactivated' ELSE NULL END)"""
_BASELINE = """jsonb_build_object('plan_type',plan_type,'current_plan_type',current_plan_type,
  'promotion',account_promotion_value,'has_password',account_has_password,'totp_enabled',account_totp_enabled,
  'has_access_token',account_has_access_token,'codex_credential_state',codex_credential_state,
  'plan_check',plan_comparison)"""


def _account_select(*, plan_baseline: bool = False) -> str:
    columns = """a.email,a.created_at,a.account_promotion_value,a.plan_type,a.current_plan_type,
      a.deactivated,a.archived,a.account_has_password,a.account_totp_enabled,a.account_has_access_token,
      a.codex_credential_state"""
    if not plan_baseline:
        return columns + ",NULL::jsonb AS plan_comparison"
    # 与名单在同一语句快照读取，仅保留比较所需证据，不复制会话或完整响应。
    return columns + """,jsonb_build_object(
      'product','plus','status',a.plan_check_status,'ok',a.plan_check_ok,
      'countries',a.data->'plan_check_countries','partial',a.data->'plan_check_partial',
      'checked_at',COALESCE(NULLIF(a.plan_last_success_at,''),a.data->>'plan_checked_at'),
      'frozen_at',statement_timestamp(),'plus_offer_kind',a.plus_promo_kind,
      'stale',a.data->'plan_check_stale',
      'country_results',(SELECT jsonb_agg(jsonb_build_object(
        'country',item->'country','status',item->'status','checked_at',item->'checked_at',
        'ok',item->'result'->'ok','stale',item->'stale'))
        FROM jsonb_array_elements(CASE WHEN jsonb_typeof(a.data->'plan_check_country_results')='array'
          THEN a.data->'plan_check_country_results' ELSE '[]'::jsonb END) item),
      'promotions',(SELECT jsonb_agg(jsonb_build_object(
        'plan',item->'plan','kind',item->'kind','stale',item->'stale',
        'expired',item->'expired','expires_at',item->'expires_at'))
        FROM jsonb_array_elements(CASE WHEN jsonb_typeof(a.data->'account_promotions')='array'
          THEN a.data->'account_promotions' ELSE '[]'::jsonb END) item)
      ) AS plan_comparison"""


@contextmanager
def _observe_freeze(selection_id: int, fence: int | None):
    """在连接上下文退出后记录耗时，包含提交或回滚。"""
    from core.storage.operations import bulk_selections as selections

    started = time.monotonic()
    timing = {}
    outcome = "interrupted"
    try:
        yield timing
        outcome = timing.get("outcome", "completed")
    except Exception as exc:
        outcome = exc.code if isinstance(exc, BulkError) else getattr(exc, "sqlstate", None) or type(exc).__name__
        raise
    finally:
        finished = time.monotonic()
        query_started = timing.get("query_started")
        query_finished = timing.get("query_finished")
        query_end = finished if query_finished is None else query_finished
        prepare_ms = f"{(query_started - started) * 1000:.1f}" if query_started is not None else "-"
        query_ms = f"{(query_end - query_started) * 1000:.1f}" if query_started is not None else "-"
        finalize_ms = f"{(finished - query_finished) * 1000:.1f}" if query_finished is not None else "-"
        selections.logger.info("批次名单固定结束 selection_id=%s fence=%s target_count=%s outcome=%s "
                    "prepare_ms=%s query_ms=%s finalize_ms=%s freeze_ms=%.1f",
                    selection_id, fence, timing.get("target_count"), outcome,
                    prepare_ms, query_ms, finalize_ms, (finished - started) * 1000)


def freeze_selection(
    selection_id: int,
    *,
    where_sql: str | None = None,
    params=(),
    owner_id: str | None = None,
    fence: int | None = None,
    preflight=None,
    preflight_identity_only: bool = False,
    preflight_policy: str | None = None,
) -> dict:
    from core.storage.operations import bulk_selections as selections

    if preflight_policy is not None and preflight_policy != PLAN_CHECK_POLICY:
        raise BulkError("unknown_preflight_policy", "不支持的预检策略", 422)
    if preflight_policy is not None and preflight is not None:
        raise BulkError("preflight_policy_conflict", "内置策略不能与自定义预检同时使用", 422)
    bulk_schema.init()
    with selections._observe_freeze(selection_id, fence) as timing, selections.connect() as conn, conn.cursor() as cur:
        # 来源批的投影锁必须早于selection锁；普通选择不争批次控制锁。
        row = require_row(cur, f"SELECT * FROM {table('operation_selections')} WHERE id=%s", (selection_id,))
        if row["selection_kind"] == "retry_members":
            raise BulkError("retry_selection_owned_by_round", "重跑选择须由所属轮次固定")
        if row["basis_batch_id"]:
            guard(cur, row["basis_batch_id"])
            basis = require_row(
                cur,
                f"SELECT * FROM {table('operation_batch_controls')} WHERE batch_id=%s FOR UPDATE",
                (row["basis_batch_id"],),
            )
        else:
            basis = None
        row = require_row(cur, f"SELECT * FROM {table('operation_selections')} WHERE id=%s FOR UPDATE", (selection_id,))
        if preflight_policy is not None and row["action_key"] != "plan_check":
            raise BulkError("preflight_policy_operation_mismatch", "预检策略与操作不匹配", 422)
        if row["status"] in ("ready", "consumed"):
            timing.update(outcome=row["status"], target_count=row["total_count"])
            return public_selection(row)
        if row["status"] != "preparing":
            raise BulkError("selection_not_preparing", "选择请求已结束")
        if owner_id is not None and (row["owner_id"] != owner_id or row["fence"] != fence):
            raise BulkError("lease_lost", "选择准备租约已失效")
        source = row["query_spec"]["source"]
        account_table = records._qualified(records.ACCOUNTS)
        account_select = selections._account_select(plan_baseline=row["action_key"] == "plan_check")
        if preflight_policy is not None:
            from core.storage.operations import plan_preflight
            account_select += plan_preflight.extra_account_columns()
        args: list = []
        limit = source.get("limit", source.get("query", {}).get("limit"))
        if limit is not None and (isinstance(limit, bool) or int(limit) <= 0):
            raise BulkError("invalid_selection_limit", "选择数量必须大于零", 422)
        if row["selection_kind"] == "explicit_ids":
            query = f"""SELECT requested.id,requested.ordinal,{account_select}
                FROM unnest(%s::bigint[]) WITH ORDINALITY requested(id,ordinal)
                LEFT JOIN {account_table} a ON a.id=requested.id"""
            args = [source["ids"]]
        elif row["selection_kind"] == "batch_targets":
            scope = dict(source.get("selection", {"kind": "all"}))
            if source.get("view") == "round":
                scope["round_id"] = source.get("round_id")
            selections.validate_member_scope(cur, scope, basis)
            subset, subset_args = selections._source_target_filter(scope, basis, cur=cur)
            query = f"""SELECT root.target_id AS id,row_number() OVER(ORDER BY root.ordinal) AS ordinal,{account_select}
                FROM {table("operation_selection_targets")} root
                LEFT JOIN {account_table} a ON a.id=root.target_id
                WHERE root.selection_id=%s AND ({subset}) ORDER BY root.ordinal"""
            args = [basis["selection_id"], *subset_args]
        else:
            if where_sql is None:
                from core.storage.accounts.query import compile_query
                spec = row["query_spec"].get("query", row["query_spec"])
                where_sql, params = compile_query(spec, exclude_sales=source.get("kind") in {"query", "account_query"}) if spec else ("TRUE", [])
            # 仅接收服务端AccountQuerySpec编译器生成的谓词，禁止客户端SQL拼接。
            if ";" in where_sql or "--" in where_sql or "/*" in where_sql:
                raise BulkError("invalid_query_predicate", "账号查询谓词不合法", 422)
            query = f"""SELECT a.id,row_number() OVER(ORDER BY a.id DESC) AS ordinal,{account_select}
                FROM {account_table} a WHERE ({where_sql}) ORDER BY a.id DESC LIMIT %s"""
            args = [*params, min(int(limit), 100001) if limit is not None else 100001]
        # 候选查询和名单快照写入是同一条 SQL。套餐内置预检在同一条 SQL 里执行。
        timing["query_started"] = time.monotonic()
        frozen = None
        if preflight_policy is not None:
            # 大名单的 CTE 基数估算可能触发秒级 JIT 编译；仅限制本次
            # 内置预检事务（含 Unicode 回退），提交/回滚后恢复连接原值。
            cur.execute("SET LOCAL jit = off")
            policy_settings = effective_settings(row["config_snapshot"] or {})
            frozen = plan_preflight.freeze(
                cur, query=query, args=args, selection_id=selection_id,
                basis_revision=basis["summary_revision"] if basis else None,
                settings=policy_settings, display=_DISPLAY, match=_MATCH, baseline=_BASELINE)
            if frozen is None:
                preflight = partial(plan_preflight.fallback_receipts, settings=policy_settings)
                preflight_identity_only = True
        if frozen is None:
            cur.execute(
                f"""WITH candidates AS MATERIALIZED ({query}), inserted AS (
          INSERT INTO {table("operation_selection_targets")}
            (selection_id,target_kind,target_id,ordinal,display_snapshot,match_evidence,baseline)
          SELECT %s,'account',id,ordinal,
            {_DISPLAY},{_MATCH},{_BASELINE}
          FROM candidates RETURNING id)
          UPDATE {table("operation_selections")} SET total_count=(SELECT count(*) FROM inserted),
            selected_at=statement_timestamp(),selection_revision=1,status='preparing',owner_id=NULL,lease_until=NULL,
            basis_summary_revision=%s,updated_at=now() WHERE id=%s RETURNING *""",
                (*args, selection_id, basis["summary_revision"] if basis else None, selection_id),
            )
            frozen = dict(cur.fetchone())
        timing["query_finished"] = time.monotonic()
        timing["target_count"] = frozen["total_count"]
        if int(frozen["total_count"]) > 100000:
            raise BulkError("selection_capacity_exceeded", "匹配范围超过100,000个账号，请设置数量上限或缩小条件", 422)
        # 预检可追加固定目标的有限证据，必须纯数据库操作，不能发远端请求。
        if preflight is not None:
            summary = {"ready": 0, "waiting_account": 0, "not_executable": 0}
            cursor = 0
            columns = "id,target_id,target_id AS account_id,ordinal"
            if not preflight_identity_only:
                columns += ",display_snapshot,baseline,match_evidence"
            while True:
                cur.execute(
                    f"""SELECT {columns}
                  FROM {table("operation_selection_targets")} WHERE selection_id=%s AND ordinal>%s
                  ORDER BY ordinal LIMIT 5000""",
                    (selection_id, cursor),
                )
                targets = [dict(value) for value in cur.fetchall()]
                if not targets:
                    break
                if row['action_key'] == 'team_join':
                    from core.storage.teams.work_unit import _scope
                    with _scope(conn, read_only=True) as work:
                        checks = list(preflight(targets, work))
                else:
                    from core.storage.operations.bulk_execution_work import execution_scope
                    with execution_scope(conn, read_only=True) as work:
                        checks = list(preflight(targets, work))
                identities = {int(value["id"]) for value in targets}
                if len(checks) != len(targets) or {int(value["target_id"]) for value in checks} != identities:
                    raise BulkError("invalid_preflight_receipts", "预检未返回完整目标回执", 500)
                for check in checks:
                    status = check.get("status", "not_executable")
                    summary[status] = summary.get(status, 0) + 1
                cur.execute(
                    f"""UPDATE {table("operation_selection_targets")} target
                  SET match_evidence=match_evidence || jsonb_build_object('preflight',data.value)
                  FROM jsonb_array_elements(%s::jsonb) data(value)
                  WHERE target.id=(data.value->>'target_id')::bigint AND target.selection_id=%s""",
                    (dumps(checks), selection_id),
                )
                cursor = targets[-1]["ordinal"]
            cur.execute(
                f"UPDATE {table('operation_selections')} SET preflight_summary=%s::jsonb,preflight_at=now() WHERE id=%s RETURNING *",
                (dumps(summary), selection_id),
            )
            frozen = dict(cur.fetchone())
        cur.execute(
            f"UPDATE {table('operation_selections')} SET status='ready' WHERE id=%s RETURNING *", (selection_id,)
        )
        frozen = dict(cur.fetchone())
        timing["outcome"] = frozen["status"]
        return public_selection(frozen)


def freeze_account_selection(selection_id, *, owner_id=None, fence=None, preflight=None,
                             preflight_identity_only=False, preflight_policy=None, repository=None):
    """按已保存的领域查询固定名单；旧 SQL 覆盖仅留给内部兼容入口。"""
    from core.storage.operations import bulk_selections
    values = {"owner_id": owner_id, "fence": fence}
    if preflight is not None:
        values["preflight"] = preflight
    if preflight_identity_only:
        values["preflight_identity_only"] = True
    if preflight_policy is not None:
        values["preflight_policy"] = preflight_policy
    return (repository or bulk_selections).freeze_selection(selection_id, **values)
