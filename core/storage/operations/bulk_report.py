"""批量任务的只读报告：固定名单、所属轮次与 Run 证据。"""

from __future__ import annotations

from sqlalchemy import select, func, or_, BigInteger, literal
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationBatchControl as Control,
    OperationBatchRound as Round,
    OperationTargetRound as Target,
    OperationRunLink as Link,
    OperationProjectionOutbox as Outbox,
)
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.operation_entities import OperationEvent as Event

from collections import defaultdict
from concurrent.futures import Future
from copy import deepcopy
import hashlib
import threading
import time

from core.operations.presentation import public_result_status
from core.storage.operations import bulk_schema, store
from core.storage.operations.bulk_common import BulkError, OWNED, connect, table

_CACHE: dict[tuple, tuple[float | None, dict]] = {}
_IN_FLIGHT: dict[tuple, Future] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_SECONDS = 10
_CACHE_SIZE = 64
_REPORT_VERSION = 1
_COMPLETED_SCOPES = frozenset({"completed", "ended", "failed"})


from core.storage.operations.bulk_report_aggregation import (
    _timestamp as _timestamp,
    _duration as _duration,
    aggregate_report as aggregate_report,
)


def _load_historical_promotions(cur, targets: list[dict]) -> None:
    """仅缺少新版紧凑证据的本轮账号，按所属 Run 批量取最后逐国回执。"""
    from core.bulk_operations.plan_report_evidence import normalize_plan_report_evidence

    candidates = {}
    for target in targets:
        runs = target.get("runs") or []
        roots = [run for run in runs if run.get("relation") in {"owned_root", "owned_continuation"}]
        latest = max(roots, key=lambda run: (run.get("generation") or 0, run.get("id") or 0), default={})
        summary = latest.get("result_summary") or {}
        state = public_result_status(target["outcome"], summary)
        meta = summary.get("plan_report_evidence")
        if (
            not latest
            or state not in {"success", "partial_success"}
            or summary.get("ok") is not True
            or isinstance(meta, dict)
            and meta.get("version") == 1
        ):
            continue
        normalized = normalize_plan_report_evidence(
            runs, state=state, projected_result=(target.get("result") or {}).get("result") or {}
        )
        offer = normalized.get("offer") or {}
        promotions = summary.get("account_promotions")
        possibly_truncated = isinstance(promotions, list) and len(promotions) >= 120
        if possibly_truncated or not offer.get("has_offer") and not offer.get("confirmed_none"):
            candidates[latest["id"]] = latest
    if not candidates:
        return
    # run_id 的索引限定本次候选；不扫描账号历史，不逐账号发起查询。
    # 每个国家只保留最后回执，后来的失败不能被先前成功覆盖。
    country = func.coalesce(Event.detail["country"].astext, "")
    orm_result = orm.execute(
        cur,
        select(
            Event.run_id,
            func.jsonb_build_object(
                "country",
                Event.detail["country"],
                "phase",
                Event.detail["phase"],
                "ok",
                Event.detail["ok"],
                "current_plan_type",
                Event.detail["current_plan_type"],
                "checked_at",
                Event.detail["checked_at"],
                "account_promotions",
                Event.detail["account_promotions"],
                "truncated",
                func.coalesce(
                    Event.detail["truncated"], Event.detail["promotion_query_snapshot"]["truncated"]
                ),
                "promotion_query_snapshot",
                Event.detail["promotion_query_snapshot"],
            ).label("detail"),
        )
        .where(array_member(Event.run_id, list(candidates)), Event.event_type == "promotion.query.recorded")
        .distinct(Event.run_id, country)
        .order_by(
            Event.run_id,
            country,
            Event.created_at.desc(),
            Event.id.desc(),
        ),
    )
    for row in orm_result.fetchall():
        candidates[row["run_id"]].setdefault("promotion_query_records", []).append(row["detail"])


def _read_report_targets(cur, *, selection_id, join_round, join_args, outcome, operation_key):
    cur.execute(
        f"""SELECT m.id,m.target_id AS account_id,tr.id AS target_round_id,
      tr.chain_started_at,{outcome} AS outcome,COALESCE(tr.result,'{{}}'::jsonb) AS result
      FROM {table("operation_selection_targets")} m
      LEFT JOIN {table("operation_batch_target_rounds")} tr ON
        tr.canonical_target_id=COALESCE(m.canonical_target_id,m.id) AND tr.round_id={join_round}
      WHERE m.selection_id=%s ORDER BY m.ordinal""",
        (*join_args, selection_id),
    )
    targets = [dict(row) for row in cur.fetchall()]
    ids = [row["target_round_id"] for row in targets if row["target_round_id"]]
    by_target = defaultdict(list)
    if ids:
        orm_result = orm.execute(
            cur,
            select(
                Link.target_round_id,
                Link.relation,
                Link.execution_generation.label("generation"),
                Link.run_id_snapshot.label("id"),
                Run.status,
                Run.started_at,
                Run.completed_at,
                Run.result_summary,
                Run.error_code,
                func.jsonb_build_object("plan_auto_refresh_at", Run.data["plan_auto_refresh_at"]).label(
                    "data"
                ),
            )
            .outerjoin(Run, Run.id == Link.run_id_snapshot)
            .where(array_member(Link.target_round_id, ids), Link.relation.in_(OWNED))
            .order_by(Link.target_round_id, Link.execution_generation, Link.run_id_snapshot),
        )
        for row in orm_result.fetchall():
            by_target[row["target_round_id"]].append(dict(row))
    for target in targets:
        target["runs"] = by_target[target["target_round_id"]]
    if operation_key == "plan_check":
        _load_historical_promotions(cur, targets)
    return targets


