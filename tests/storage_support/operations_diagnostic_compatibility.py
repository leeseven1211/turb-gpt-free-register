"""旧诊断行为回归的同事务批量目标和独立筛选范围。"""
import json
from core.storage.operations import bulk_common, store
from tests.storage_support.isolation import require_isolated


def codex_target_submitter(case_by_account):
    def submit(conn, targets, context):
        require_isolated()
        return [
            {'target_round_id': target['id'], 'disposition': 'created', 'task_id': created['id'],
             'run_id': created['run']['id'], 'step_key': 'codex_retry', 'relation': 'owned_root'}
            for target in targets for created in [store.create_runtime_task(
                task_type='codex_retry', account_id=target['account_id'],
                email=f"{case_by_account[target['account_id']]}@example.test", trigger='test',
                batch_id=context['batch_id'], conn=conn)]]
    return submit


def select_route_attempt(run_id, selected_route):
    require_isolated()
    with bulk_common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {bulk_common.table('operation_runs')} SET data=data || %s::jsonb WHERE id=%s",
                    (json.dumps({'selected_route_attempt_no': selected_route}), run_id))


def backfill_stopped_event(event_id, run_id, stage, state):
    require_isolated()
    with bulk_common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {bulk_common.table('operation_events')} SET event_type='stage.stopped',"
                    "detail=jsonb_set(detail,'{step_state}',%s::jsonb) WHERE id=%s", (json.dumps(state), event_id))
        cur.execute(f"UPDATE {bulk_common.table('operation_runs')} SET progress_steps=jsonb_set(progress_steps,%s,%s::jsonb) WHERE id=%s",
                    ([stage], json.dumps(state), run_id))


def saved_reason_target_ids(batch_id, reason):
    require_isolated()
    with bulk_common.connect() as conn, conn.cursor() as cur:
        return set(bulk_common.public_reason_target_ids(cur, batch_id, [reason]))


def frozen_retry_members(selection_id):
    require_isolated()
    with bulk_common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT target_id,canonical_target_id FROM {bulk_common.table('operation_selection_targets')} WHERE selection_id=%s",
                    (selection_id,))
        return list(cur.fetchall())
