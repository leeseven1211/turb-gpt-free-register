"""批量目标预检与同事务账号投影。"""
from __future__ import annotations

from core.storage import records
from core.storage.operations import store
from core.storage.registration import operation_sources


def _read_account_projection(cur, ids: list[int], account_table: str) -> dict[int, dict]:
    cur.execute(f"""SELECT id,email,email_invalid,codex_status,codex_credential_state,
        data->>'account_status' AS account_status,
        CASE WHEN account_has_access_token THEN 'present' ELSE '' END AS access_token
        FROM {account_table} WHERE id=ANY(%s)""", (ids,))
    return {int(row["id"]): dict(row) for row in cur.fetchall()}


def plan_check_facts(conn, ids: list[int], *, account_table, run_table, job_table,
                     active_statuses, registration_types, registration_statuses):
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
