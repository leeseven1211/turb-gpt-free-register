"""历史更正、撤销与来源变化的真实事务回归。"""
from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from unittest.mock import patch

from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase


MESSAGE = "原 Authenticator 激活结果尚未确认，已保留原密钥"


class DiagnosticCorrectionStoreTests(PostgresTestCase):
    def setUp(self):
        from core import account_task_store
        from core.operations import bulk_mutation_worker as worker, task_gateway, run_log, concurrency
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(common._schema_name(), self.schema)
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        for name in ("_DEFINITIONS", "_HANDLERS"):
            self.enterContext(patch.dict(getattr(worker, name)))
        for name in ("_DISPATCH_HANDLERS", "_DISPATCH_CAPACITY_HANDLERS", "_OPERATION_HANDLERS",
                     "_OPERATION_ACTIONS", "_OPERATION_ACTION_SOURCES", "_OPERATION_HANDLER_ALLOWLISTS"):
            self.enterContext(patch.dict(getattr(task_gateway, name)))
        self.enterContext(patch.dict(concurrency._ALIASES))
        self.enterContext(patch.object(worker, "_RUNTIME_REGISTERED", worker._RUNTIME_REGISTERED))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        store.reset_ready()
        store.init()

    def seed(self, *, diagnostic=None):
        task = store.create_runtime_task(task_type="twofa_setup", account_id=None,
            email="correction@example.test", trigger="test")
        run_id = int(task["run"]["id"])
        store.claim_run(run_id, execution_id=f"execution-{run_id}", worker_pid=123)
        store.finish_run(run_id, status="failed", error=MESSAGE,
            result_summary={"cause_code": "account_action_request_unknown", "mutation_submitted": False,
                "remote_receipt_state": "unknown", "message": MESSAGE},
            diagnostic=diagnostic, execution_id=f"execution-{run_id}")
        return run_id

    def proposal(self, run_id):
        from core.operations.diagnostics.correction_rules import propose_historical_correction
        from core.storage.operations.diagnostic_maintenance import read_run_cur
        from core.storage.operations import diagnostic_revisions
        with common._connect() as conn, conn.cursor() as cur:
            run = read_run_cur(cur, run_id)
            rule = propose_historical_correction(run, [])
            return diagnostic_revisions.prepare_diagnostic_proposal_cur(cur, run_id=run_id,
                observation=rule["diagnostic"], rule_id=rule["rule_id"], reason=rule["reason"])

    def apply(self, proposal, key):
        from core.storage.operations import diagnostic_revisions
        with common._connect() as conn, conn.cursor() as cur:
            return diagnostic_revisions.apply_diagnostic_correction_cur(cur, proposal=proposal, change_key=key)

    def test_rule_input_change_conflicts_without_changing_applied_snapshot_on_read(self):
        for field, value in (("mutation_submitted", True), ("message", "本次提交结果未确认"),
                             ("remote_receipt_state", "confirmed")):
            with self.subTest(field=field):
                run_id = self.seed()
                proposal = self.proposal(run_id)
                with common._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {common._table('operation_runs')} SET result_summary=jsonb_set(result_summary,%s,%s::jsonb) WHERE id=%s",
                        ([field], json.dumps(value), run_id))
                self.assertEqual(self.apply(proposal, f"changed-{field}")["status"], "skipped_conflict")
        run_id = self.seed()
        self.assertEqual(self.apply(self.proposal(run_id), "applied")["status"], "applied")
        run = store.get_run(run_id)
        self.assertEqual(store.get_task(run["task_id"])["diagnostic_state"], "ready")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} SET result_summary=jsonb_set(result_summary,'{{mutation_submitted}}','true') WHERE id=%s", (run_id,))
        current = store.get_task(run["task_id"])
        self.assertEqual(current["diagnostic_state"], "ready")
        for field in ("diagnostic", "diagnostic_revision"):
            self.assertEqual(current[field], run[field], field)
        persisted = store.get_run(run_id)
        for field in ("diagnostic", "diagnostic_revision", "diagnostic_updated_at"):
            self.assertEqual(persisted[field], run[field], field)

    def test_undo_adds_revision_and_preserves_every_original_business_field(self):
        from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur
        run_id = self.seed()
        before = deepcopy(store.get_run(run_id))
        applied = self.apply(self.proposal(run_id), "correct")
        with common._connect() as conn, conn.cursor() as cur:
            undone = undo_diagnostic_correction_cur(cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo")
        self.assertEqual((undone["status"], undone["revision"]), ("applied", 2))
        restored = store.get_run(run_id)
        self.assertIsNone(restored["diagnostic"])
        for field in before:
            if field not in {"diagnostic", "diagnostic_revision", "diagnostic_updated_at"}:
                self.assertEqual(before[field], restored[field], field)
        with common._connect() as conn, conn.cursor() as cur:
            replay = undo_diagnostic_correction_cur(cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo")
            cur.execute(f"SELECT from_revision,to_revision,rule_context FROM {common._table('operation_diagnostic_revisions')} ORDER BY id")
            audits = cur.fetchall()
        self.assertEqual(replay["status"], "replayed")
        self.assertEqual([(row["from_revision"], row["to_revision"]) for row in audits], [(0, 1), (1, 2)])
        self.assertEqual(str(audits[-1]["rule_context"]["target_audit_id"]), str(applied["audit_id"]))

    def test_undo_skips_after_later_revision_without_rewriting_events(self):
        from core.storage.operations import diagnostic_revisions
        from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur
        run_id = self.seed(diagnostic={"primary": {"reason_code": "task_failure_diagnostics_missing"}})
        applied = self.apply(self.proposal(run_id), "first")
        with common._connect() as conn, conn.cursor() as cur:
            replacement = diagnostic_revisions.prepare_diagnostic_proposal_cur(cur, run_id=run_id,
                observation={"primary": {"reason_code": "external.network"}}, rule_id="test_later", reason="后续修订")
        self.apply(replacement, "later")
        before = store.get_run(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
            events = deepcopy(cur.fetchall())
            result = undo_diagnostic_correction_cur(cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="late-undo")
            cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
            self.assertEqual(events, cur.fetchall())
        self.assertEqual(result["status"], "skipped_conflict")
        self.assertEqual(before, store.get_run(run_id))

    def test_undo_skips_original_snapshot_after_source_or_scope_changes(self):
        from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur

        for changed in ("source", "scope"):
            with self.subTest(changed=changed):
                run_id = self.seed(diagnostic={"primary": {"reason_code": "task_failure_diagnostics_missing"}})
                applied = self.apply(self.proposal(run_id), f"correct-before-{changed}")
                with common._connect() as conn, conn.cursor() as cur:
                    if changed == "source":
                        cur.execute(f"UPDATE {common._table('operation_runs')} SET error_message='结果已经更正' WHERE id=%s", (run_id,))
                    else:
                        cur.execute(f"UPDATE {common._table('operation_tasks')} SET task_type='password_setup' "
                            f"WHERE id=(SELECT task_id FROM {common._table('operation_runs')} WHERE id=%s)", (run_id,))
                    cur.execute(f"SELECT diagnostic,diagnostic_revision,diagnostic_updated_at "
                        f"FROM {common._table('operation_runs')} WHERE id=%s", (run_id,))
                    before = dict(cur.fetchone())
                    undone = undo_diagnostic_correction_cur(cur, run_id=run_id,
                        target_audit_id=applied["audit_id"], change_key=f"undo-after-{changed}")
                    self.assertEqual(undone["status"], "skipped_conflict")
                    cur.execute(f"SELECT diagnostic,diagnostic_revision,diagnostic_updated_at "
                        f"FROM {common._table('operation_runs')} WHERE id=%s", (run_id,))
                    self.assertEqual(dict(cur.fetchone()), before)
                    cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s", (run_id,))
                    self.assertEqual(cur.fetchone()["n"], 1)

    def test_undo_skips_original_snapshot_when_its_evidence_changes(self):
        from core.storage.operations import diagnostic_revisions as revisions
        from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur

        for timing in ("before_preview", "after_preview"):
            with self.subTest(timing=timing):
                run_id = self.seed()
                with common._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"""INSERT INTO {common._table('operation_events')}
                        (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code)
                        SELECT %s,task_id,id,'test',%s,'stage.failed','twofa','已采用的失败证据','internal.storage'
                        FROM {common._table('operation_runs')} WHERE id=%s RETURNING id""",
                        (f"original-evidence-{run_id}", f"original-evidence-{run_id}", run_id))
                    event_id = str(cur.fetchone()["id"])
                    original = revisions.prepare_diagnostic_proposal_cur(cur, run_id=run_id,
                        observation={"primary": {"reason_code": "internal.storage", "evidence": {
                            "source": "failure_event", "refs": [{"kind": "event", "event_id": event_id}]}}},
                        rule_id="original_event", reason="保存带事件依据的原始诊断")
                    self.assertEqual(len(original["after_diagnostic"]["basis"]["evidence_tokens"]), 1)
                    revisions.apply_diagnostic_correction_cur(cur, proposal=original, change_key=f"original-{run_id}")
                    replacement = revisions.prepare_diagnostic_proposal_cur(cur, run_id=run_id,
                        observation={"primary": {"reason_code": "external.network"}},
                        rule_id="replace_event", reason="显式更正诊断")
                    applied = revisions.apply_diagnostic_correction_cur(cur, proposal=replacement,
                        change_key=f"replacement-{run_id}")
                    if timing == "after_preview":
                        restore = revisions.prepare_diagnostic_restore_cur(cur, run_id=run_id,
                            target_audit_id=applied["audit_id"])
                    cur.execute(f"UPDATE {common._table('operation_events')} SET message='原证据已更正' WHERE id=%s", (int(event_id),))
                    if timing == "before_preview":
                        undone = undo_diagnostic_correction_cur(cur, run_id=run_id,
                            target_audit_id=applied["audit_id"], change_key=f"undo-{run_id}")
                    else:
                        undone = revisions.apply_diagnostic_correction_cur(cur, proposal=restore,
                            change_key=f"undo-{run_id}")
                    self.assertEqual(undone["status"], "skipped_conflict")
                    cur.execute(f"SELECT diagnostic,diagnostic_revision FROM {common._table('operation_runs')} WHERE id=%s", (run_id,))
                    saved = cur.fetchone()
                    self.assertEqual(saved["diagnostic"], replacement["after_diagnostic"])
                    self.assertEqual(saved["diagnostic_revision"], 2)
                    cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s", (run_id,))
                    self.assertEqual(cur.fetchone()["n"], 2)

    def test_preview_preserves_ready_independent_reason_instead_of_pending_correction(self):
        from core.operations import diagnostic_maintenance as maintenance
        for diagnostic in ({"primary": {"reason_code": "internal.storage"}},
            {"primary": {"reason_code": "task_failure_diagnostics_missing"}, "actions": [{
                "operation": "mfa_activate", "submission": "submitted", "response": "received",
                "business_result": "confirmed_success", "local_result": "saved"}]}):
            with self.subTest(diagnostic=diagnostic):
                run_id = self.seed(diagnostic=diagnostic)
                before = deepcopy(store.get_run(run_id))
                preview = maintenance.preview_diagnostics([str(run_id)])
                self.assertEqual(preview["coverage"]["ready"], 1)
                self.assertEqual(preview["manifest"]["entries"], [])
                self.assertEqual(store.get_run(run_id), before)

    def test_nested_pending_scope_and_relation_changes_conflict_before_apply(self):
        from core.storage.operations.diagnostic_maintenance import read_run_cur
        from core.operations.diagnostics.correction_rules import propose_historical_correction
        for changes in ({"scope": {"execution_id": "another-execution"}}, {"relation": "historical"}):
            with self.subTest(changes=changes):
                run_id = self.seed()
                record = {"mutation_submitted": False, "message": MESSAGE,
                    "scope": {"execution_id": f"execution-{run_id}"}}
                summary = {"step_results": {"twofa": record}}
                with common._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {common._table('operation_runs')} SET error_message='',result_summary=%s::jsonb WHERE id=%s",
                        (json.dumps(summary), run_id))
                proposal = self.proposal(run_id)
                record.update(changes)
                with common._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {common._table('operation_runs')} SET result_summary=%s::jsonb WHERE id=%s",
                        (json.dumps(summary), run_id))
                    current = read_run_cur(cur, run_id)
                self.assertIsNone(propose_historical_correction(current, []))
                self.assertEqual(self.apply(proposal, f"nested-conflict-{run_id}")["status"], "skipped_conflict")
                self.assertIsNone(store.get_run(run_id)["diagnostic"])

    def execute_manifest(self, manifest, key):
        from core.operations import diagnostic_maintenance as maintenance, bulk_mutation_worker as worker, task_gateway
        with patch.object(task_gateway, "notify_dispatch"):
            submitted = maintenance.apply_manifest(manifest, idempotency_key=key)
        execution = "test-" + key
        run = store.claim_run(submitted["run_id"], execution_id=execution, worker_pid=123)
        return worker._handle_claimed_bulk_mutation(task_gateway.OperationHandlerContext(run, execution_id=execution))

    def test_pending_preview_bulk_correction_and_bulk_undo_keep_original_facts(self):
        from core.operations import diagnostic_maintenance as maintenance
        run_id = self.seed()
        before = store.get_run(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
            original_events = deepcopy(cur.fetchall())
        preview = maintenance.preview_diagnostics([str(run_id)], batch_key="pending-batch")
        self.assertEqual(preview["classifications"], {"certain": 1})
        self.assertEqual(self.execute_manifest(preview["manifest"], "pending-batch").summary["updated_count"], 1)
        after = store.get_run(run_id)
        self.assertEqual(after["diagnostic"]["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual(maintenance.preview_diagnostics([str(run_id)])["manifest"]["entries"], [])
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT id FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s", (run_id,))
            audit_id = cur.fetchone()["id"]
        undo = maintenance.preview_undo([audit_id], batch_key="pending-undo")
        self.assertEqual(undo["eligible_count"], 1)
        self.assertEqual(self.execute_manifest(undo["manifest"], "pending-undo").summary["updated_count"], 1)
        restored = store.get_run(run_id)
        self.assertIsNone(restored["diagnostic"])
        self.assertEqual(restored["diagnostic_revision"], 2)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
            self.assertEqual(original_events, cur.fetchall())
        for field in before:
            if field not in {"diagnostic", "diagnostic_revision", "diagnostic_updated_at"}:
                self.assertEqual(before[field], restored[field], field)

    def test_retraction_class_and_new_failure_event_prevent_stale_manifest_apply(self):
        from core.operations import diagnostic_maintenance as maintenance
        run_id = self.seed()
        run = store.get_run(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} SET error_code=NULL,error_message='',result_summary='{{}}' WHERE id=%s", (run_id,))
            cur.execute(f"""INSERT INTO {common._table('operation_events')}
                (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message)
                VALUES ('success-evidence',%s,%s,'test','success-evidence','stage.success','network','线路已分配') RETURNING id""",
                (run["task_id"], run_id))
            event_id = cur.fetchone()["id"]
            cur.execute(f"UPDATE {common._table('operation_runs')} SET data=jsonb_set(data,'{{failure_event_id}}',%s::jsonb) WHERE id=%s", (str(event_id), run_id))
        preview = maintenance.preview_diagnostics([str(run_id)], batch_key="retract-batch")
        self.assertEqual(preview["classifications"], {"retract_location": 1})
        diagnostic = preview["manifest"]["entries"][0]["proposal"]["after_diagnostic"]
        self.assertIsNone(diagnostic["primary"]["location"])
        self.assertEqual(diagnostic["primary"]["resolution"], "missing")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {common._table('operation_events')}
                (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code)
                VALUES ('new-failure',%s,%s,'test','new-failure','stage.failed','twofa','新失败证据','mfa_verify_failed')""",
                (run["task_id"], run_id))
        result = self.execute_manifest(preview["manifest"], "retract-batch")
        self.assertEqual(result.summary["skipped_count"], 1)
        self.assertIsNone(store.get_run(run_id)["diagnostic"])

    def test_rule_source_projection_ignores_unrelated_fields_and_has_no_empty_shape_change(self):
        from core.storage.operations.diagnostic_correction_source import historical_correction_source_sql
        expression = historical_correction_source_sql("source.value")
        cases = [({}, {}), ({"irrelevant": "fixture", "token": "fixture"}, {}),
            ({"step_results": {"twofa": {"secret": "fixture", "mutation_submitted": False}}},
             {"step_results": {"twofa": {"mutation_submitted": False}}})]
        with common._connect() as conn, conn.cursor() as cur:
            for value, expected in cases:
                with self.subTest(value=value):
                    cur.execute(f"SELECT {expression} AS value FROM (SELECT %s::jsonb AS value) source", (json.dumps(value),))
                    self.assertEqual(cur.fetchone()["value"], expected)

    def test_undo_restores_exact_existing_diagnostic_and_outer_rollback_is_atomic(self):
        from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur
        run_id = self.seed(diagnostic={"primary": {"reason_code": "task_failure_diagnostics_missing"}})
        original = deepcopy(store.get_run(run_id)["diagnostic"])
        applied = self.apply(self.proposal(run_id), "correction-existing")
        changed = deepcopy(store.get_run(run_id))
        with self.assertRaisesRegex(RuntimeError, "回滚撤销"):
            with common._connect() as conn, conn.cursor() as cur:
                undo_diagnostic_correction_cur(cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo-existing")
                raise RuntimeError("回滚撤销")
        self.assertEqual(store.get_run(run_id), changed)
        with common._connect() as conn, conn.cursor() as cur:
            undone = undo_diagnostic_correction_cur(cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo-existing")
        self.assertEqual(undone["revision"], 3)
        self.assertEqual(store.get_run(run_id)["diagnostic"], original)
