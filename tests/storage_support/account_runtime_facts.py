"""账号流程测试的固定执行围栏、依赖和身份事实。"""
from core.storage import records
from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


def replace_execution(run_id, execution_id):
    require_isolated()
    with operations._connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE {operations._table('operation_runs')} SET execution_id=%s WHERE id=%s",
            (execution_id, run_id),
        )


def force_account_identity(email, account_id):
    require_isolated()
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE {records._qualified(records.ACCOUNTS)} SET id=%s WHERE email=%s", (account_id, email),
        )
