"""真实锁竞争的有限会话作用域，不向测试暴露连接。"""

from contextlib import contextmanager

from sqlalchemy import select

from core.storage import postgres, records
from core.storage.orm.device_snapshots import DeviceSnapshot
from core.storage.orm.session import orm_session
from tests.storage_support.isolation import require_isolated


@contextmanager
def wait_relation_owner():
    require_isolated()
    table = postgres.qualified("test_private_wait_relation")
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"CREATE TABLE {table} (id integer PRIMARY KEY)")
        cursor.execute(f"INSERT INTO {table} VALUES (1)")
    with postgres.connect() as blocker, blocker.cursor() as cursor:
        cursor.execute(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE")
        yield


@contextmanager
def snapshot_account_owner(identity):
    require_isolated()
    with postgres.connect() as owner, owner.cursor() as cursor:
        cursor.execute(
            f"SELECT id FROM {postgres.qualified('registered_accounts')} WHERE id=%s FOR UPDATE",
            (identity,),
        )
        yield


def create_snapshot_tenant(schema):
    require_isolated()
    from tools.test_isolated import _validate_schema

    _validate_schema(schema)
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"CREATE SCHEMA {postgres.quote_identifier(schema)}")
        cursor.execute(
            f"CREATE TABLE {postgres.quote_identifier(schema)}.account_device_snapshots "
            f"(LIKE {postgres.qualified('account_device_snapshots')} INCLUDING DEFAULTS)"
        )


def mapped_snapshot_identities():
    require_isolated()
    with postgres.connect() as connection, orm_session(connection) as session:
        return [entity.account_id for entity in session.scalars(select(DeviceSnapshot))]


@contextmanager
def cancelled_email_index_writer(identity):
    require_isolated()
    with records._connect() as writer, writer.cursor() as cursor:
        cursor.execute(
            f"UPDATE {records._qualified(records.ACCOUNTS)} SET updated_at = 'held' WHERE id = %s",
            (identity,),
        )
        yield
        writer.rollback()


def build_blocked_email_index():
    require_isolated()
    name = "idx_registered_accounts_normalized_email"
    expression = "LOWER(BTRIM(COALESCE(email, '')))"
    with postgres.connect(autocommit=True, options="-c statement_timeout=1000") as builder:
        builder.execute(
            f"CREATE INDEX CONCURRENTLY {postgres.quote_identifier(name)} "
            f"ON {records._qualified(records.ACCOUNTS)} ({expression})"
        )


def wrong_email_index_cases():
    return ("lower_only", "plain", "hash", "partial", "include", "descending", "pattern", "collated", "wrong_table")


def create_wrong_email_index(case):
    require_isolated()
    name = "idx_registered_accounts_normalized_email"
    expression = "LOWER(BTRIM(COALESCE(email, '')))"
    accounts = records._qualified(records.ACCOUNTS)
    definitions = {
        "lower_only": f"ON {accounts} (LOWER(email))",
        "plain": f"ON {accounts} (email)",
        "hash": f"ON {accounts} USING hash ({expression})",
        "partial": f"ON {accounts} ({expression}) WHERE email <> ''",
        "include": f"ON {accounts} ({expression}) INCLUDE (id)",
        "descending": f"ON {accounts} ({expression} DESC)",
        "pattern": f"ON {accounts} ({expression} text_pattern_ops)",
        "collated": f'ON {accounts} ({expression} COLLATE "C")',
        "wrong_table": f"ON {records._qualified(records.CODEX_CREDENTIALS)} ({expression})",
    }
    with records._connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"CREATE INDEX {postgres.quote_identifier(name)} {definitions[case]}")
