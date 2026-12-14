"""C2A 巡检修复进度，复用同库中的账号、任务和调度事实。"""
from __future__ import annotations

from contextlib import contextmanager

from psycopg.rows import dict_row
from sqlalchemy import BigInteger, any_, bindparam, column, exists, func, literal, or_, select
from sqlalchemy.dialects.postgresql import JSONB, insert

from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import C2aRepair
from core.storage.orm.domain_commands import all_rows, columns, equal
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run
from core.storage.orm.record_entities import AccountIdentity as Account

from core.storage import postgres, records
from core.storage.operations import common as operation
from core.storage.operations import schema as operation_schema

_TABLE = "c2a_monitor_repairs"
ACTIVE_STAGES = ("refresh_pending", "refresh_wait", "refresh_retry", "sync_wait")
_FIELDS = (
    "stage", "email", "source_generation", "refresh_key", "refresh_workers",
    "selection_id", "batch_id", "round_id", "refresh_task_id", "refresh_run_id",
    "next_attempt_at", "last_code", "attempt_count", "targets",
    "refresh_failure_count", "refresh_observed_run_id",
)
_TARGET_FIELDS = ("state", "key", "task_id", "run_id", "observed_run_id", "next_attempt_at", "last_code", "token_generation")


def init() -> bool:
    """由执行进程初始化。状态查询直接读取已迁移的表。"""
    postgres.ensure_schema()
    table = postgres.qualified(_TABLE)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{table}:init",))
        cur.execute(f"""CREATE TABLE IF NOT EXISTS {table} (
            backend TEXT NOT NULL,
            account_id BIGINT NOT NULL,
            data JSONB NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (backend, account_id)
        )""")
    return True


@contextmanager
def scan_lock(backend: str):
    """同一目标每次只推进一轮，事务间的提交意图仍留在表中。"""
    key = f"{postgres.qualified(_TABLE)}:{backend}"
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_lock(hashtextextended(%s,0))", (key,))
        acquired = bool(cur.fetchone()[0])
        conn.commit()
        try:
            yield acquired
        finally:
            if acquired:
                cur.execute("SELECT pg_advisory_unlock(hashtextextended(%s,0))", (key,))


def list_repairs(backend: str) -> list[dict]:
    with postgres.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        return [dict(data, account_id=account_id) for account_id, data in session.execute(
            select(C2aRepair.account_id, C2aRepair.data).where(C2aRepair.backend == backend).order_by(C2aRepair.account_id))]


def save_repairs(backend: str, rows) -> None:
    """整批写入阶段和受理引用。表中只保留指定字段及 AT 摘要。"""
    payload = {}
    for row in rows:
        data = {name: row[name] for name in _FIELDS if name in row}
        data["targets"] = {
            remote_id: {name: target[name] for name in _TARGET_FIELDS if name in target}
            for remote_id, target in (row.get("targets") or {}).items()
        }
        account_id = int(row["account_id"])
        payload[account_id] = {"account_id": account_id, "data": data}
    if not payload:
        return
    with postgres.connect() as conn, orm_session(conn) as session:
        rows = func.jsonb_to_recordset(bindparam("payload", list(payload.values()), type_=JSONB)).table_valued(
            column("account_id", BigInteger), column("data", JSONB),
        ).render_derived(name="row", with_types=True)
        statement = insert(C2aRepair).from_select(
            ("backend", "account_id", "data"), select(literal(backend), rows.c.account_id, rows.c.data),
        )
        session.execute(statement.on_conflict_do_update(
            index_elements=[C2aRepair.backend, C2aRepair.account_id],
            set_={"data": statement.excluded.data, "updated_at": func.now()},
        ))


def has_pending(backend: str) -> bool:
    with postgres.connect() as conn, orm_session(conn) as session:
        return bool(session.scalar(select(exists().where(
            C2aRepair.backend == backend, C2aRepair.data["stage"].astext.in_(ACTIVE_STAGES)))))


