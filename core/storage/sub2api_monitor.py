"""Sub2API 一轮巡检的集合快照和受理入口。"""
from __future__ import annotations

from collections import defaultdict
from contextlib import contextmanager
import json
from sqlalchemy import any_, func, or_, select
from core.storage.orm.domain_commands import all_rows, columns, equal
from core.storage.orm.domain_entities import Sub2apiRepair as Repair
from core.storage.orm.integration_entities import Sub2apiJob as Job
from core.storage.orm.record_entities import AccountIdentity as Account, MODELS, record_model
from core.storage.orm.operation_entities import OperationRun as Run

Credential = MODELS['codex_credentials']


from psycopg.rows import dict_row

from core.storage import postgres as pg, records, sub2api
from core.storage.operations import common
from core.storage.operations.diagnostic_reads import apply_read_state, diagnostic_validity_sql
from core.storage.operations.diagnostics import diagnostic_basis_sql
from core.storage.sub2api_monitor_admission import (
    _INTERACTIVE_ACTIVE,
    _update_jobs as _update_jobs,
    active_runs as active_runs,
    enqueue_due_many as enqueue_due_many,
    initialize as initialize,
    locked_accounts as locked_accounts,
    queue_sync_many as queue_sync_many,
    save_repairs as save_repairs,
    submission_transaction as submission_transaction,
)

def accounts(account_ids, emails):
    if not account_ids and not emails:
        return []
    with pg.connect(row_factory=dict_row) as conn:
        rows = all_rows(conn, select(*columns(Account)).where(or_(Account.id == any_(list(account_ids)),
            func.lower(Account.email) == any_(list(emails)))).order_by(Account.id))
        return [records.merge_row(records.ACCOUNTS, row) for row in rows]


@contextmanager
def repair_locks(backend, account_ids):
    """同一批会话锁保留旧的逐账号互斥语义，一条 SQL 尝试全部锁。"""
    keys = {int(value): pg.qualified("sub2api_monitor_repairs") + str(backend) + ":" + str(int(value))
            for value in sorted(set(account_ids))}
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT id,pg_try_advisory_lock(hashtextextended(key,0)) AS acquired "
                    "FROM jsonb_to_recordset(%s::jsonb) AS s(id bigint,key text) ORDER BY id",
                    (json.dumps([{"id": key, "key": value} for key, value in keys.items()]),))
        acquired = {row["id"] for row in cur.fetchall() if row["acquired"]}
        try:
            yield acquired
        finally:
            if acquired:
                cur.execute("SELECT pg_advisory_unlock(hashtextextended(key,0)) "
                            "FROM unnest(%s::text[]) AS key ORDER BY key",
                            ([keys[value] for value in sorted(acquired)],))


def snapshot(backend, account_ids):
    ids = sorted(set(account_ids))
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        states = {row["account_id"]: sub2api._repair_row(row) for row in all_rows(conn, select(*columns(Repair)).where(
            equal(Repair.backend, backend), Repair.account_id == any_(ids)))}
        credential_rows = all_rows(conn, select(*columns(Credential)).join(Account, func.lower(Credential.email) == func.lower(Account.email)).where(
            Account.id == any_(ids)).order_by(func.coalesce(Credential.mtime, Credential.updated_at).desc(), Credential.id.desc()))
        credentials = [records.merge_row(records.CODEX_CREDENTIALS, row) for row in credential_rows]
        active = {}
        for row in all_rows(conn, select(*columns(Run)).where(Run.account_id == any_(ids), Run.resource_family == "openai_interactive",
                Run.status == any_(list(_INTERACTIVE_ACTIVE))).order_by(Run.id.desc()), schema=common._schema_name()):
            active.setdefault(row["account_id"], row)
        jobs = [sub2api._public(row) for row in all_rows(conn, select(*columns(Job)).where(equal(Job.backend, backend),
            Job.account_id == any_(ids)).order_by(Job.id))]
        # 补传 job 重新入队后可能暂留上一轮错误，关联原因取当前 Run 终态。
        run_ids = {int(row["run_id"]) for row in (*states.values(), *jobs) if row.get("run_id")}
        # 仅在同一 SQL 快照核验原生子 Run，旧来源保留兼容报码。
        native_check = diagnostic_validity_sql(run_alias="r", sources=("", diagnostic_basis_sql(run_alias="r")))
        cur.execute(
            f"""SELECT r.*,t.task_type, CASE
                    WHEN r.source_system NOT IN ('registration_jobs','account_action_tasks') THEN {native_check}
                    ELSE jsonb_build_object('state','legacy') END AS diagnostic_check
                FROM {common._table('operation_runs')} r
                JOIN {common._table('operation_tasks')} t ON t.id=r.task_id WHERE r.id=ANY(%s)""",
            (sorted(run_ids),),
        )
        runs = {row["id"]: apply_read_state(dict(row)) for row in cur.fetchall()}
    return {"states": states, "credentials": credentials, "runs": runs, "active": active, "jobs": jobs}


def login_material(selected):
    """一次集合预取所有需 OTP 的本地收件资料；不领取地址或修改租约。"""
    from core.storage.email.local_inventory import TABLES

    emails = sorted({str(row.get("email") or "").strip().lower() for row in selected})
    pools, profiles, bindings, orders = defaultdict(dict), {}, set(), []
    sources = {str(row.get("email_source") or "").strip() for row in selected}
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        allocation = record_model(records.EMAIL_ADDRESS_ALLOCATIONS)
        bindings = {row["address_norm"] for row in all_rows(conn, select(allocation.address_norm).where(allocation.address_norm == any_(emails)))}
        for source in sorted(sources & set(TABLES)):
            spec = TABLES[source]
            model = record_model(spec)
            rows = all_rows(conn, select(*columns(model)).where(func.lower(model.email) == any_(emails)))
            pools[source] = {str(row["email"]).lower(): records.merge_row(spec, row) for row in rows}
        profile_ids = {int(row.get("local_inbox_profile_id") or row.get("inbox_profile_id") or 0)
                       for row in pools["email_butler"].values()}
        if profile_ids - {0}:
            profile = record_model(records.EMAIL_INBOX_PROFILES)
            profiles = {row["id"]: records.merge_row(records.EMAIL_INBOX_PROFILES, row) for row in all_rows(conn,
                select(*columns(profile)).where(profile.id == any_(list(profile_ids - {0}))))}
        if sources & {"mailcode", "xigua"}:
            from core.storage.email import provider_orders

            provider_orders.init()
            from core.storage.email.order_entities import MailProviderOrder as Order
            orders = all_rows(conn, select(*columns(Order)).where(func.lower(Order.email) == any_(emails),
                Order.provider == any_(list(sources & {"mailcode", "xigua"}))).order_by(Order.id.desc()))
    return {"pools": pools, "profiles": profiles, "bindings": bindings, "orders": orders}
