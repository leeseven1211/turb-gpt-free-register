"""批量目标预检与同事务账号投影。"""
from __future__ import annotations

from datetime import datetime, timezone

from core.bulk_operations import preflight_policy as policy
from core.storage import records
from core.storage.operations import store
from core.storage.registration import operation_sources


def _read_account_projection(cur, ids: list[int], account_table: str) -> dict[int, dict]:
    cur.execute(f"""SELECT id,email,email_invalid,codex_status,codex_credential_state,
        data->>'account_status' AS account_status,
        CASE WHEN account_has_access_token THEN 'present' ELSE '' END AS access_token
        FROM {account_table} WHERE id=ANY(%s)""", (ids,))
    return {int(row["id"]): dict(row) for row in cur.fetchall()}


def plan_check_facts(conn, ids: list[int]):
    account_table = records._qualified(records.ACCOUNTS)
    run_table = store._table("operation_runs")
    job_table = records._qualified(records.JOBS)
    active_statuses = store._ACTIVE_RUN_STATUSES
    registration_types = policy.REGISTRATION_TYPES
    registration_statuses = policy.REGISTRATION_STATUSES
    with conn.cursor() as cur:
        accounts = _read_account_projection(cur, ids, account_table)
        cur.execute(f"SELECT id,account_id FROM {run_table} WHERE account_id=ANY(%s) AND status=ANY(%s) ORDER BY id",
                    (ids, list(active_statuses)))
        active = {}
        for row in cur.fetchall():
            active.setdefault(int(row["account_id"]), int(row["id"]))
        emails = [str(row.get("email") or "").strip().lower() for row in accounts.values() if row.get("email")]
        jobs = operation_sources.target_registrations(
            cur, ids, emails, job_table=job_table, registration_types=registration_types,
            registration_statuses=registration_statuses)
    return accounts, active, jobs


def execution_facts(conn, account_ids: list[int], *, narrow_accounts: bool, ordered_runs: bool):
    if narrow_accounts:
        # 只读资格无需解压账号会话、历史结果或凭据。
        with conn.cursor() as cur:
            accounts = _read_account_projection(cur, account_ids, records._qualified(records.ACCOUNTS))
    else:
        accounts = {int(row["id"]): row for row in records.list_rows(
            records.ACCOUNTS, where="id=ANY(%s)", params=(account_ids,), conn=conn)}
    active = {}
    with conn.cursor() as cur:
        order = " ORDER BY id" if ordered_runs else ""
        cur.execute(f"SELECT id,task_id,account_id,resource_family FROM {store._table('operation_runs')} WHERE account_id=ANY(%s) AND status=ANY(%s){order}",
                    (account_ids, list(store._ACTIVE_RUN_STATUSES)))
        for row in cur.fetchall():
            active.setdefault(int(row["account_id"]), dict(row))
    emails = [str(row.get("email") or "").strip().lower() for row in accounts.values() if row.get("email")]
    with conn.cursor() as cur:
        jobs = operation_sources.active_target_registrations(cur, account_ids, emails)
    return accounts, active, jobs


def sql_result_cases(facts, rules):
    return tuple("CASE " + " ".join(f"WHEN {facts[name]} THEN '{rule[index]}'"
                 for rule in rules for name in (rule[0],)) + f" ELSE {default} END"
                 for index, default in ((1, "'ready'"), (2, "NULL::text")))


def prepare_plan_check(targets, *, settings, conn):
    """旧分页回调的数据库资格材料，供显式回退和领域适配器共用。"""
    def identity(target):
        return int(target.get("account_id") or target.get("entity_id") or target.get("target_id") or 0)

    ids = sorted({identity(target) for target in targets if identity(target) > 0})
    accounts, active, jobs = plan_check_facts(conn, ids)
    busy_accounts = {int(row.get("account_id") or 0) for row in jobs}
    busy_emails = {str(row.get("email") or "").strip().lower() for row in jobs}
    result = []
    for target in targets:
        account_id = identity(target)
        account = accounts.get(account_id)
        busy = account_id in busy_accounts or str((account or {}).get("email") or "").strip().lower() in busy_emails
        result.append({"target": dict(target), "account": account,
                       **policy.plan_check_result(account, blocker_run_id=active.get(account_id), registration_busy=busy, settings=settings)})
    return result


def plan_check_receipts(targets, **kwargs):
    checked_at = datetime.now(timezone.utc).isoformat()
    return [{"target_id": item["target"].get("id") or item["target"].get("target_id"),
             "status": item["disposition"], "reason_code": item["reason_code"],
             "blocker_run_id": item["blocker_run_id"], "checked_at": checked_at}
            for item in prepare_plan_check(targets, **kwargs)]
