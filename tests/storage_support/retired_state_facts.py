"""退役场景的有限表身份与独立观测，不接受 SQL。"""

from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_KEPT = {
    name: name
    for name in (
        "operation_runs",
        "operation_diagnostic_revisions",
        "operation_diagnostic_manifests",
        "operation_settlement_receipts",
        "operation_settlement_cleanup",
        "operation_events",
        "account_operation_leases",
        "operation_resources",
        "operation_batches",
        "operation_selections",
        "operation_batch_controls",
        "operation_batch_rounds",
        "operation_selection_targets",
        "operation_batch_target_rounds",
        "operation_batch_control_commands",
        "operation_batch_run_links",
        "operation_projection_outbox",
        "operation_task_dependencies",
        "account_action_tasks",
        "account_action_batches",
        "account_action_events",
        "proxy_leases",
        "browser_traffic_summaries",
    )
}


def kept_rows(kind, *, identities=False):
    schema = require_isolated()
    table = _KEPT[kind]
    columns = "id" if identities else "*"
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(f'SELECT {columns} FROM "{schema}".{postgres.quote_identifier(table)}')
        return cursor.fetchall()


def create_operation_schema(schema):
    current = require_isolated()
    from tools.test_isolated import _validate_schema

    _validate_schema(schema)
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{current}"')
        cursor.execute(f"CREATE SCHEMA {postgres.quote_identifier(schema)}")


def move_operation_tables(schema):
    current = require_isolated()
    from tools.test_isolated import _validate_schema

    _validate_schema(schema)
    permits = {"operation_execution_permits", "operation_execution_permit_scopes", "operation_execution_requests"}
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{current}"')
        cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=%s", (current,))
        names = [row["table_name"] for row in cursor.fetchall()]
    for name in names:
        if (name.startswith("operation_") and name not in permits) or name in {
            "account_operation_leases",
            "extract_link_provider_jobs",
            "extract_link_payment_orders",
        }:
            with postgres.connect() as connection, connection.cursor() as cursor:
                cursor.execute(f'SET LOCAL search_path TO "{current}"')
                cursor.execute(f"ALTER TABLE {postgres.qualified(name)} SET SCHEMA {postgres.quote_identifier(schema)}")


def separate_operation_identities(schema):
    current = require_isolated()
    from tools.test_isolated import _validate_schema

    _validate_schema(schema)
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{current}"')
        cursor.execute(f"SELECT id FROM {postgres.quote_identifier(schema)}.operation_tasks")
        return cursor.fetchall()


def archive_pending():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT path,attempts,last_error_code FROM {postgres.qualified('retired_feature_archive_cleanup')} ORDER BY path"
        )
        return cursor.fetchall()


def clear_archive_pending():
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"DELETE FROM {postgres.qualified('retired_feature_archive_cleanup')}")


def clear_archive_identities():
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"DELETE FROM {postgres.qualified('retired_feature_archive_identities')}")


def insert_archive_path(path):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"INSERT INTO {postgres.qualified('retired_feature_archive_cleanup')}(path) VALUES (%s)", (path,)
        )


def archive_identities():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT * FROM {postgres.qualified('retired_feature_archive_identities')}")
        return cursor.fetchall()