def _get_task_report(
    batch_id: int, *, round_id: int | None = None, required_operation: str | None = None
) -> dict:
    """一次固定快照读取，合并同一已完成版本并发生成。"""
    bulk_schema.require_readable()
    owner = None
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            batch = orm.required(cur, orm.all_columns(Control).where(Control.batch_id == batch_id))
            from core.bulk_operations.catalog import OPERATIONS

            if (
                batch["action_key"] not in OPERATIONS
                or required_operation
                and batch["action_key"] != required_operation
            ):
                raise BulkError("report_operation_unsupported", "当前批次不支持此任务报告。", 422)
            if round_id is not None:
                row = orm.required(
                    cur, orm.all_columns(Round).where(Round.id == round_id, Round.batch_id == batch_id)
                )
                scope = dict(row, kind="round", round_id=row["id"])
                selection_id, join_round, join_args = row["member_selection_id"], "%s", [round_id]
                outcome = f"COALESCE(tr.outcome,'{row['unmaterialized_bucket']}')"
            else:
                scope = dict(batch, kind="current", target_count=0)
                selection_id, join_round, join_args = (
                    batch["selection_id"],
                    "COALESCE(m.latest_requested_round_id,%s)",
                    [batch["initial_round_id"]],
                )
                outcome = "COALESCE(tr.outcome,(SELECT e.key FROM jsonb_each_text(m.current_contribution) e WHERE e.value::bigint=1 LIMIT 1),'pending_submit')"
            # Run 写入及投影失败都可能早于汇总版本推进。先读取本快照待投影状态。
            orm_result = orm.execute(
                cur,
                select(
                    func.count(func.distinct(Outbox.target_round_id)).label("pending"),
                    func.bool_or(Outbox.error_code.is_not(None)).label("failed"),
                )
                .join(Target, Target.id == Outbox.target_round_id)
                .where(
                    Target.batch_id == batch_id,
                    Outbox.consumer_kind == "bulk_target",
                    Outbox.processed_at.is_(None),
                    or_(literal(round_id, BigInteger).is_(None), Target.round_id == round_id),
                ),
            )
            pending = orm_result.fetchone()
            projection = {
                "state": "failed" if pending["failed"] else "syncing" if pending["pending"] else "current",
                "pending_targets": pending["pending"],
            }
            database = hashlib.sha256(store.postgres_store.database_url().encode()).hexdigest()
            key = (
                database,
                store._schema_name(),
                batch["created_at"],
                batch["action_key"],
                batch_id,
                round_id,
                selection_id,
                scope["summary_revision"],
                batch["control_revision"],
                scope["control_revision"],
                scope["state"],
                scope.get("target_count"),
                _REPORT_VERSION,
            )
            reusable = projection["state"] == "current" and batch["purge_started_at"] is None
            completed_scope = reusable and scope["state"] in _COMPLETED_SCOPES
            waiting = None
            if reusable:
                with _CACHE_LOCK:
                    cached = _CACHE.pop(key, None)
                    if cached and (cached[0] is None or time.monotonic() < cached[0]):
                        _CACHE[key] = cached
                        return deepcopy(cached[1])
                    if completed_scope:
                        waiting = _IN_FLIGHT.get(key)
                        if waiting is None:
                            owner = _IN_FLIGHT[key] = Future()
            if waiting is None:
                targets = _read_report_targets(
                    cur,
                    selection_id=selection_id,
                    join_round=join_round,
                    join_args=join_args,
                    outcome=outcome,
                    operation_key=batch["action_key"],
                )
        # 聚合只用已读出的快照数据，等待中的请求也先归还数据库连接。
        if waiting is not None:
            return deepcopy(waiting.result())
        report = aggregate_report(targets, batch=batch, scope=scope, projection=projection)
        if reusable:
            expires_at = None if report["phase"] == "completed" else time.monotonic() + _CACHE_SECONDS
            stored = deepcopy(report)
            with _CACHE_LOCK:
                _CACHE.pop(key, None)
                _CACHE[key] = (expires_at, stored)
                if len(_CACHE) > _CACHE_SIZE:
                    _CACHE.pop(next(iter(_CACHE)))
            if owner is not None:
                owner.set_result(stored)
        return report
    except BaseException as exc:
        if owner is not None:
            owner.set_exception(exc)
        raise
    finally:
        if owner is not None:
            with _CACHE_LOCK:
                _IN_FLIGHT.pop(key)


def get_task_report(batch_id: int, *, round_id: int | None = None) -> dict:
    """六种已支持批量任务共用执行报告，套餐任务追加证据统计。"""
    return _get_task_report(batch_id, round_id=round_id)


def get_plan_report(batch_id: int, *, round_id: int | None = None) -> dict:
    """保留套餐专用调用的操作校验，不把其他报告伪装为套餐报告。"""
    return _get_task_report(batch_id, round_id=round_id, required_operation="plan_check")
