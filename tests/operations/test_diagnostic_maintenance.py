"""历史诊断预览、完整清单提交和旧批量框架的事务接缝。"""
from tests.storage_support import internal_diagnostic_probes as probes
from unittest import TestCase
from unittest.mock import patch, MagicMock

from core.operations import bulk_mutation_worker as worker


class DiagnosticCommandTransactionTests(TestCase):
    def test_existing_transaction_owns_command_and_dispatch(self):
        definitions = dict(worker._DEFINITIONS)
        self.addCleanup(lambda: (worker._DEFINITIONS.clear(), worker._DEFINITIONS.update(definitions)))
        worker.register_bulk_mutation_definition("task_diagnostic_correct", parameter_allowlist=("manifest_id",), chunk_size=100)
        connection = MagicMock()
        with patch.object(worker.commands, "init"), \
             patch.object(worker.commands, "create_command", return_value=({"id": 12}, False)) as create, \
             patch.object(worker.commands, "attach_task") as attach, \
             patch.object(worker.task_gateway, "submit_durable_operation", return_value={"accepted": True, "task_id": 22}) as durable, \
             patch.object(worker.task_gateway, "notify_dispatch") as dispatch, \
             patch.object(worker.task_gateway, "_operation") as operation:
            result = worker.submit_bulk_mutation("task_diagnostic_correct", ["10"], {"manifest_id": "8"},
                idempotency_key="manifest-test", trigger="test", conn=connection)
        self.assertEqual(result["command_id"], 12)
        self.assertIs(create.call_args.kwargs["conn"], connection)
        from core.storage.operations.submission import SubmissionWork
        self.assertIsInstance(durable.call_args.kwargs["conn"], SubmissionWork)
        self.assertIs(attach.call_args.kwargs["conn"], connection)
        operation.return_value._connect.assert_not_called()
        dispatch.assert_not_called()


class DiagnosticManifestContractTests(TestCase):
    def test_manifest_validation_rejects_modified_content_and_duplicate_runs(self):
        from core.operations import diagnostic_maintenance as maintenance
        self.assertTrue(callable(maintenance.preview_diagnostics))
        for value in ({}, {"version": 1, "batch_key": "x", "entries": [{"run_id": "1"}, {"run_id": "1"}]}):
            with self.assertRaises(ValueError):
                maintenance.validate_manifest(value)

    def test_manifest_archive_preserves_controlled_fingerprints(self):
        from core.operations import diagnostic_maintenance as maintenance, retention
        from core.operations.diagnostics import normalize_diagnostic
        diagnostic = normalize_diagnostic(context={"task_type": "twofa_setup", "task_id": 1, "run_id": 2,
            "run_uuid": "r2", "status": "failed", "source_token": "a" * 32},
            observation=None, evidence=[], legacy={})
        proposal = {"run_id": "2", "run_uuid": "r2", "task_uuid": "t1", "execution_id": None,
            "terminal_status": "failed", "expected_revision": 0, "expected_source_token": "a" * 32,
            "expected_evidence_tokens": [], "before_diagnostic": None, "after_diagnostic": diagnostic,
            "rule_id": "historical_normalize", "rule_version": 1, "reason": "历史规范化", "batch_key": "archive",
            "rule_context": {}, "mode": "normalize", "rule_input_fingerprint": "b" * 32}
        manifest = maintenance._manifest([{"proposal": proposal, "classification": "evidence_missing",
            "input_fingerprint": "b" * 32}], "archive", "normalize")
        self.assertEqual(retention._archive_scrub({"manifest": manifest}), {"manifest": manifest})

    def test_only_controlled_manifest_can_bypass_archive_redaction(self):
        from core.operations import retention
        value = {"version": 1, "batch_key": "bad", "mode": "normalize", "entries": [],
                 "digest": "invalid", "access_token": "secret-value"}
        self.assertNotIn("access_token", retention._archive_scrub(value))

    def test_malformed_manifest_types_raise_request_error(self):
        from core.operations import diagnostic_maintenance as maintenance
        for field, invalid in (("mode", []), ("entries", {}), ("batch_key", []), ("version", True)):
            value = {"version": 1, "mode": "normalize", "entries": [{}], "batch_key": "x", "digest": "x"}
            value[field] = invalid
            with self.subTest(field=field), self.assertRaises(ValueError):
                maintenance.validate_manifest(value)


class DiagnosticMaintenanceSourceTests(TestCase):
    def test_native_maintenance_reader_never_mentions_absent_legacy_tables(self):
        from core.storage.operations import diagnostic_maintenance as storage

        run = {"id": 12, "task_id": 8, "source_system": "native_operations", "task_type": "twofa_setup",
               "attempt_id": None, "result_summary": {}, "error_message": "本地写回失败",
               "effective_summary": {}, "effective_message": "本地写回失败", "diagnostic_check": {"state": "ready"}}
        cur = MagicMock()
        queries = []
        def execute(sql, params=None):
            queries.append(sql)
            if '"account_action_tasks"' in sql or '"registration_jobs"' in sql:
                raise RuntimeError("不存在可选旧来源表")
            cur.fetchone.return_value = ({"relation": None, "has_identity": False}
                                        if "to_regclass" in sql else run)
        cur.execute.side_effect = execute
        result = probes.maintenance_run(cur, "12", lock=True)
        self.assertEqual(result, run)
        self.assertTrue(any(probes.locks_diagnostic_run(sql) for sql in queries))
        self.assertFalse(any("to_regclass" in sql for sql in queries))

    def test_missing_run_does_not_inspect_legacy_sources(self):
        from core.storage.operations import diagnostic_maintenance as storage

        cur = MagicMock()
        cur.fetchone.return_value = None
        self.assertIsNone(probes.maintenance_run(cur, "12"))
        self.assertEqual(cur.execute.call_count, 1)