def status_facts(backend: str | None, task: str) -> tuple[dict, str | None]:
    """读调度时间和阶段计数，供 Web 查询。"""
    with postgres.connect() as conn, conn.cursor() as cur:
        from core.storage.orm.runtime_entities import AppCollection
        with orm_session(conn) as session:
            last_run = session.execute(select(AppCollection.payload[task]["last_run_at"].astext)
                .where(AppCollection.name == "scheduler_state")).first()
        counts = {}
        if backend:
            stage = C2aRepair.data["stage"].astext
            counts = dict((row["stage"], row["count"]) for row in all_rows(conn,
                select(stage.label("stage"), func.count().label("count")).where(
                    equal(C2aRepair.backend, backend)).group_by(stage)))
        return counts, last_run[0] if last_run else None


def account_material(account_ids, emails) -> list[dict]:
    """一次读取命中账号及 AT，避免解包会话、密码和其他业务字段。"""
    if not (account_ids or emails):
        return []
    fields = ("id", "email", "archived", "deactivated", "codex_status", "codex_credential_state")
    with postgres.connect(row_factory=dict_row) as conn:
        return all_rows(conn, select(*(getattr(Account, name) for name in fields),
            Account.data["account_status"].astext.label("account_status"), Account.data["access_token"].astext.label("access_token")).where(
            or_(Account.id == any_(list(account_ids)), func.lower(func.btrim(Account.email)) == any_(list(emails)))))


def upload_runs(task_ids) -> dict[int, dict]:
    """只读巡检拥有的上传任务，任务中心显式重跑仍沿用原任务 ID。"""
    if not task_ids:
        return {}
    statement = select(Task.id.label("task_id"), Task.account_id, Task.email_snapshot, Run.id, Run.status,
        Run.cancel_requested_at, Run.error_code, Run.progress_stage, Run.result_summary,
        Run.data["backend_identity"].astext.label("backend"), Run.data["remote_account_id"].astext.label("remote_id"),
        Run.data["monitor_managed"].label("monitor_managed")).join(Run, Run.id == Task.last_run_id).where(
            Task.id == any_(list(task_ids)), Task.task_type == "c2a_session_reimport")
    with operation._connect() as conn:
        return {row["task_id"]: row for row in all_rows(conn, statement, schema=operation._schema_name())}


def cancelled_refresh_runs(run_ids) -> set[int]:
    """批量读取精确执行的取消事实，避免公开失败投影掩盖用户取消。"""
    if not run_ids:
        return set()
    terminal = ("cancelled", "canceled", "stopped", "terminated")
    with operation._connect() as conn:
        return {row["id"] for row in all_rows(conn, select(Run.id).where(Run.id == any_(list(run_ids)), or_(
            Run.cancel_requested_at.is_not(None), Run.status.in_(terminal), Run.result_summary["requested_status"].astext.in_(terminal))), schema=operation._schema_name())}


@contextmanager
def upload_submission_transaction():
    """当前连接已绑定时使用保存点，受理失败可单独回滚。"""
    records.init()
    operation_schema.init_operation_schema()
    with operation._connect() as conn, conn.transaction():
        yield conn


def upload_submission_facts(conn, account_ids, source_ids, *, resource_family):
    """使用受理事务依次锁定账号、读取原请求的最新 Run 和活动 Run。"""
    with conn.cursor(row_factory=dict_row) as cur:
        account_rows = all_rows(conn, select(*columns(Account)).where(Account.id == any_(account_ids))
            .order_by(Account.id).with_for_update())
        accounts = {int(row["id"]): records.merge_row(records.ACCOUNTS, row) for row in account_rows}
        cur.execute(
            f"""SELECT t.source_id,t.id AS task_id,t.account_id,t.email_snapshot AS email,
                       r.id AS run_id,r.status
                FROM {operation._table('operation_tasks')} t
                JOIN LATERAL (SELECT id,status FROM {operation._table('operation_runs')}
                    WHERE task_id=t.id ORDER BY run_no DESC,id DESC LIMIT 1) r ON TRUE
                WHERE t.source_system='native_operations' AND t.source_id=ANY(%s)""",
            (source_ids,),
        )
        existing = {row["source_id"]: dict(row) for row in cur.fetchall()}
        active = {int(row["account_id"]): row for row in all_rows(conn, select(Run.id.label("run_id"), Run.task_id, Run.account_id, Run.status).where(
            Run.account_id == any_(account_ids), equal(Run.resource_family, resource_family), Run.status == any_(list(operation._ACTIVE_RUN_STATUSES)))
            .order_by(Run.account_id, Run.id), schema=operation._schema_name())}
    return accounts, existing, active
