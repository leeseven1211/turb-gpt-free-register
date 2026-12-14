"""巡检内存决策在补传前使用已确认的替代目标。"""
from __future__ import annotations

import json
from unittest.mock import patch

from core.integrations.sub2api import monitor, monitor_collections
from core.storage import postgres, records, sub2api, sub2api_monitor
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records


class Sub2ApiMonitorReplacementTests(PostgresTestCase):
    def setUp(self):
        records.init()
        operations.reset_ready()
        operations.init()
        sub2api.init()
        self.backend = "monitor-replacement-backend"
        self.email = "replacement@example.test"
        self.account_id = other_records.create_account( {"email": self.email})
        self.filename = "replacement.json"
        content = {"email": self.email, "account_id": "provider-identity", "user_id": "provider-member",
                   "access_token": "isolated-access", "refresh_token": "isolated-refresh"}
        self.credential_id = other_records.create_codex_credential( {
            "filename": self.filename, "email": self.email, "content": content})
        self.generation = sub2api.credential_generation(content)

    def mapping_only_state(self, *, targets=(41,), mapping=None):
        sub2api.save_repair(
            self.backend, self.account_id, stage="sync_wait",
            remote_account_ids=list(targets), source_generation=self.generation,
            source_credential={"credential_id": self.credential_id, "email": self.email,
                               "account_id": "provider-identity", "user_id": "provider-member", "targets": list(targets)})
        sub2api.save_repair(
            self.backend, self.account_id, superseded_targets=mapping or {"41": 42})
        # mapping-only 更新仍可保留旧 raw IDs，后续决策必须在内存先归一化。
        state = sub2api.get_repair(self.backend, self.account_id)
        self.assertEqual(state["remote_account_ids"], list(targets))
        return state

    def job(self, target, status, *, generation=None):
        row = sub2api.queue(
            self.filename, backend=self.backend, generation=generation or self.generation,
            account_id=self.account_id, email=self.email, credential_id=self.credential_id,
            remote_account_ids=[target], trigger="sub2api_monitor")[0]
        with postgres.connect() as conn:
            scope = {"email": self.email, "account_id": "provider-identity", "user_id": "provider-member"}
            conn.execute(f"""UPDATE {sub2api._table()} SET status=%s,stage=%s,credential_scope=%s::jsonb,
                dispatch_requested=FALSE WHERE id=%s""", (status, status, json.dumps(scope), row["id"]))

    def scan(self):
        accounts = {self.account_id: other_records.snapshot_account( self.account_id)}
        facts = sub2api_monitor.snapshot(self.backend, [self.account_id])
        return monitor_collections.Scan(self.backend, accounts, facts)

    def process(self, scan):
        summary = {"group_ids": [], "sync_queued": 0, "reauth_queued": 0, "reasons": {}}
        token = monitor._SCAN.set(scan)
        try:
            with patch.object(monitor._cfg, "SUB2API_MONITOR_ENABLED", True):
                monitor._process(
                    self.backend, scan.accounts[self.account_id], scan.credentials, [], summary)
        finally:
            monitor._SCAN.reset(token)
        return scan.states[self.account_id]

    def test_successful_replacement_closes_continuation_instead_of_waiting_on_superseded_job(self):
        self.mapping_only_state()
        self.job(41, "superseded")
        self.job(42, "success")
        scan = self.scan()
        state = self.process(scan)
        self.assertEqual(state["stage"], "idle")
        self.assertEqual(state["remote_account_ids"], [42])
        self.assertEqual(state["superseded_targets"], {"41": 42})
        self.assertEqual(state["last_sync_generation"], self.generation)
        self.assertEqual(scan.sync, [])
        self.assertEqual(scan.oauth, [])

    def test_superseded_job_does_not_make_pending_replacement_complete(self):
        self.mapping_only_state()
        self.job(41, "superseded")
        self.job(42, "pending")
        scan = self.scan()
        state = self.process(scan)
        self.assertEqual(state["remote_account_ids"], [42])
        self.assertEqual(state["stage"], "sync_wait")
        self.assertNotIn("last_sync_generation", state)
        self.assertEqual(scan.sync, [])

    def defer_pending_job(self, target):
        with postgres.connect() as conn:
            conn.execute(
                f"UPDATE {sub2api._table()} SET error_code='sub2api_timeout',next_attempt_at=now()+interval '1 hour' "
                "WHERE backend=%s AND remote_account_id=%s", (self.backend, target),
            )

    def test_collection_flush_queues_same_generation_linked_target_and_keeps_pending_backoff(self):
        self.mapping_only_state(targets=(41, 50))
        self.job(42, "linked")
        self.job(50, "pending")
        self.defer_pending_job(50)
        scan = self.scan()
        self.process(scan)
        summary = {"reauth_queued": 0, "reasons": {}}
        with patch.object(monitor_collections.task_gateway, "notify_dispatch"):
            scan.flush(summary, include_retries=False, now=1000.0, cooldown=300.0)
        after_flush = {row["remote_account_id"]: row for row in sub2api.list_jobs(backend=self.backend)}
        self.assertIn(after_flush[42]["status"], {"pending", "queued"})
        if after_flush[42]["status"] == "pending":
            self.assertTrue(after_flush[42]["dispatch_requested"])
        # 事务内写入的 next_attempt_at 可能晚于同一事务的 now()。
        sub2api_monitor.enqueue_due_many(self.backend, include_retries=False)
        rows = {row["remote_account_id"]: row for row in sub2api.list_jobs(backend=self.backend)}
        self.assertEqual(rows[42]["status"], "queued")
        self.assertEqual(operations.get_run(rows[42]["run_id"])["task_type"], "sub2api_sync")
        self.assertEqual(rows[50]["status"], "pending")
        self.assertEqual(rows[50]["error_code"], "sub2api_timeout")
        self.assertFalse(rows[50]["dispatch_requested"])

    def test_single_repair_queues_same_generation_linked_target_only(self):
        state = sub2api.save_repair(
            self.backend, self.account_id, stage="sync_wait", source_generation=self.generation,
            remote_account_ids=[42, 50],
        )
        self.job(42, "linked")
        self.job(50, "pending")
        self.defer_pending_job(50)
        summary = {"sync_queued": 0, "reasons": {}}
        with patch.object(monitor.jobs, "enqueue_due"):
            monitor._queue_sync(self.backend, self.account_id, state, self.filename, self.generation, summary)
        rows = {row["remote_account_id"]: row for row in sub2api.list_jobs(backend=self.backend)}
        self.assertEqual(rows[42]["status"], "pending")
        self.assertTrue(rows[42]["dispatch_requested"])
        self.assertEqual(rows[42]["generation"], self.generation)
        self.assertEqual(rows[50]["error_code"], "sub2api_timeout")
        self.assertFalse(rows[50]["dispatch_requested"])

    def test_new_credential_generation_queues_only_the_replacement_target(self):
        self.mapping_only_state()
        self.job(41, "superseded", generation="previous-generation")
        self.job(42, "success", generation="previous-generation")
        scan = self.scan()
        state = self.process(scan)
        self.assertEqual(state["remote_account_ids"], [42])
        self.assertEqual(state["stage"], "sync_wait")
        self.assertEqual(len(scan.sync), 1)
        self.assertEqual(scan.sync[0]["remote_account_ids"], [42])
        self.assertEqual(scan.sync[0]["generation"], self.generation)
        self.assertEqual(scan.sync[0]["credential_id"], self.credential_id)

    def test_save_merges_transitive_replacement_mapping_before_next_decision(self):
        self.mapping_only_state(targets=(41, 42, 50))
        scan = self.scan()
        state = scan.save(
            self.account_id, scan.states[self.account_id],
            superseded_targets={"42": 43}, remote_account_ids=[41, 42, 50])
        self.assertEqual(state["remote_account_ids"], [43, 50])
        self.assertEqual(state["superseded_targets"], {"41": 43, "42": 43})
        self.assertIs(scan.states[self.account_id], state)
        self.assertIs(scan.changed[self.account_id], state)
