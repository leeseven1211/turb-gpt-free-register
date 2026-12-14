"""优惠投影的固定独立读取与有限测试事务。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.accounts import promotion_offers
from core.storage.email.collections import insert_many
from tests.storage_support.isolation import require_isolated


def _offer_snapshot(connection, account_id):
    table = records.postgres_store.qualified("account_promotion_offers")
    with connection.cursor() as cursor:
        cursor.execute("SELECT to_regclass(%s) AS relation", (table,))
        relation = cursor.fetchone()["relation"]
        if relation is None:
            return relation, []
        cursor.execute(
            f"SELECT *, xmin::text AS row_version FROM {table} "
            "WHERE account_id = %s ORDER BY country, offer_key",
            (account_id,),
        )
        return relation, cursor.fetchall()


def offer_snapshot(account_id):
    require_isolated()
    with records._connect() as connection:
        return _offer_snapshot(connection, account_id)


def rebuild_offers(account_id=None):
    require_isolated()
    with records._connect() as connection, connection.cursor() as cursor:
        if account_id is not None:
            cursor.execute(
                f"DELETE FROM {records.postgres_store.qualified('account_promotion_offers')} "
                "WHERE account_id = %s", (account_id,),
            )
        promotion_offers.ensure_schema(connection)


class _PromotionTransaction:
    def __init__(self, connection):
        self._connection = connection

    def offer_snapshot(self, account_id):
        return _offer_snapshot(self._connection, account_id)

    def insert_accounts(self, payloads):
        return insert_many(self._connection, records.ACCOUNTS, payloads)

    def create_account(self, payload):
        return records.insert_row(records.ACCOUNTS, payload, conn=self._connection)

    def update_account_if_version(self, account_id, changes, version):
        return records.patch_row_if_version(
            records.ACCOUNTS, account_id, changes, version, conn=self._connection,
        )

    def minimize_float_precision(self):
        with self._connection.cursor() as cursor:
            cursor.execute("SET LOCAL extra_float_digits = 0")


@contextmanager
def transaction():
    require_isolated()
    with records.transaction() as connection:
        yield _PromotionTransaction(connection)
