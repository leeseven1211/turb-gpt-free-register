"""巡检重授权保留已选凭据的工作区，并复用执行前身份复核。"""
from unittest import TestCase
from unittest.mock import patch

from core.codex import operation_service, reauthorization_target
from core.codex.workspace_policy import CodexWorkspaceError
from core.integrations.sub2api import monitor_collections
from core.operations.diagnostics import validate_observation
from core.operations.diagnostics.adapters import codex as diagnostics
from core.storage import sub2api, sub2api_monitor
from tests.storage_support import integration_lifecycle, integration_private_facts, record_fixtures
from tests.support_pg import PostgresTestCase


EMAIL = "precise-monitor@example.test"
TARGET_KEY = reauthorization_target.TARGET_KEY


class Sub2ApiPreciseReauthTests(PostgresTestCase):
    def setUp(self):
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        sub2api.init()
        self.backend = "precise-reauth-backend"
        self.account_id = record_fixtures.create_account({
            "email": EMAIL, "extra_json": {"account_password": "fixture-password"},
        })
        self.account = {"id": self.account_id, "email": EMAIL}
        self.content = {"email": EMAIL, "account_id": "team-workspace", "user_id": "same-member",
                        "access_token": "fixture-team-access", "refresh_token": "fixture-team-refresh"}
        self.team_id = record_fixtures.create_codex_credential({
            "filename": "precise-team.json", "email": EMAIL, "plan": "team", "content": self.content,
        })
        record_fixtures.create_codex_credential({
            "filename": "precise-free.json", "email": EMAIL, "plan": "free",
            "content": {**self.content, "account_id": "personal-workspace", "access_token": "fixture-free-access"},
        })
        self.expected = {"credential_id": self.team_id, "email": EMAIL, "kind": "team",
                         "workspace_id": "team-workspace", "user_id": "same-member"}
        self.state = {"remote_account_ids": [329], "source_credential": {
            "credential_id": self.team_id, "email": EMAIL, "account_id": "team-workspace",
            "user_id": "same-member", "targets": [329],
        }}
        for scope in (
            patch.object(operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(operation_service, "_deployment_unavailable", return_value=None),
            patch.object(operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(operation_service, "_dispatch"),
            patch.object(monitor_collections.task_gateway, "notify_dispatch"),
        ):
            self.enterContext(scope)

    def _flush(self, state=None):
        facts = sub2api_monitor.snapshot(self.backend, [self.account_id])
        scan = monitor_collections.Scan(self.backend, {self.account_id: self.account}, facts)
        scan.start_reauth(self.account, self.state if state is None else state,
                          sub2api.credential_generation(self.content))
        summary = {"reauth_queued": 0, "reasons": {}}
        scan.flush(summary, include_retries=False, now=1000.0, cooldown=300.0)
        return summary, sub2api.get_repair(self.backend, self.account_id)

    def test_collection_persists_team_target_when_same_email_has_personal_credential(self):
        summary, state = self._flush()
        self.assertEqual(1, summary["reauth_queued"])
        run = integration_private_facts.operations_store_get_run(state["run_id"])
        self.assertEqual(self.expected, run["data"].get(TARGET_KEY))
        self.assertEqual({"backend_identity": self.backend, "remote_account_ids": [329]},
                         run["data"]["sub2api_targets"])
        self.assertNotIn("fixture-team-access", str(run["data"]))
        self.assertNotIn("fixture-team-refresh", str(run["data"]))

    def test_worker_target_recheck_refuses_workspace_changed_after_collection_submission(self):
        _, state = self._flush()
        run = integration_private_facts.operations_store_get_run(state["run_id"])
        record_fixtures.update_codex_credential(self.team_id, {
            "content": {**self.content, "account_id": "changed-workspace"},
        })
        with self.assertRaises(CodexWorkspaceError) as raised:
            reauthorization_target.resolve_reauthorization_target(run["data"], self.account, EMAIL)
        self.assertEqual("codex_workspace_mismatch", raised.exception.code)

    def test_collection_rejects_snapshot_conflict_before_creating_child(self):
        state = {**self.state, "source_credential": {
            **self.state["source_credential"], "user_id": "another-member",
        }}
        observer = diagnostics.ScanObservation("sub2api")
        scope = diagnostics.current_scan.set(observer)
        try:
            summary, saved = self._flush(state)
        finally:
            diagnostics.current_scan.reset(scope)
        self.assertEqual(0, summary["reauth_queued"])
        self.assertEqual(1, summary["reasons"]["sub2api_credential_identity_mismatch"])
        self.assertEqual("waiting_manual", saved["stage"])
        self.assertIsNone(saved.get("task_id"))
        diagnostic = validate_observation(observer.finish(summary))
        self.assertEqual("sub2api_credential_identity_mismatch", diagnostic["issues"][0]["reason_code"])
        sample, = diagnostic["aggregate"]["reason_groups"][0]["samples"]
        self.assertEqual({"kind": "run_result", "summary": f"账号 #{self.account_id} · Sub2API #329"}, sample)
        self.assertNotIn(EMAIL, str(sample))

    def test_single_submission_persists_existing_selected_target_contract(self):
        result = operation_service.enqueue_oauth(
            self.account_id, remote_account_ids=[329], backend_identity=self.backend,
            selected_credential_target=self.expected,
        )
        self.assertTrue(result["accepted"])
        run = integration_private_facts.operations_store_get_run(result["run_id"])
        self.assertEqual(self.expected, run["data"].get(TARGET_KEY))


class Sub2ApiReauthReferenceCompatibilityTests(TestCase):
    def test_existing_account_level_oauth_does_not_add_implicit_target(self):
        with (
            patch.object(operation_service.db, "get_account", return_value={"id": 12, "email": EMAIL}),
            patch.object(operation_service, "submit", return_value={"accepted": True}) as submit,
        ):
            operation_service.enqueue_oauth(12, remote_account_ids=[329], backend_identity="original")
        self.assertNotIn(TARGET_KEY, submit.call_args.kwargs)
