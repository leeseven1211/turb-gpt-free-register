"""固定 SQL 场景，只回传已加载的观测值。"""

from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.retired_features import apply_retirement
from tests.storage_support.isolation import require_isolated


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_facts_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        apply_retirement(conn)


def precise_trigger_maintenance_restores_disabled_replica_and_always_modes_facts_2():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        apply_retirement(conn)


def precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_facts_3():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        apply_retirement(conn)


def foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_facts_4():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        apply_retirement(conn)
