"""巡检跳过账号的有界主体证据，避免只记录看不到归属的计数。"""
from unittest import TestCase
from unittest.mock import patch

from core.integrations.sub2api import monitor
from core.operations.diagnostics import validate_observation
from core.operations.diagnostics.adapters.codex import ScanObservation


class Sub2ApiScanSubjectTests(TestCase):
    def test_identity_conflict_records_account_and_remote_target_without_child_task(self):
        observer = ScanObservation("sub2api")
        scope = monitor.diagnostics.current_scan.set(observer)
        summary = {"group_ids": [16], "reasons": {}}
        account = {"id": 2010, "email": "scan-subject@example.test"}
        credential = {"id": 293, "email": account["email"], "content": {"access_token": "fixture-secret"}}
        try:
            with (
                patch.object(monitor.repair_store, "get_repair", return_value={}),
                patch.object(monitor.repair_store, "list_jobs", return_value=[]),
                patch.object(monitor.db, "account_is_deactivated", return_value=False),
                patch.object(monitor.monitor_ownership, "select_credential", return_value=None),
            ):
                monitor._process("fixture-backend", account, [credential], [{"id": 329}], summary)
        finally:
            monitor.diagnostics.current_scan.reset(scope)

        diagnostic = validate_observation(observer.finish(summary, stage="sub2api_repair"))
        self.assertIsNone(diagnostic["primary"])
        self.assertEqual("sub2api_credential_identity_mismatch", diagnostic["issues"][0]["reason_code"])
        group, = diagnostic["aggregate"]["reason_groups"]
        self.assertEqual(1, group["count"])
        self.assertEqual([{"kind": "run_result", "summary": "账号 #2010 · Sub2API #329"}], group["samples"])
        self.assertEqual([], diagnostic["related_causes"])
        self.assertNotIn("fixture-secret", str(diagnostic))
        self.assertNotIn(account["email"], str(diagnostic))

    def test_subject_samples_are_bounded_deduplicated_and_validate_public_ids(self):
        observer = ScanObservation("sub2api")
        for index in range(1, 15):
            observer.account("sub2api_credential_identity_mismatch", account_id=index,
                             remote_ids=[index + 100, "unsafe-email@example.test", -1, True])
        observer.account("sub2api_credential_identity_mismatch", account_id=1, remote_ids=[101])
        observer.account("sub2api_credential_identity_mismatch", account_id="invalid", remote_ids=[329])
        diagnostic = validate_observation(observer.finish({
            "reasons": {"sub2api_credential_identity_mismatch": 14},
        }))
        samples = diagnostic["aggregate"]["reason_groups"][0]["samples"]
        self.assertEqual(5, len(samples))
        self.assertEqual(len(samples), len({item["summary"] for item in samples}))
        self.assertNotIn("unsafe-email", str(samples))

    def test_routine_waiting_does_not_become_a_failure_issue(self):
        observer = ScanObservation("sub2api")
        for code in ("account_busy", "cooldown", "repair_in_progress"):
            observer.account(code, account_id=2010, remote_ids=[329])
        diagnostic = validate_observation(observer.finish({"reasons": {"cooldown": 1}}))
        self.assertEqual([], diagnostic["issues"])
        self.assertEqual([], diagnostic["aggregate"]["reason_groups"][0]["samples"])
