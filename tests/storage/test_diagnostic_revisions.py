"""诊断修订仅改变规范诊断，并与审计和归档共同提交。"""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from core.operations.diagnostics import normalize_diagnostic
from core.operations import retention
from core.storage.operations import common, schema, store
from tests.support_pg import PostgresTestCase


def observation(code="internal.storage"):
    return {"primary": {"reason_code": code, "evidence": {"source": "structured"}}}


class DiagnosticArchiveContractTests(TestCase):
    def test_canonical_basis_and_revision_snapshots_survive_archive_scrub(self):
        value = normalize_diagnostic(context={"task_type": "twofa_setup", "task_id": 1,
            "run_id": 2, "run_uuid": "run-test", "execution_id": "execution-test", "status": "failed",
            "source_token": "a" * 32}, observation=observation(), evidence=[], legacy={})
        value["basis"]["evidence_tokens"] = ["3:" + "b" * 32]
        row = {"diagnostic": value, "before_diagnostic": value, "after_diagnostic": value}
        self.assertEqual(retention._archive_scrub(row), row)


class DiagnosticRevisionStoreTests(PostgresTestCase):
    def setUp(self):
        from core import account_task_store
        from core.operations import run_log
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(common._schema_name(), self.schema)
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        logs = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", logs))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", logs / "tasks"))
        store.reset_ready()
        store.init()

    def seed_run(self, *, diagnostic=None, old=False):
        task = store.create_runtime_task(task_type="twofa_setup", account_id=None,
            email="diagnostic@example.test", trigger="test")
        run_id = int(task["run"]["id"])
        store.claim_run(run_id, execution_id=f"execution-{run_id}", worker_pid=123)
        store.finish_run(run_id, status="failed", error="保持原错误",
            result_summary={"cause_code": "account_action_request_unknown"}, diagnostic=diagnostic,
            execution_id=f"execution-{run_id}")
        if old:
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {common._table('operation_tasks')} SET completed_at=now()-interval '8 days' WHERE id=%s", (task["id"],))
        return run_id

    def revision_count(self):
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')}")
            return cur.fetchone()["n"]

    def proposal(self, run_id, *, value=None):
        from core.storage.operations import diagnostic_revisions as revisions
        with common._connect() as conn, conn.cursor() as cur:
            return revisions.prepare_diagnostic_proposal_cur(cur, run_id=run_id,
                observation=value or observation(), rule_id="test_rule", reason="隔离回归")

    def apply(self, proposal, key="change-1"):
        from core.storage.operations import diagnostic_revisions as revisions
        with common._connect() as conn, conn.cursor() as cur:
            return revisions.apply_diagnostic_correction_cur(cur, proposal=proposal, change_key=key)

    def test_new_schema_has_audit_and_manifest_tables_before_any_revision(self):
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s) IS NOT NULL AS audit, to_regclass(%s) IS NOT NULL AS manifests",
                (common._table("operation_diagnostic_revisions"), common._table("operation_diagnostic_manifests")))
            self.assertEqual(dict(cur.fetchone()), {"audit": True, "manifests": True})

    def test_apply_replay_and_outer_rollback_preserve_all_business_fields(self):
        from core.storage.operations import diagnostic_revisions as revisions
        run_id = self.seed_run(diagnostic=observation("task_failure_diagnostics_missing"))
        before = store.get_run(run_id)
        proposal = self.proposal(run_id)
        applied = self.apply(proposal)
        replay = self.apply(proposal)
        self.assertEqual((applied["status"], replay["status"]), ("applied", "replayed"))
        self.assertEqual(applied["revision"], replay["revision"])
        self.assertEqual(self.revision_count(), 1)
        after = store.get_run(run_id)
        self.assertEqual(after["diagnostic_revision"], 2)
        for key in before:
            if key not in {"diagnostic", "diagnostic_revision", "diagnostic_updated_at"}:
                self.assertEqual(after[key], before[key], key)
        replacement = self.proposal(run_id, value=observation("external.network"))
        with self.assertRaisesRegex(RuntimeError, "外层回滚"):
            with common._connect() as conn, conn.cursor() as cur:
                revisions.apply_diagnostic_correction_cur(cur, proposal=replacement, change_key="rollback")
                raise RuntimeError("外层回滚")
        self.assertEqual(store.get_run(run_id)["diagnostic"], after["diagnostic"])
        self.assertEqual(self.revision_count(), 1)

    def test_source_revision_identity_and_proposal_conflicts_are_skipped(self):
        for field, value in (("error_message", "来源已改"), ("execution_id", "new-execution"),
                             ("status", "running"), ("diagnostic_revision", 6)):
            with self.subTest(field=field):
                run_id = self.seed_run()
                proposal = self.proposal(run_id)
                with common._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {common._table('operation_runs')} SET {field}=%s WHERE id=%s", (value, run_id))
                self.assertEqual(self.apply(proposal, f"conflict-{field}")["status"], "skipped_conflict")
        self.assertEqual(self.revision_count(), 0)

    def test_archive_keeps_complete_revision_and_legacy_delete_keeps_uuid(self):
        run_id = self.seed_run(old=True)
        self.apply(self.proposal(run_id))
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {common._table('operation_diagnostic_revisions')}")
            expected = common._row(dict(cur.fetchone()))
        with TemporaryDirectory() as folder:
            result = store.cleanup_terminal_history(retention_days=7,
                archive_stream=lambda metadata, sections, **kw: retention.archive_snapshot_stream(
                    metadata, sections, archive_root=Path(folder), **kw))
            self.assertEqual(result["deleted_tasks"], 1)
            with gzip.open(result["archive"]["path"], "rt") as handle:
                archived = json.load(handle)
            self.assertEqual(archived["diagnostic_revisions"], [expected])
            self.assertEqual(archived["runs"][0]["diagnostic"], expected["after_diagnostic"])
        self.assertEqual(self.revision_count(), 0)
        run_id = self.seed_run()
        self.apply(self.proposal(run_id), "legacy-delete")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {common._table('operation_runs')} WHERE id=%s", (run_id,))
            cur.execute(f"SELECT run_id,run_uuid,after_diagnostic FROM {common._table('operation_diagnostic_revisions')}")
            remaining = cur.fetchone()
            self.assertIsNone(remaining["run_id"])
            self.assertEqual(remaining["run_uuid"], remaining["after_diagnostic"]["scope"]["run_uuid"])

    def test_runtime_refuses_unmigrated_v5_and_explicit_migration_is_atomic(self):
        from core.storage.operations import permits
        from tools.migrations.migrate_operation_diagnostic_revisions import migrate
        with common._connect() as conn, conn.cursor() as cur:
            for name in ("operation_diagnostic_revisions", "operation_diagnostic_manifests"):
                cur.execute(f"DROP TABLE {common._table(name)}")
            cur.execute(f"DELETE FROM {common._table('operation_schema_migrations')} WHERE version=6")
        with self.assertRaisesRegex(RuntimeError, "migrate_operation_diagnostic_revisions"):
            schema._ensure_operation_schema(permits._settlement_domain().domain_id)
        self.assertFalse(migrate("preview")["ready"])
        self.assertFalse(migrate("verify")["ready"])
        self.assertTrue(migrate("apply")["ready"])
        self.assertTrue(migrate("apply")["ready"])
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT version FROM {common._table('operation_schema_migrations')} ORDER BY version")
            self.assertEqual([row["version"] for row in cur.fetchall()], [4, 5, 6])

    def test_revision_during_archive_forces_retry_and_partial_keeps_audit(self):
        run_id = self.seed_run(old=True)
        self.apply(self.proposal(run_id))
        def changed_archive(snapshot):
            self.apply(self.proposal(run_id, value=observation("external.network")), "during-archive")
            return {"verified": True}
        result = store.cleanup_terminal_history(retention_days=7, archive=changed_archive)
        self.assertEqual(result["deleted_tasks"], 0)
        self.assertEqual(self.revision_count(), 2)
        run = store.get_run(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {common._table('operation_events')}
                (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message)
                SELECT 'extra-'||i,%s,%s,'test','extra-'||i,'note.info','network','合成事件'
                FROM generate_series(1,4) i""", (run["task_id"], run_id))
        from core.storage.operations import history
        snapshots = []
        with patch.object(history, "_EVENT_ROWS", 1):
            first = store.cleanup_terminal_history(retention_days=7,
                archive=lambda data: snapshots.append(data) or {"verified": True})
        self.assertEqual(first["deleted_tasks"], 0)
        self.assertEqual(snapshots[0]["diagnostic_revisions"], [])
        self.assertEqual(self.revision_count(), 2)

    def test_unchanged_run_with_modified_adopted_event_is_conflict(self):
        run_id = self.seed_run()
        run = store.get_run(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {common._table('operation_events')}
                (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code,detail)
                VALUES ('evidence',%s,%s,'test','evidence','stage.failed','twofa','旧正文','internal.storage','{{}}')
                RETURNING id""", (run["task_id"], run_id))
            event_id = str(cur.fetchone()["id"])
        value = observation()
        value["primary"]["evidence"] = {"source": "failure_event", "refs": [{"kind": "event", "event_id": event_id}]}
        proposal = self.proposal(run_id, value=value)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_events')} SET message='新正文' WHERE id=%s", (int(event_id),))
        self.assertEqual(self.apply(proposal)["status"], "skipped_conflict")
        self.assertEqual(self.revision_count(), 0)

    def test_audit_insert_failure_rolls_back_run_update_and_final_basis_cas(self):
        from psycopg.errors import CheckViolation
        run_id = self.seed_run()
        proposal = self.proposal(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"ALTER TABLE {common._table('operation_diagnostic_revisions')} ADD CONSTRAINT test_reject_change CHECK(change_key<>'reject')")
        try:
            with self.assertRaises(CheckViolation):
                self.apply(proposal, "reject")
            self.assertIsNone(store.get_run(run_id)["diagnostic"])
            self.assertEqual(self.revision_count(), 0)
        finally:
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"ALTER TABLE {common._table('operation_diagnostic_revisions')} DROP CONSTRAINT test_reject_change")

    def test_same_change_key_with_different_proposal_is_not_silent_replay(self):
        run_id = self.seed_run()
        proposal = self.proposal(run_id)
        self.apply(proposal)
        changed = {**proposal, "reason": "另一种修订"}
        with self.assertRaisesRegex(ValueError, "幂等键"):
            self.apply(changed)
        self.assertEqual(self.revision_count(), 1)

    def test_verify_rejects_wrong_nullable_audit_column(self):
        from tools.migrations.migrate_operation_diagnostic_revisions import migrate
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"ALTER TABLE {common._table('operation_diagnostic_revisions')} ALTER COLUMN rule_version DROP NOT NULL")
        try:
            self.assertFalse(migrate("verify")["ready"])
            with self.assertRaisesRegex(RuntimeError, "诊断修订"):
                migrate("apply")
        finally:
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"ALTER TABLE {common._table('operation_diagnostic_revisions')} ALTER COLUMN rule_version SET NOT NULL")

    def test_prepared_diagnostic_keeps_same_observation_under_storage_revalidation(self):
        from core.storage.operations.diagnostics import prepare_diagnostic_cur
        run_id = self.seed_run()
        proposal = self.proposal(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            run = store.get_run(run_id)
            checked = prepare_diagnostic_cur(cur, run=run, observation=proposal["after_diagnostic"], legacy=run)
        self.maxDiff = None
        self.assertEqual(checked, proposal["after_diagnostic"])

    def test_native_revision_does_not_require_legacy_account_source_table(self):
        run_id = self.seed_run()
        proposal = self.proposal(run_id)
        self.assertEqual(common._schema_name(), self.schema)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"ALTER TABLE {common._table('account_action_tasks')} RENAME TO diagnostic_hidden_accounts")
        try:
            self.assertEqual(self.apply(proposal)["status"], "applied")
        finally:
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"ALTER TABLE {common._table('diagnostic_hidden_accounts')} RENAME TO account_action_tasks")

    def test_state_matches_foreign_targets_when_schema_is_on_search_path(self):
        from psycopg import sql
        from core.storage.operations import diagnostic_schema

        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(sql.SQL("SET LOCAL search_path TO {}, public").format(sql.Identifier(self.schema)))
            self.assertEqual(diagnostic_schema.state(cur), {"missing": [], "invalid": []})
