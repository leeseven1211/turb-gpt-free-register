"""冻结批量任务退役的有限事务和故障注入。"""

from types import MethodType

from psycopg.rows import dict_row

from core.storage import postgres
from core.storage.operations import bulk_mutations
from core.storage.retired_features import apply_retirement, _Cleanup
from tests.storage_support.isolation import require_isolated

_INDEXES = {
    name: name
    for name in (
        "idx_operation_tasks_parent",
        "idx_operation_tasks_root",
        "idx_run_link_task",
        "idx_projection_task",
        "idx_bulk_mutation_commands_task",
    )
}


def create_kept_command(operation, expected_hash, targets, parameters):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection:
        return bulk_mutations.create_command(
            operation=operation,
            request_key_hash=operation,
            payload_hash=expected_hash,
            input_targets=targets,
            targets=targets,
            parameters=parameters,
            chunk_size=10,
            duplicate_count=0,
            conn=connection,
        )


def run_retirement():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection:
        apply_retirement(connection)


def trigger_mode(state):
    schema = require_isolated()
    instruction = {"D": "DISABLE", "R": "ENABLE REPLICA", "A": "ENABLE ALWAYS"}[state]
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(f"ALTER TABLE operation_selection_targets {instruction} TRIGGER bulk_frozen_target")


def remove_foreign_index(name):
    schema = require_isolated()
    index = _INDEXES[name]
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(f"DROP INDEX {postgres.quote_identifier(index)}")


class InjectedCleanupFailure:
    def __init__(self):
        self._original = _Cleanup.run

    def __get__(self, instance, _owner):
        return self if instance is None else MethodType(self, instance)

    def __call__(self, instance, sql, args=()):
        require_isolated()
        result = self._original(instance, sql, args)
        if sql.startswith("UPDATE ") and "SET source_target_round_id=NULL" in sql:
            raise RuntimeError("迁移精准维护注入失败")
        return result
