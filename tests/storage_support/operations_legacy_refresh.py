"""历史 Codex 人工重试的凭据事实与受限同事务工作单元。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.operations import store, bulk_submission
from tests.storage_support.isolation import require_isolated


def account_snapshots():
    require_isolated()
    return {row["id"]: row for row in records.list_rows(records.ACCOUNTS)}


def update_credential(filename, changes):
    require_isolated()
    return records.patch_rows_where_returning(records.CODEX_CREDENTIALS, changes=changes,
                                              where="filename=%s", params=(filename,))


def credentials_for_email(email):
    require_isolated()
    return records.list_rows(records.CODEX_CREDENTIALS, where="email=%s", params=(email,))


def credential_for_filename(filename):
    require_isolated()
    return records.list_rows(records.CODEX_CREDENTIALS, where="filename=%s", params=(filename,))[0]


def make_previous_unknown(task):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='attention_required',"
                    "result_summary='{\"outcome\":\"request_unknown\"}'::jsonb WHERE id=%s", (task["run"]["id"],))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='attention_required' WHERE id=%s", (task["id"],))


def task_source_id(task_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT source_id FROM {store._table('operation_tasks')} WHERE id=%s", (task_id,))
        return cur.fetchone()["source_id"]


def finish_retry_failed(task_id, run_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT source_id FROM {store._table('operation_tasks')} WHERE id=%s", (task_id,))
        key = cur.fetchone()["source_id"]
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s", (run_id,))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (task_id,))
        return key


def task_and_run_counts():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_tasks')}")
        tasks = cur.fetchone()["n"]
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')}")
        return tasks, cur.fetchone()["n"]


def create_active_family_states(statuses):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        for index, status in enumerate(statuses, 1):
            prior = store.create_runtime_task(task_type="plan_check", account_id=index,
                email=f"legacy-refresh-{index}@example.test", conn=conn)
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s", (status, prior["run"]["id"]))


def extend_refresh_accounts_to_501():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {records._qualified(records.ACCOUNTS)} (id,email,created_at,updated_at,data)
            SELECT n,'legacy-refresh-'||n||'@example.test',now()::text,now()::text,'{{}}'::jsonb
            FROM generate_series(32,501) n""")
        cur.execute(f"""INSERT INTO {records._qualified(records.CODEX_CREDENTIALS)}
            (filename,email,created_at,updated_at,data)
            SELECT 'codex-legacy-refresh-'||n||'-free.json','legacy-refresh-'||n||'@example.test',
                now()::text,now()::text,jsonb_build_object('content',
                    jsonb_build_object('access_token','isolated','refresh_token','isolated-refresh'))
            FROM generate_series(32,501)n""")


def account_lock_nowait(account_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {records._qualified(records.ACCOUNTS)} WHERE id=%s FOR UPDATE NOWAIT", (account_id,))
        return cur.fetchone()["id"]


class LegacyRefreshFacts:
    def __init__(self, connection):
        self.__connection = connection

    def prepare(self, tasks, accounts, **kwargs):
        from core.operations import task_center_legacy_codex_refresh as legacy
        return legacy.prepare_legacy(self.__connection, tasks, accounts, **kwargs)

    def create_selected_specs(self, chosen):
        return bulk_submission.create_specs(chosen, conn=self.__connection)

    def project_prepared(self, chosen, created):
        from core.operations import task_center_legacy_codex_refresh as legacy
        return legacy.project_prepared(self.__connection, chosen, created)

    def resolve_account_ids(self, tasks):
        from core.operations import task_center_legacy_codex_refresh as legacy
        return legacy.resolve_account_ids(self.__connection, tasks)

    def run_count(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')}")
            return cur.fetchone()["n"]

    def account_active_run(self, account_id):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT codex_active_run_id FROM {records._qualified(records.ACCOUNTS)} WHERE id=%s", (account_id,))
            return cur.fetchone()["codex_active_run_id"]

    def deactivate_second_account(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"UPDATE {records._qualified(records.ACCOUNTS)} "
                        "SET data=data || '{\"account_status\":\"deactivated\",\"account_status_reason\":\"same-connection\"}'::jsonb WHERE id=2")

    def second_credential_status(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT oauth_account_status FROM {records._qualified(records.CODEX_CREDENTIALS)} "
                        "WHERE filename='codex-legacy-refresh-2-free.json'")
            return cur.fetchone()["oauth_account_status"]

    def transfer_first_credential_to_second_account(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"UPDATE {records._qualified(records.CODEX_CREDENTIALS)} SET email='legacy-refresh-2@example.test',"
                        "data=data || '{\"content\":{\"email\":\"legacy-refresh-2@example.test\",\"access_token\":\"isolated\","
                        "\"refresh_token\":\"isolated-refresh\"}}'::jsonb WHERE filename='codex-legacy-refresh-1-free.json'")

    def close(self):
        self.__connection = None


@contextmanager
def refresh_scope():
    require_isolated()
    with records.transaction() as conn:
        facts = LegacyRefreshFacts(conn)
        try:
            yield facts
        finally:
            facts.close()
