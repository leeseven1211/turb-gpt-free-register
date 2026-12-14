"""注册派发预筛的独立 SQL 队列观测。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def permit_and_request_counts():
    require_isolated()
    with postgres.connect() as conn:
        return {table: conn.execute(f'SELECT count(*) FROM {postgres.qualified(table)}').fetchone()[0]
                for table in ('operation_execution_permits', 'operation_execution_requests')}


def corrupt_browser_attempt_root(attempt_id, root_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('registration_attempts')} SET source_root_job_id=%s WHERE id=%s",
                     (root_id + 100, attempt_id))


def account_rows():
    require_isolated()
    from core.storage import records
    return records.list_rows(records.ACCOUNTS)


def account_by_email(email):
    require_isolated()
    from core.storage import records
    return records.get_row_by(records.ACCOUNTS, 'email', email)


def delete_linked_account(account_id):
    require_isolated()
    from core.storage import records
    return records.delete_rows_where_returning(records.ACCOUNTS, where='id=%s', params=(account_id,))
