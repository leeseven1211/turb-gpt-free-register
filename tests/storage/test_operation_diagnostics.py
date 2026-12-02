"""统一任务诊断的迁移和原子终态写入。"""
import os
from unittest import TestCase
from unittest.mock import patch

from core.storage.operations import common, permits, schema
from tests.support_pg import PostgresTestCase


class DiagnosticMigrationTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.domain_id = permits._settlement_domain().domain_id
        self.runs = common._table("operation_runs")
        self.version_table = common._table("operation_schema_migrations")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"CREATE TABLE IF NOT EXISTS {self.runs} (id bigint PRIMARY KEY)")
            cur.execute(f"CREATE TABLE IF NOT EXISTS {self.version_table} "
                        "(domain_id text, version integer, PRIMARY KEY(domain_id,version))")
            for name in ("diagnostic", "diagnostic_updated_at", "diagnostic_revision"):
                cur.execute(f"ALTER TABLE {self.runs} DROP COLUMN IF EXISTS {name}")
            cur.execute(f"INSERT INTO {self.runs}(id) VALUES (1)")
            cur.execute(f"INSERT INTO {self.version_table} VALUES (%s,4)", (self.domain_id,))

    def versions(self):
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT version FROM {self.version_table} WHERE domain_id=%s ORDER BY version",
                        (self.domain_id,))
            return [row["version"] for row in cur.fetchall()]

    def diagnostic_columns(self):
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute("""SELECT column_name, data_type, is_nullable FROM information_schema.columns
                           WHERE table_schema=%s AND table_name='operation_runs'
                             AND column_name LIKE 'diagnostic%%' ORDER BY column_name""", (self.schema,))
            return [tuple(row.values()) for row in cur.fetchall()]

    def test_runtime_requires_explicit_v4_migration(self):
        with patch.object(schema, "_FORCE_SCHEMA_CHECK", False):
            with self.assertRaisesRegex(RuntimeError, "migrate_operation_diagnostics"):
                schema._ensure_operation_schema(self.domain_id)
        self.assertEqual(self.diagnostic_columns(), [])
        self.assertEqual(self.versions(), [4])

    def test_preview_verify_and_repeated_apply_preserve_old_data_and_version(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        self.assertFalse(migrate("preview")["ready"])
        self.assertFalse(migrate("verify")["ready"])
        self.assertEqual(self.versions(), [4])
        self.assertEqual(self.diagnostic_columns(), [])
        self.assertTrue(migrate("apply")["ready"])
        self.assertTrue(migrate("apply")["ready"])
        self.assertTrue(migrate("verify")["ready"])
        self.assertEqual(self.versions(), [4, 5])
        self.assertEqual(self.diagnostic_columns(), [
            ("diagnostic", "jsonb", "YES"), ("diagnostic_revision", "bigint", "NO"),
            ("diagnostic_updated_at", "timestamp with time zone", "YES"),
        ])
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {self.runs} WHERE id=1")
            self.assertEqual(dict(cur.fetchone()), {
                "id": 1, "diagnostic": None, "diagnostic_revision": 0, "diagnostic_updated_at": None,
            })

    def test_refuses_wrong_domain_or_bad_column_definition(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {self.version_table} SET domain_id='another-domain'")
        with self.assertRaisesRegex(RuntimeError, "v4"):
            migrate("apply")
        self.assertEqual(self.diagnostic_columns(), [])
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {self.version_table} SET domain_id=%s", (self.domain_id,))
            cur.execute(f"ALTER TABLE {self.runs} ADD COLUMN diagnostic_revision bigint DEFAULT 7")
        with self.assertRaisesRegex(RuntimeError, "diagnostic_revision"):
            migrate("apply")
        self.assertEqual(self.versions(), [4])
        self.assertEqual(self.diagnostic_columns(), [("diagnostic_revision", "bigint", "YES")])

    def test_runtime_requires_marker_and_rejects_damaged_v5(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        migrate("apply")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {self.version_table} WHERE version=5")
        with patch.object(schema, "_FORCE_SCHEMA_CHECK", False):
            with self.assertRaisesRegex(RuntimeError, "migrate_operation_diagnostics"):
                schema._ensure_operation_schema(self.domain_id)
        migrate("apply")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"ALTER TABLE {self.runs} ALTER COLUMN diagnostic_revision SET DEFAULT 1")
        with patch.object(schema, "_FORCE_SCHEMA_CHECK", False):
            with self.assertRaisesRegex(RuntimeError, "diagnostic_revision"):
                schema._ensure_operation_schema(self.domain_id)
        self.assertFalse(migrate("verify")["ready"])

    def test_marker_write_failure_rolls_back_columns(self):
        from psycopg.errors import CheckViolation
        from tools.migrations.migrate_operation_diagnostics import migrate

        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"ALTER TABLE {self.version_table} ADD CHECK (version < 5)")
        try:
            with self.assertRaises(CheckViolation):
                migrate("apply")
            self.assertEqual(self.diagnostic_columns(), [])
            self.assertEqual(self.versions(), [4])
        finally:
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"ALTER TABLE {self.version_table} DROP CONSTRAINT operation_schema_migrations_version_check")


class TerminalDiagnosticTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        import tempfile
        from pathlib import Path
        from core import account_task_store, operation_task_store
        from core.operations import run_log

        self.store = operation_task_store
        log_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", log_root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        self.store.reset_ready()
        self.store.init()

    def claim(self):
        task = self.store.create_runtime_task(task_type="twofa_setup", account_id=None,
                                              email="diagnostic@example.test", trigger="test")
        run_id = int(task["run"]["id"])
        self.store.claim_run(run_id, execution_id=f"execution-{run_id}", worker_pid=123)
        return run_id

    def finish(self, run_id, **kwargs):
        return self.store.finish_run(
            run_id, status="attention_required", error="原有业务错误",
            result_summary={"cause_code": "account_action_request_unknown"},
            execution_id=f"execution-{run_id}", **kwargs,
        )

    def observation(self, run_id):
        return {
            "primary": {"reason_code": "twofa_prior_activation_unconfirmed",
                        "location": {"step_id": "set_twofa", "stage": "twofa", "operation": "twofa_candidate_check"},
                        "evidence": {"source": "structured", "refs": [{"kind": "run_result", "run_id": str(run_id)}]}},
            "actions": [{"operation": "mfa_activate", "submission": "not_submitted",
                         "response": "not_applicable", "business_result": "not_applicable",
                         "local_result": "not_attempted"}],
        }

    def test_finish_persists_diagnostic_with_actual_basis_and_replay_keeps_first_revision(self):
        baseline = self.finish(self.claim())
        self.assertIsNone(baseline["diagnostic"])
        self.assertEqual(baseline["diagnostic_revision"], 0)
        run_id = self.claim()
        self.assertIsNone(self.store.get_run(run_id)["diagnostic"])
        finished = self.finish(run_id, diagnostic=self.observation(run_id))
        stored = self.store.get_run(run_id)
        self.assertEqual(finished["diagnostic"], stored["diagnostic"])
        self.assertEqual(stored["diagnostic"]["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual(stored["diagnostic"]["actions"][0]["submission"], "not_submitted")
        self.assertEqual(stored["diagnostic"]["scope"]["run_id"], str(run_id))
        self.assertEqual(stored["diagnostic"]["scope"]["run_uuid"], stored["run_uuid"])
        self.assertEqual(stored["diagnostic"]["basis"]["execution_id"], f"execution-{run_id}")
        self.assertEqual(stored["diagnostic"]["basis"]["terminal_status"], stored["status"])
        self.assertEqual(stored["diagnostic"]["basis"]["completed_at"], stored["completed_at"])
        self.assertRegex(stored["diagnostic"]["basis"]["source_token"], r"^[0-9a-f]{32}$")
        self.assertEqual(stored["diagnostic_revision"], 1)
        self.assertIsNotNone(stored["diagnostic_updated_at"])
        for key in ("status", "error_code", "error_message"):
            self.assertEqual(stored[key], baseline[key])
        self.assertEqual(stored["result_summary"]["cause_code"], baseline["result_summary"]["cause_code"])
        replay = self.finish(run_id, diagnostic={"primary": {"reason_code": "internal.storage"}})
        self.assertEqual(replay["diagnostic_revision"], 1)
        self.assertEqual(replay["diagnostic_updated_at"], stored["diagnostic_updated_at"])
        self.assertEqual(replay["diagnostic"], stored["diagnostic"])

    def test_fence_and_outer_transaction_rollback_leave_no_diagnostic(self):
        from core.storage.operations import runtime
        run_id = self.claim()
        observation = self.observation(run_id)
        with self.assertRaises(PermissionError):
            self.store.finish_run(run_id, status="failed", execution_id="another-owner", diagnostic=observation)
        with self.assertRaisesRegex(RuntimeError, "测试回滚"):
            with common._connect() as conn:
                row = runtime.finish_run(run_id, status="failed", diagnostic=observation,
                                         execution_id=f"execution-{run_id}", _settlement_conn=conn)
                self.assertEqual(row["diagnostic_revision"], 1)
                raise RuntimeError("测试回滚")
        stored = self.store.get_run(run_id)
        self.assertEqual(stored["status"], "running")
        self.assertIsNone(stored["diagnostic"])
        self.assertEqual(stored["diagnostic_revision"], 0)

    def test_event_token_uses_only_owned_event_and_changes_when_message_changes(self):
        from core.storage.operations.diagnostics import diagnostic_event_token_sql

        run_id = self.claim()
        event = self.store.append_runtime_event(run_id, stage="twofa", message="步骤失败", state="failed",
                                               detail={"reason_code": "internal.storage", "execution_id": f"execution-{run_id}"})
        observation = {"primary": {"reason_code": "internal.storage", "evidence": {"source": "structured",
                       "refs": [{"kind": "event", "event_id": str(event["id"]), "event_uuid": event["event_uuid"]}]}}}
        stored = self.finish(run_id, diagnostic=observation)["diagnostic"]
        token, = stored["basis"]["evidence_tokens"]
        self.assertRegex(token, rf"^{event['id']}:[0-9a-f]{{32}}$")
        primary_ref = stored["primary"]["evidence"]["refs"][0]
        self.assertEqual(primary_ref["event_uuid"], event["event_uuid"])
        events = common._table("operation_events")
        expression = diagnostic_event_token_sql(event_alias="e")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT {expression} AS token FROM {events} e WHERE e.id=%s", (event["id"],))
            self.assertEqual(token, cur.fetchone()["token"])
            cur.execute(f"UPDATE {events} SET message='更新已有事件正文' WHERE id=%s", (event["id"],))
            cur.execute(f"SELECT {expression} AS token FROM {events} e WHERE e.id=%s", (event["id"],))
            self.assertNotEqual(token, cur.fetchone()["token"])
        for wrong_uuid in (False, True):
            other = self.claim()
            ref = {"kind": "event", "event_id": str(event["id"]), "event_uuid": event["event_uuid"],
                   "run_id": str(other)}
            if wrong_uuid:
                another_event = self.store.append_runtime_event(other, stage="twofa", state="failed", message="别的事件",
                                                                 detail={"reason_code": "internal.storage"})
                ref["event_id"] = str(another_event["id"])
            bad = self.finish(other, diagnostic={"primary": {
                "reason_code": "internal.storage", "evidence": {"source": "structured", "refs": [ref]},
            }})["diagnostic"]
            self.assertNotEqual(bad["primary"]["reason_code"], "internal.storage")
            self.assertEqual(bad["basis"]["evidence_tokens"], [])


    def test_source_token_observes_legacy_source_before_projection_and_ignores_unrelated_summary(self):
        from core import account_task_store
        from core.storage.operations.diagnostics import diagnostic_basis_sql, diagnostic_source_join_sql

        task_id = account_task_store.create_task(task_type="deactivation_mail", account_id=None,
                                                 email="source@example.test", trigger="manual")
        account_task_store.finish_task(task_id, status="failed", message="错误", result_summary={"cause_code": "first"})
        source = common._table("account_action_tasks")
        join = diagnostic_source_join_sql(run_alias="r", source_alias="s")
        expr = diagnostic_basis_sql(run_alias="r", source_alias="s")
        runs = common._table("operation_runs")
        with common._connect() as conn, conn.cursor() as cur:
            def token():
                cur.execute(f"""SELECT {expr} AS token FROM {runs} r {join}
                                WHERE r.source_system='account_action_tasks' AND r.source_id=%s""", (str(task_id),))
                return cur.fetchone()["token"]
            initial = token()
            cur.execute(f"UPDATE {source} SET result_summary=result_summary || %s::jsonb WHERE id=%s",
                        ('{"unrelated":"updated"}', task_id))
            self.assertEqual(token(), initial)
            cur.execute(f"UPDATE {source} SET result_summary=result_summary || %s::jsonb WHERE id=%s",
                        ('{"cause_code":"second"}', task_id))
            changed = token()
            self.assertNotEqual(changed, initial)
            cur.execute(f"UPDATE {source} SET error='更新的原文' WHERE id=%s", (task_id,))
            self.assertNotEqual(token(), changed)

    def test_native_basis_matches_joined_reader_across_timezones(self):
        from core.storage.operations.diagnostics import diagnostic_basis_sql, diagnostic_source_join_sql
        run_id = self.claim()
        stored = self.finish(run_id, diagnostic=self.observation(run_id))
        native = diagnostic_basis_sql(run_alias="r")
        joined = diagnostic_basis_sql(run_alias="r", source_alias="s")
        join = diagnostic_source_join_sql(run_alias="r", source_alias="s")
        with common._connect() as conn, conn.cursor() as cur:
            for zone in ("UTC", "Asia/Shanghai"):
                cur.execute("SELECT set_config('TimeZone',%s,true)", (zone,))
                cur.execute(f"""SELECT {native} AS native, {joined} AS joined
                                FROM {common._table("operation_runs")} r {join} WHERE r.id=%s""", (run_id,))
                values = cur.fetchone()
                self.assertEqual(values["native"], stored["diagnostic"]["basis"]["source_token"])
                self.assertEqual(values["native"], values["joined"])

    def test_bad_secondary_event_does_not_discard_independent_run_result(self):
        run_id = self.claim()
        observation = self.observation(run_id)
        observation["primary"]["evidence"]["refs"].append({
            "kind": "event", "event_id": "9223372036854775807", "run_id": str(run_id),
        })
        diagnostic = self.finish(run_id, diagnostic=observation)["diagnostic"]
        self.assertEqual(diagnostic["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual([ref["kind"] for ref in diagnostic["primary"]["evidence"]["refs"]], ["run_result"])
        self.assertEqual(diagnostic["basis"]["evidence_tokens"], [])

    def test_legacy_error_info_execution_is_verified_and_changes_basis(self):
        from core.storage.operations.diagnostics import diagnostic_basis_sql

        run_id = self.claim()
        execution = f"execution-{run_id}"
        def finish_with(summary):
            return self.store.finish_run(run_id, status="failed", execution_id=execution,
                                         result_summary=summary, diagnostic={})["diagnostic"]
        stored = finish_with({"error_info": {"cause_code": "internal.storage", "execution_id": "another-execution"}})
        self.assertEqual(stored["primary"]["reason_code"], "task_failure_diagnostics_missing")
        runs = common._table("operation_runs")
        expr = diagnostic_basis_sql(run_alias="r")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""UPDATE {runs} SET result_summary=jsonb_set(result_summary,'{{error_info,execution_id}}',
                             to_jsonb(execution_id)) WHERE id=%s""", (run_id,))
            cur.execute(f"SELECT {expr} AS token FROM {runs} r WHERE r.id=%s", (run_id,))
            self.assertNotEqual(cur.fetchone()["token"], stored["basis"]["source_token"])

    def test_summary_and_nested_error_info_keep_each_adapted_code(self):
        for nested in (False, True):
            for key in ("cause_code", "error_code", "cause_display_code", "code", "display_code"):
                with self.subTest(nested=nested, key=key):
                    run_id = self.claim()
                    summary = {key: "SYS-DB-001"}
                    if nested:
                        summary = {"error_info": {**summary, "execution_id": f"execution-{run_id}"}}
                    row = self.store.finish_run(run_id, status="failed", execution_id=f"execution-{run_id}",
                                                result_summary=summary, diagnostic={})
                    self.assertEqual(row["diagnostic"]["primary"]["reason_code"], "internal.storage")

    def test_event_locators_cannot_hide_in_other_reference_kinds(self):
        for kind, existing in (("request", False), ("run_result", True)):
            with self.subTest(kind=kind, existing=existing):
                run_id = self.claim()
                event_id = "9223372036854775807"
                if existing:
                    event = self.store.append_runtime_event(run_id, stage="twofa", state="failed", message="本次失败")
                    event_id = str(event["id"])
                ref = {"kind": kind, "event_id": event_id, "event_uuid": "wrong-uuid", "run_id": str(run_id)}
                observation = {"primary": {"reason_code": "internal.storage",
                               "evidence": {"source": "failure_event", "refs": [ref]}}}
                diagnostic = self.finish(run_id, diagnostic=observation)["diagnostic"]
                self.assertNotEqual(diagnostic["primary"]["reason_code"], "internal.storage")
                self.assertEqual(diagnostic["basis"]["evidence_tokens"], [])

    def test_event_source_requires_actual_event_and_preserves_independent_result(self):
        run_id = self.claim()
        observation = self.observation(run_id)
        observation["primary"]["evidence"].update(
            source="failure_event", refs=[{"kind": "run_result", "run_id": str(run_id)}],
        )
        diagnostic = self.finish(run_id, diagnostic=observation)["diagnostic"]
        self.assertEqual(diagnostic["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertNotEqual(diagnostic["primary"]["evidence"]["source"], "failure_event")

    def test_persisted_failure_source_follows_final_refs_after_success_event(self):
        run_id = self.claim()
        event = self.store.append_runtime_event(run_id, stage="network", state="success", message="网络阶段通过")
        observation = self.observation(run_id)
        evidence = observation["primary"]["evidence"]
        evidence["source"] = "legacy_event"
        evidence["refs"].append({"kind": "event", "event_id": str(event["id"]), "event_uuid": event["event_uuid"]})
        self.finish(run_id, diagnostic=observation)
        stored = self.store.get_run(run_id)["diagnostic"]
        self.assertEqual(stored["primary"]["reason_code"], "twofa_prior_activation_unconfirmed")
        self.assertEqual(stored["primary"]["evidence"]["source"], "structured")
        self.assertEqual([ref["kind"] for ref in stored["primary"]["evidence"]["refs"]], ["run_result"])
        self.assertEqual(stored["basis"]["evidence_tokens"], [])


class MigrationTargetGuardTests(TestCase):
    def test_test_process_rejects_foreign_operation_schema_before_connect(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        for operation_schema in ("public", "other_workspace"):
            with self.subTest(operation_schema=operation_schema), patch.dict(os.environ, {
                "TURB_DB_SCHEMA": "test_synthetic_scope", "OPERATION_TASK_DB_SCHEMA": operation_schema,
            }), patch.object(common, "_connect", side_effect=AssertionError("测试不得打开此连接")):
                with self.assertRaisesRegex(RuntimeError, "OPERATION_TASK_DB_SCHEMA"):
                    migrate("apply")


class FinalEvidenceSourceTests(TestCase):
    def test_only_events_retained_by_normalization_support_failure_event_sources(self):
        from unittest.mock import Mock
        from core.storage.operations.diagnostics import prepare_diagnostic_cur

        run = {"id": 15, "task_id": 13, "run_uuid": "run-15", "execution_id": "exec-15",
               "source_system": "native_operations", "status": "failed", "completed_at": None}
        event_ref = {"kind": "event", "event_id": "17", "event_uuid": "event-17", "run_id": "15"}
        result_ref = {"kind": "run_result", "run_id": "15", "execution_id": "exec-15"}
        token = "17:" + "a" * 32

        for state, primary_source, secondary_source in (
            ("success", "failure_event", "legacy_event"),
            ("success", "legacy_event", "failure_event"),
            ("failed", "failure_event", "legacy_event"),
        ):
            with self.subTest(state=state, primary_source=primary_source):
                cursor = Mock()
                cursor.fetchone.return_value = {"token": "b" * 32, "task_type": "twofa_setup",
                                               "attempt_id": None, "summary": {}, "error_message": None}
                cursor.fetchall.return_value = [{
                    "id": 17, "task_id": 13, "run_id": 15, "event_uuid": "event-17", "stage": "network",
                    "event_type": f"stage.{state}", "error_code": None, "message": "已记录步骤结果",
                    "detail": {"execution_id": "exec-15"}, "token": token,
                }]
                observation = {
                    "primary": {"reason_code": "internal.storage", "evidence": {
                        "source": primary_source, "refs": [event_ref, result_ref]}},
                    "issues": [{"reason_code": "twofa_prior_activation_unconfirmed", "evidence": {
                        "source": secondary_source, "refs": [event_ref, result_ref]}}],
                }
                diagnostic = prepare_diagnostic_cur(cursor, run=run, observation=observation, legacy={})
                for issue, code, source in (
                    (diagnostic["primary"], "internal.storage", primary_source),
                    (diagnostic["issues"][0], "twofa_prior_activation_unconfirmed", secondary_source),
                ):
                    self.assertEqual(issue["reason_code"], code)
                    refs = [ref["kind"] for ref in issue["evidence"]["refs"]]
                    self.assertEqual(refs, ["run_result"] if state == "success" else ["event", "run_result"])
                    self.assertEqual(issue["evidence"]["source"], "structured" if state == "success" else source)
                self.assertEqual(diagnostic["origin"], "structured")
                self.assertEqual(diagnostic["basis"]["evidence_tokens"], [] if state == "success" else [token])
