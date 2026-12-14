"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from psycopg.rows import dict_row
from core.storage import postgres as pg
from core.storage import records
from core.storage.accounts import manual_import
from tests.storage_support.isolation import require_isolated


def imports_valid_material_into_public_account_and_encrypted_private_row_database_15():
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT account_id, normalized_email, encrypted_payload FROM {pg.qualified(manual_import.TABLE_NAME)}",
        )
        rows = cur.fetchall()
    return rows


def encryption_failure_rolls_back_all_accounts_and_private_materials_database_3():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {pg.qualified(manual_import.TABLE_NAME)}")
        observed_1 = cur.fetchone()[0]
    return observed_1


def two_reverse_order_import_transactions_both_commit_database_8():
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT lower(btrim(email)) AS email, count(*) AS count
            FROM {pg.qualified(records.ACCOUNTS.name)}
            GROUP BY lower(btrim(email))
            ORDER BY email
            """,
        )
        observed_1 = cur.fetchall()
    return observed_1


def corrupt_private_payload_returns_stable_error_database_3(account):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {pg.qualified(manual_import.TABLE_NAME)}
            SET encrypted_payload = %s
            WHERE account_id = %s
            """,
            (manual_import.encrypt_private_text("{}"), account["id"]),
        )
