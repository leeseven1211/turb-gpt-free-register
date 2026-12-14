"""取消集合的合成账号、受管目标与原始事实快照。"""
import json
import uuid
import unittest
from unittest.mock import patch
from core.storage import records
from core.storage.operations import bulk, bulk_submission, common
from tests.storage_support.isolation import require_isolated

_assertions = unittest.TestCase()

def create_cancel_runs(count, *, accounts=(), targets=(), batch_id=None):
    require_isolated()
    prefix = uuid.uuid4().hex
    with common._connect() as conn:
        return bulk_submission.create_specs([
            {"task_type": "chunk_cancel", "account_id": accounts[index] if accounts else None, "email": "",
             "resource_family": "fixture_snapshot", "source_id": f"{prefix}-{index}",
             "batch_id": batch_id,
             "data": {"bulk_target_round_id": targets[index], "force_refresh": True,
                      "live_check_queued_at": "original-queue"} if targets else {}}
            for index in range(count)
        ], conn=conn)


def create_managed_cancel_runs(count):
    require_isolated()
    bulk.reset_ready()
    bulk.init()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {records._qualified(records.ACCOUNTS)}
                (email,created_at,updated_at,live_check_status,data)
                SELECT %s||n||'@example.test',%s,%s,'queued',%s::jsonb
                FROM generate_series(1,%s) n RETURNING id""",
            (uuid.uuid4().hex, records._now(), records._now(), json.dumps({
                "status": "success", "access_token": "isolated-value",
                "live_check_queued_at": "original-queue", "live_check_trigger": "manual_bulk",
            }), count),
        )
        accounts = sorted(row["id"] for row in cur.fetchall())
    with patch("core.bulk_operations.catalog.capture_settings", return_value={
            "config_revision": "chunk-test", "effective_settings": {}}):
        selection = bulk.create_selection(
            request_key=uuid.uuid4().hex, source={"kind": "ids", "ids": accounts},
            operation_key="plan_check", parameters={}, config_revision="chunk-test")
        bulk.freeze_selection(selection["id"])
        batch = bulk.create_batch(
            request_key=uuid.uuid4().hex, selection_id=selection["id"], selection_revision=1,
            operation_key="plan_check", parameters={}, config_revision="chunk-test", max_concurrency=1)
    targets = []
    while len(targets) < count:
        materialized = bulk.materialize_targets(batch["id"], limit=100)
        _assertions.assertTrue(materialized, "fixture必须完整物化所有受管目标")
        targets.extend(row["id"] for row in materialized)
    runs = create_cancel_runs(count, accounts=accounts, targets=targets, batch_id=batch["id"])
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {common._table('operation_batch_run_links')}
                (target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,
                 step_key,execution_generation,relation)
                SELECT target_id,task_id,run_id,task_id,run_id,'chunk_cancel',1,'owned_root'
                FROM jsonb_to_recordset(%s::jsonb) AS item(target_id bigint,task_id bigint,run_id bigint)""",
            (json.dumps([{"target_id": target, "task_id": run["task_id"], "run_id": run["run_id"]}
                         for target, run in zip(targets, runs, strict=True)]),),
        )
        cur.execute(
            f"""UPDATE {common._table('operation_batch_target_rounds')}
                SET admission_state='submitted' WHERE id=ANY(%s)""", (targets,))
        cur.execute(
            f"""INSERT INTO {common._table('account_operation_leases')}
                (account_id,resource_family,run_id,lease_token,expires_at)
                SELECT account_id,resource_family,id,'chunk-lease-'||id,now()+interval '5 minutes'
                FROM {common._table('operation_runs')} WHERE id=ANY(%s)""",
            ([row["run_id"] for row in runs],),
        )
    return runs, accounts, targets


def cancel_fact_snapshot(runs, accounts, targets, *, conn):
    require_isolated()
    run_ids = [row["run_id"] for row in runs]
    task_ids = [row["task_id"] for row in runs]
    queries = [
        (f"SELECT id,status,cancel_requested_at,completed_at FROM {common._table('operation_runs')} "
         "WHERE id=ANY(%s) ORDER BY id", run_ids),
        (f"SELECT id,status,current_stage,completed_at FROM {common._table('operation_tasks')} "
         "WHERE id=ANY(%s) ORDER BY id", task_ids),
        (f"SELECT run_id,lease_token,cancel_requested_at FROM {common._table('account_operation_leases')} "
         "WHERE run_id=ANY(%s) ORDER BY run_id", run_ids),
        (f"SELECT id,live_check_status,data FROM {records._qualified(records.ACCOUNTS)} "
         "WHERE id=ANY(%s) ORDER BY id", accounts),
        (f"SELECT id,source_revision,chain_state,chain_closed_at FROM "
         f"{common._table('operation_batch_target_rounds')} WHERE id=ANY(%s) ORDER BY id", targets),
        (f"SELECT run_id FROM {common._table('operation_events')} "
         "WHERE run_id=ANY(%s) AND event_type='run.cancel_requested' ORDER BY run_id", run_ids),
        (f"SELECT target_round_id,source_revision FROM {common._table('operation_projection_outbox')} "
         "WHERE target_round_id=ANY(%s) ORDER BY target_round_id,source_revision", targets),
    ]
    result = []
    with conn.cursor() as cur:
        for query, ids in queries:
            cur.execute(query, (ids,))
            result.append(list(cur.fetchall()))
    return result
