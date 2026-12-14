"""任务中心历史来源的重试读写与阶段账号投影。"""
from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.storage import records
from core.storage.accounts import stage_claims
from core.storage.operations import legacy_task_store
from sqlalchemy import BigInteger, bindparam, column, func, select, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm import legacy_task_entities as legacy_orm
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.operation_commands import rows
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import row_session, trusted_clause

_CHUNK_SIZE = 500


def read_sources(conn, selected):
    if not selected:
        return {}
    selected_rows = legacy_orm.read(conn, legacy_orm.LegacyTask, array_member(legacy_orm.LegacyTask.id, sorted(set(selected.values()))))
    sources = {int(row["id"]): legacy_task_store._decode_row(row) for row in selected_rows}
    return {task_id: sources.get(source_id) for task_id, source_id in selected.items()}


def active_runs_by_resource(conn, account_ids: list[int]) -> dict[tuple[int, str], dict]:
    selected = rows(conn, select(Run.account_id, Run.resource_family, Run.task_id, Run.id.label("run_id"), Run.status).where(
        array_member(Run.account_id, account_ids), Run.status.in_(("queued", "running", "cancelling", "settling")),
    ).order_by(Run.id.desc()))
    active = {}
    for row in selected:
        active.setdefault((row["account_id"], row["resource_family"]), row)
    return active


def available_stage_accounts(conn, stage: str, account_ids: list[int]) -> set[int]:
    guard, params = stage_claims.stage_claim_guard(stage, require_alive=stage == "live_check")
    account = record_model(records.ACCOUNTS)
    with row_session(conn) as session:
        return set(session.scalars(select(account.id).where(array_member(account.id, account_ids), trusted_clause(guard, params))))


def queue_stage(conn, stage: str, candidates) -> set[int]:
    guard, params = stage_claims.stage_claim_guard(stage, require_alive=stage == "live_check")
    at, rows = records._now(), []
    for spec in candidates:
        changes = {f"{stage}_trigger": spec["trigger"], f"{stage}_queued_at": at,
            f"{stage}_started_at": None, f"{stage}_error": None}
        if stage == "plan_check":
            changes.update(plan_check_deadline_at=None, plan_check_completed_at=None)
        elif stage == "live_check":
            changes.update(live_check_ok=False, live_checked_at=None, live_check_http_status=None)
        rows.append({"account_id": spec["account_id"], "patch": changes})
    allowed = set()
    account = record_model(records.ACCOUNTS)
    with row_session(conn) as session:
        for offset in range(0, len(rows), _CHUNK_SIZE):
            item = func.jsonb_to_recordset(bindparam("stage_rows", rows[offset:offset + _CHUNK_SIZE], type_=JSONB)).table_valued(
                column("account_id", BigInteger), column("patch", JSONB),
            ).render_derived(name="item", with_types=True)
            statement = update(account).values({
                f"{stage}_status": "queued", "updated_at": at, "data": account.data.op("||")(item.c.patch),
            }).where(account.id == item.c.account_id, trusted_clause(guard, params)).returning(account.id)
            allowed.update(session.scalars(statement, execution_options={"synchronize_session": False}))
    return allowed


def run_log_paths(conn, run_ids: list[int]) -> list[dict]:
    return rows(conn, select(Run.id, Run.task_id, Run.log_file).where(array_member(Run.id, run_ids)))
