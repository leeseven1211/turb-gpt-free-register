"""注册重试后处理的集合事务；不调用执行器或第三方服务。"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
import json
from typing import Mapping
import uuid

from psycopg.rows import dict_row
from psycopg.pq import TransactionStatus
from psycopg.errors import SerializationFailure

from core.storage.orm.array_predicates import array_member
from core.operations import run_log, task_gateway
from core.storage import records, registration
from core.storage.accounts import stage_claims
from core.storage.operations import common, schema
from core.storage.operations import projection_orm as orm
from core.storage.registration import orm_facts as fact_orm
from core.storage.orm.operation_entities import OperationTask as Task


@dataclass(frozen=True)
class RetryFollowup:
    source: dict
    account: dict
    action: str
    config_snapshot: dict
    data: dict
    config_allowlist: tuple[str, ...]
    trigger: str | None = None
    root: dict | None = None
    attempt: dict | None = None


@dataclass(frozen=True)
class PreparedFollowups:
    rows: list[dict]
    replies: dict[int, dict]
    references: list[dict]
    repairs: list[dict]


_ACTIONS = {
    "plan_check": ("plan_check", "native_operations", "registration_retry_plan_check"),
    "codex": ("codex_retry", "native_operations", "registration_job_retry"),
    "twofa": ("account_setup_retry", "webui_runtime", "registration_job_retry"),
}
_TERMINAL = frozenset({
    "success", "failed", "partial_success", "stopped", "cancelled", "interrupted",
    "request_unknown", "manual_reconcile",
})
_FAMILY_EXCLUSIVE = ("queued", "running", "cancelling", "settling")
_SETUP_REUSABLE = frozenset({"queued", "running", "cancelling", "settling", "waiting"})
_CHUNK_SIZE = 500


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _chunks(rows: list[dict]):
    for offset in range(0, len(rows), _CHUNK_SIZE):
        yield rows[offset:offset + _CHUNK_SIZE]


def _error(message: str, *, busy: bool = False, status: int = 409) -> dict:
    return {"accepted": False, "reused": False, "busy": busy, "error": message, "status": status}


def _email(value) -> str:
    return str(value or "").strip().casefold()


from core.storage.registration.retry_followup_queries import (
    _parents,
    _source_facts,
    _read,
)


def resolve_followup_context_task_ids(conn, specs: list[RetryFollowup]) -> list[int]:
    """只读解析注册来源父 Task 和既有配置任务的实际父 Task。"""
    if not specs:
        return []
    with conn.cursor(row_factory=dict_row) as cur:
        parents = _parents(cur, [int(spec.source["id"]) for spec in specs if spec.action != "plan_check"])
        setup_sources = [f"registration-account-setup:{spec.source['id']}" for spec in specs if spec.action == "twofa"]
        references = orm.rows(cur, Task, Task.source_system == 'webui_runtime', array_member(Task.source_id, setup_sources),
                              Task.parent_task_id.is_not(None), fields=[Task.parent_task_id])
        return sorted({int(parent['id']) for parent in parents.values()}
                      | {int(row['parent_task_id']) for row in references})


def _caller_transaction(conn) -> None:
    if conn.autocommit:
        raise ValueError("注册后处理集合需要调用方事务连接")
    if conn.info.transaction_status == TransactionStatus.IDLE:
        conn.execute("BEGIN")


def prelock_followup_sources(conn, specs: list[RetryFollowup]) -> None:
    """跨来源波次在全局账号锁之前，按原顺序集合锁定 Attempt 和 Job。"""
    if specs:
        _caller_transaction(conn)
        with conn.cursor(row_factory=dict_row) as cur:
            _source_facts(cur, specs)


def _receipt(row: Mapping, *, reused: bool) -> dict:
    return {"accepted": True, "reused": reused, "busy": False,
        "task_id": int(row["task_id"]), "run_id": int(row["run_id"]),
        "account_id": int(row["account_id"]), "email": str(row["email"]),
        "state": str(row.get("state") or "queued"), "status": 200,
        **({"log_file": row["log_file"]} if row.get("log_file") else {})}


def admit(specifications: list[RetryFollowup], *, conn=None) -> dict[int, dict]:
    """一次事务受理已冻结的后处理计划，回执按原注册 Job ID 索引。"""
    specs = list(specifications)
    if not specs:
        return {}
    if any(spec.action not in _ACTIONS for spec in specs):
        raise ValueError("不支持的注册后处理动作")
    if conn is None:
        records.init()
        schema.init_operation_schema()
        if any(spec.source.get("attempt_id") or (spec.root or {}).get("attempt_id") or spec.attempt
               for spec in specs):
            registration.init()
    with (common._connect() if conn is None else nullcontext(conn)) as selected:
        if conn is not None:
            _caller_transaction(selected)
        with selected.transaction(), selected.cursor(row_factory=dict_row) as cur:
            prepared = _prepare(cur, specs)
            output, winners, reserved = dict(prepared.replies), [], {}
            for row in prepared.rows:
                key = row["account_id"]
                if key in reserved:
                    output[row["source_job_id"]] = {
                        **_error("账号已有其它操作正在执行，本次缺项尚未入队，可稍后重跑", busy=True),
                        "_reserved_source_job_id": reserved[key],
                    }
                else:
                    winners.append(row)
                    reserved[key] = row["source_job_id"]
            output.update(_commit(cur, prepared, winners))
            for reply in output.values():
                winner = output.get(reply.pop("_reserved_source_job_id", None))
                if winner and winner.get("accepted"):
                    reply.update(task_id=winner["task_id"], run_id=winner["run_id"])
            return output


def prepare_followups(
    conn, specifications: list[RetryFollowup], *, locked_parent_contexts: dict[int, int] | None = None,
) -> PreparedFollowups:
    """完整验证所有候选，保留调用方事务中的锁，不预占账号、不写业务状态。"""
    specs = list(specifications)
    if any(spec.action not in _ACTIONS for spec in specs):
        raise ValueError("不支持的注册后处理动作")
    if not specs:
        return PreparedFollowups([], {}, [], [])
    _caller_transaction(conn)
    with conn.cursor(row_factory=dict_row) as cur:
        return _prepare(cur, specs, locked_parent_contexts=locked_parent_contexts)


def commit_followups(
    conn, prepared: PreparedFollowups, *, winner_source_ids: list[int],
) -> dict[int, dict]:
    """集合写入全来源资格审查后选出的赢家，复用修复与回执同事务落库。"""
    _caller_transaction(conn)
    selected = set(winner_source_ids)
    rows = [dict(row) for row in prepared.rows if row["source_job_id"] in selected]
    with conn.transaction(), conn.cursor(row_factory=dict_row) as cur:
        return _commit(cur, prepared, rows)


from core.storage.registration.retry_followup_candidates import (
    _prepare,
)


from core.storage.registration.retry_followup_commands import (
    _commit,
    _claim_plans,
    _insert,
)
