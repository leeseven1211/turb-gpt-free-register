"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from copy import deepcopy
from core.storage.operations import bulk_common as common, store
from tests.storage_support.isolation import require_isolated


def stored_facts_database_1():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        result = {}
        for name in ("operation_batch_controls", "operation_batch_rounds", "operation_selection_targets",
                     "operation_batch_target_rounds", "operation_batch_run_links", "operation_runs"):
            order = "batch_id" if name == "operation_batch_controls" else "id"
            cur.execute(f"SELECT * FROM {common.table(name)} ORDER BY {order}")
            result[name] = cur.fetchall()
        return result


def missing_newer_snapshot_keeps_latest_existing_owned_run_evidence_database_5(missing):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {common.table('operation_runs')} WHERE id=ANY(%s)", (missing,))


def compatible_single_row_helper_never_mutates_input_counts_database_2(batch):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common.table('operation_batch_controls')} WHERE batch_id=%s", (batch["id"],))
        row = dict(cur.fetchone())
        original = deepcopy(row)
        first = common.preserve_partial_counts(cur, row)
        second = common.preserve_partial_counts(cur, row)
        round_input = {"id": -99, "batch_id": batch["id"], "counts": {"attention_required": 2}}
        round_original = deepcopy(round_input)
        explicit_round = common.preserve_partial_counts(cur, round_input, round_id=batch["round_id"])
    return explicit_round, first, original, round_input, round_original, row, second
