"""账号集合写入的语句计数与调用者事务夹具。"""
from contextlib import contextmanager

from core.storage import postgres, records
from core.storage.accounts import bulk_mutations
from tests.storage_support.isolation import require_isolated


def install_statement_counter():
    require_isolated()
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute(f"CREATE TABLE IF NOT EXISTS {postgres.qualified('mutation_statements')} (kind TEXT)")
        cursor.execute(
            f"CREATE OR REPLACE FUNCTION {postgres.qualified('count_account_mutation')}() RETURNS trigger "
            "LANGUAGE plpgsql AS $$ BEGIN INSERT INTO "
            f"{postgres.qualified('mutation_statements')} VALUES (TG_OP); RETURN NULL; END $$"
        )
        cursor.execute(
            f"CREATE OR REPLACE TRIGGER account_mutation AFTER UPDATE OR DELETE ON {postgres.qualified(records.ACCOUNTS.name)} "
            f"FOR EACH STATEMENT EXECUTE FUNCTION {postgres.qualified('count_account_mutation')}()"
        )
        cursor.execute(f"TRUNCATE {postgres.qualified('mutation_statements')}")


def reset_statement_counter():
    require_isolated()
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute(f"TRUNCATE {postgres.qualified('mutation_statements')}")


def statement_count(kind):
    require_isolated()
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT count(*) AS n FROM {postgres.qualified('mutation_statements')} WHERE kind=%s",
            (kind,),
        )
        return cursor.fetchone()["n"]


class _MutationTransaction:
    def __init__(self, connection):
        self._connection = connection

    def update_notes(self, account_ids, note):
        return bulk_mutations.update_note_many(account_ids, note, conn=self._connection)

    def archive_accounts(self, account_ids, archived):
        return bulk_mutations.archive_many(account_ids, archived, conn=self._connection)

    def set_email_invalid(self, account_ids, invalid):
        return bulk_mutations.set_email_invalid_many(account_ids, invalid=invalid, conn=self._connection)

    def account_snapshot(self, account_id):
        return records.get_row(records.ACCOUNTS, account_id, conn=self._connection)

    def outlook_snapshot(self, mailbox_id):
        return records.get_row(records.OUTLOOK_POOL, mailbox_id, conn=self._connection)


@contextmanager
def transaction():
    require_isolated()
    with records.transaction() as connection:
        yield _MutationTransaction(connection)
