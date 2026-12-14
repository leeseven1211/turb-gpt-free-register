"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def database_failure_after_account_update_rolls_back_whole_transaction_database_17():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TRIGGER reject_recovery ON {pg.qualified('account_password_recoveries')}")
        cur.execute(f"DROP FUNCTION {pg.qualified('reject_recovery')}()")
