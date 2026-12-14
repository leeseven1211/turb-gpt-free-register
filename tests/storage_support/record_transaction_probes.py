"""行表旧 schema、保存点和跨表事务的固定探针。"""

from contextlib import contextmanager

from core.storage import records
from core.storage.accounts import promotion_offers
from tests.storage_support.isolation import require_isolated


class VersionOwner:
    def __init__(self, connection):
        self._connection = connection

    def publish_version(self):
        self._connection.commit()


@contextmanager
def schema_version_owner(schema):
    require_isolated(schema)
    with records._connect() as connection, connection.cursor() as cursor:
        records.advisory_xact_lock(connection, f"record-store-schema:{schema}")
        cursor.execute(
            f"INSERT INTO {records.postgres_store.qualified(records._SCHEMA_MIGRATIONS)} (version) VALUES (%s)",
            (records._SCHEMA_VERSION,),
        )
        yield VersionOwner(connection)


class SchemaLockSignal:
    def __init__(self, reached):
        self._reached = reached
        self._original = records.advisory_xact_lock

    def __call__(self, connection, key):
        require_isolated()
        self._reached.set()
        return self._original(connection, key)


class RejectPromotionBackfill:
    def __init__(self):
        self._original = promotion_offers._create_sync_trigger

    def __call__(self, cursor, account_table, offer_table, project):
        require_isolated()
        self._original(cursor, account_table, offer_table, project)
        cursor.execute(f"ALTER TABLE {offer_table} ADD CHECK (account_id < 0)")


@contextmanager
def account_patch_transaction(identity, *, id_only):
    require_isolated()
    with records.transaction() as connection:
        rows = records.patch_rows_where_returning(
            records.ACCOUNTS,
            changes={"plan_check_status": "queued", "note": "new-note"},
            where="id = %s",
            params=(identity,),
            conn=connection,
            id_only=id_only,
        )
        status = records.get_row(records.ACCOUNTS, identity, conn=connection)["plan_check_status"]
        yield rows, status


def commit_account_and_pool():
    require_isolated()
    with records.transaction() as connection:
        identity = records.insert_row(records.ACCOUNTS, {"email": "tx@example.test"}, conn=connection)
        records.insert_row(
            records.OUTLOOK_POOL,
            {"email": "tx@example.test", "status": "used", "registered_account_id": identity},
            conn=connection,
        )


@contextmanager
def rollback_account_and_pool():
    require_isolated()
    with records.transaction() as connection:
        records.insert_row(records.ACCOUNTS, {"email": "rollback@example.test"}, conn=connection)
        records.insert_row(records.OUTLOOK_POOL, {"email": "rollback@example.test"}, conn=connection)
        yield


def v6_projection_facts(identity, schema):
    require_isolated(schema)
    with records._connect() as connection, connection.cursor() as cursor:
        completed = records._migration_completed(connection, records._UI_QUERY_R3_SCHEMA_VERSION)
        cursor.execute(
            f"SELECT account_created_date::text, account_snapshot_presence FROM {records._qualified(records.ACCOUNTS)} "
            "WHERE id = %s",
            (identity,),
        )
        projection = tuple(cursor.fetchone().values())
        indexes = []
        for name in ("idx_registered_accounts_created_date_cover", "idx_registration_jobs_id_status_created"):
            cursor.execute("SELECT indexdef FROM pg_indexes WHERE schemaname = %s AND indexname = %s", (schema, name))
            indexes.append((name, cursor.fetchone()))
        return completed, projection, indexes
