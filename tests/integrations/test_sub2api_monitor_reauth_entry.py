"""巡检单条续接固定原凭据目标，拒绝静默退回账号级工作区。"""
from unittest import TestCase
from unittest.mock import patch

from core.codex.workspace_policy import CodexWorkspaceError
from core.integrations.sub2api import monitor, monitor_repairs
from core.operations.diagnostics import validate_observation
from core.operations.diagnostics.adapters.codex import ScanObservation


class Sub2ApiMonitorReauthEntryTests(TestCase):
    def test_single_entry_passes_verified_target_to_existing_oauth_submission(self):
        reference = {"credential_id": 293, "email": "fixture@example.test", "workspace_id": "fixture-team",
                     "user_id": "fixture-member", "kind": "team"}
        account = {"id": 2010, "email": reference["email"]}
        state = {"remote_account_ids": [329]}
        summary = {"reasons": {}, "reauth_queued": 0}
        with (
            patch.object(monitor, "_automatic_login_ready", return_value=True),
            patch.object(monitor, "_save", return_value=state),
            patch.object(monitor_repairs, "selected_target", return_value=reference),
            patch.object(monitor.operation_service, "enqueue_oauth", return_value={"accepted": True}) as enqueue,
        ):
            monitor._start_reauth("fixture-backend", account, state, "fixture-generation", summary)
        enqueue.assert_called_once_with(2010, trigger="sub2api_monitor", remote_account_ids=[329],
                                       backend_identity="fixture-backend", selected_credential_target=reference)
        self.assertEqual(1, summary["reauth_queued"])

    def test_changed_reference_stops_before_oauth_and_records_visible_subject(self):
        observer = ScanObservation("sub2api")
        token = monitor.diagnostics.current_scan.set(observer)
        summary = {"reasons": {}, "reauth_queued": 0}
        try:
            with (
                patch.object(monitor, "_automatic_login_ready", return_value=True),
                patch.object(monitor, "_cool") as cool,
                patch.object(monitor_repairs, "selected_target", side_effect=CodexWorkspaceError(
                    "codex_workspace_mismatch", "测试目标变化")),
                patch.object(monitor.operation_service, "enqueue_oauth") as enqueue,
            ):
                monitor._start_reauth("fixture-backend", {"id": 2010}, {"remote_account_ids": [329]},
                                      "fixture-generation", summary)
        finally:
            monitor.diagnostics.current_scan.reset(token)
        enqueue.assert_not_called()
        self.assertEqual("waiting_manual", cool.call_args.kwargs["stage"])
        diagnostic = validate_observation(observer.finish(summary))
        self.assertEqual("sub2api_credential_identity_mismatch", diagnostic["issues"][0]["reason_code"])
        self.assertEqual("账号 #2010 · Sub2API #329",
                         diagnostic["aggregate"]["reason_groups"][0]["samples"][0]["summary"])
