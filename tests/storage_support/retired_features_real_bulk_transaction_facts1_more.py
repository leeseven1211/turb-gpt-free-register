"""固定 SQL 场景，只回传已加载的观测值。"""

from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.retired_features import apply_retirement
from core.storage.operations import bulk_mutations as commands
from tests.storage_support.isolation import require_isolated


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_facts_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        apply_retirement(conn)


def three_bulk_producer_payload_hashes_allow_original_idempotency_reuse_facts_2():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        apply_retirement(conn)


def three_bulk_producer_payload_hashes_allow_original_idempotency_reuse_facts_3(operation, original, parameters):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        commands.create_command(
            operation=operation,
            request_key_hash=operation,
            payload_hash="old-hash",
            input_targets=original,
            targets=original,
            parameters=parameters,
            chunk_size=10,
            duplicate_count=0,
            conn=conn,
        )


def foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_facts_4():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        apply_retirement(conn)
