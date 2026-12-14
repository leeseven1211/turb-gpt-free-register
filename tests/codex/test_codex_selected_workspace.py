"""凭证列表补跑固定原工作区和成员，涵盖批量受理和 worker 预检。"""
import base64
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from core import account_task_store
from core.codex import bulk_submission, oauth, operation_service
from core.codex.workspace_policy import workspace_target_scope
from core.operations import run_log, task_gateway
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import other_records
from tests.storage_support import integration_record_reads
from tests.storage_support import integration_lifecycle
from tests.storage_support import integration_private_facts


EMAIL = "selected-member@example.test"
MEMBER = "selected-user"
TEAM = "selected-team"
PERSONAL = "selected-personal"
TEAM_FILENAME = f"codex-{EMAIL}-team.json"
PERSONAL_FILENAME = f"codex-{EMAIL}-free.json"
TARGET_KEY = "selected_credential_target"


def credential(workspace=TEAM, *, email=EMAIL, user=MEMBER, generation=1, plan=None):
    plan = plan or ("free" if workspace == PERSONAL else "team")
    auth = {"chatgpt_account_id": workspace, "chatgpt_user_id": user, "chatgpt_plan_type": plan}
    claims = {"email": email, "https://api.openai.com/auth": auth, "iat": generation}
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return {
        "filename": PERSONAL_FILENAME if workspace == PERSONAL else TEAM_FILENAME,
        "email": email,
        "plan": plan,
        "account_id": workspace,
        "content": {
            "email": email, "account_id": workspace, "access_token": f"e30.{payload}.synthetic",
            "refresh_token": f"private-refresh-{generation}",
        },
    }


class CodexSelectedWorkspaceTests(PostgresTestCase):
    def setUp(self):
        self.account_id = other_records.create_account( {
            "email": EMAIL, "codex_status": "success", "codex_credential_state": "valid",
            "chatgpt_session": json.dumps({"account": {"id": PERSONAL, "structure": "personal"}}),
        })
        self.team_id = other_records.create_codex_credential( credential())
        self.personal_id = other_records.create_codex_credential( credential(PERSONAL))
        for context in (
            patch.object(task_gateway, "notify_dispatch"),
            patch.object(operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(operation_service, "_deployment_unavailable", return_value=None),
            patch.object(operation_service, "_feature_ready", return_value=(True, "")),
        ):
            self.enterContext(context)
        log_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", log_root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        integration_lifecycle.initialize_legacy_task_store()
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        install_native_settlement_fixture(self)

    def submit(self, *filenames, **kwargs):
        return bulk_submission.submit_reauthorization(filenames=filenames, **kwargs)

    def execute(self, run_id, *, authorize_side_effect=None):
        route = Mock(proxy_url=None, provider="synthetic", mode="direct", region="")
        route.public_dict.return_value = {"network_route": "test-direct"}
        with (
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route) as self.acquire,
            patch.object(oauth, "run_codex_oauth", side_effect=authorize_side_effect, return_value={
                "ok": False, "status": "failed", "message": "指定工作区不可用",
                "cause_code": "codex_workspace_missing",
            }) as self.authorize,
        ):
            operation_service._execute_run(run_id)
            self.settlement_fixture.wait_for_run_released(run_id)
        return integration_private_facts.operations_store_get_run(run_id)

    def test_team_filename_freezes_original_credential_and_survives_token_rotation(self):
        from webui.app import create_app

        client = create_app(auth_code="synthetic").test_client()
        with patch("webui.routes.codex_routes.operations._feature_unavailable", return_value=None):
            response = client.post(
                "/api/codex/retry-bulk",
                json={"filenames": [TEAM_FILENAME], TARGET_KEY: {"workspace_id": PERSONAL}},
                headers={"X-Auth-Code": "synthetic"},
            )
        self.assertEqual(response.status_code, 202)
        started = response.json["started"][0]
        task_id, run_id = int(started["task_id"]), int(started["run_id"])
        expected = {
            "credential_id": self.team_id, "workspace_id": TEAM, "kind": "team",
            "email": EMAIL, "user_id": MEMBER,
        }
        for row in (integration_private_facts.operations_store_get_task(task_id), integration_private_facts.operations_store_get_run(run_id)):
            self.assertEqual(row["data"].get(TARGET_KEY), expected)
            self.assertNotIn("private-refresh", json.dumps(row["data"]))
            self.assertNotIn("access_token", json.dumps(row["data"]))

        rotated = credential(email=EMAIL.upper(), generation=2)
        other_records.update_codex_credential( self.team_id, rotated)
        with patch("core.codex.workspace_target.resolve_workspace_target") as resolve:
            run = self.execute(run_id)
        resolve.assert_not_called()
        self.assertEqual(self.authorize.call_args.kwargs["workspace_target"], {
            "kind": "team", "workspace_id": TEAM, "user_id": MEMBER,
        })
        self.assertEqual(run["result_summary"]["cause_code"], "codex_workspace_missing")
        self.assertEqual(other_records.snapshot_codex_credential( self.team_id)["content"], rotated["content"])
        self.assertEqual(other_records.snapshot_codex_credential( self.personal_id)["content"], credential(PERSONAL)["content"])

    def test_mixed_spaces_for_same_account_are_all_skipped(self):
        result = self.submit(TEAM_FILENAME, PERSONAL_FILENAME, account_ids=[self.account_id])
        self.assertEqual(result["started_count"], 0)
        self.assertCountEqual(
            [(item.get("filename"), item["reason_code"]) for item in result["skipped"]],
            [
                (None, "codex_workspace_ambiguous"),
                (TEAM_FILENAME, "codex_workspace_ambiguous"),
                (PERSONAL_FILENAME, "codex_workspace_ambiguous"),
            ],
        )

    def test_duplicate_rows_for_same_identity_use_first_explicit_credential(self):
        duplicate = {**credential(), "filename": "codex-synthetic-duplicate.json"}
        other_records.create_codex_credential( duplicate)
        result = self.submit(TEAM_FILENAME, duplicate["filename"], account_ids=[self.account_id])
        self.assertEqual(result["started_count"], 1)
        self.assertEqual(result["skipped"], [])
        started = result["started"][0]
        self.assertEqual(started["filename"], TEAM_FILENAME)
        self.assertEqual(integration_private_facts.operations_store_get_run(started["run_id"])["data"].get(TARGET_KEY, {}).get("credential_id"), self.team_id)

    def test_unconfirmed_workspace_is_skipped_without_an_implicit_account_target(self):
        other_records.update_codex_credential( self.team_id, credential(workspace=""))
        result = self.submit(TEAM_FILENAME, account_ids=[self.account_id])
        self.assertEqual(result["started_count"], 0)
        self.assertEqual([item["reason_code"] for item in result["skipped"]], ["codex_workspace_unconfirmed"])

    def test_selected_credential_identity_conflict_is_skipped(self):
        conflicting = credential()
        conflicting["content"]["email"] = "other@example.test"
        other_records.update_codex_credential( self.team_id, conflicting)
        result = self.submit(TEAM_FILENAME)
        self.assertEqual(result["started_count"], 0)
        self.assertEqual(result["skipped"][0]["reason_code"], "codex_workspace_mismatch")

    def test_same_filename_cannot_replace_deleted_original_credential(self):
        run_id = self.submit(TEAM_FILENAME)["started"][0]["run_id"]
        integration_record_reads.remove_codex_credentials( [self.team_id])
        replacement = other_records.create_codex_credential( credential())
        self.assertNotEqual(self.team_id, replacement)

        run = self.execute(run_id)

        self.assertEqual(run["status"], "failed")
        self.assertEqual(run["result_summary"]["cause_code"], "codex_workspace_missing")
        self.acquire.assert_not_called()
        self.authorize.assert_not_called()

    def test_changed_workspace_email_or_member_fails_before_network(self):
        for replacement in (
            credential("new-team"), credential(email="other@example.test"), credential(user="other-user"),
        ):
            with self.subTest(replacement=replacement["content"]["email"], workspace=replacement["account_id"]):
                other_records.update_codex_credential( self.team_id, credential())
                run_id = self.submit(TEAM_FILENAME)["started"][0]["run_id"]
                other_records.update_codex_credential( self.team_id, replacement)

                run = self.execute(run_id)

                self.assertEqual(run["status"], "failed")
                self.assertEqual(run["result_summary"]["cause_code"], "codex_workspace_mismatch")
                self.acquire.assert_not_called()
                self.authorize.assert_not_called()

    def test_changed_kind_fails_before_network(self):
        run_id = self.submit(TEAM_FILENAME)["started"][0]["run_id"]
        other_records.update_codex_credential( self.team_id, credential(plan="free"))

        run = self.execute(run_id)

        self.assertEqual(run["status"], "failed")
        self.assertEqual(run["result_summary"]["cause_code"], "codex_workspace_mismatch")
        self.acquire.assert_not_called()
        self.authorize.assert_not_called()

    def test_final_token_for_different_selected_member_cannot_save_or_sync(self):
        def authorize(email, **options):
            wrong_member = credential(user="other-user")["content"]
            wrong_member["chatgpt_user_id"] = MEMBER
            with workspace_target_scope(options["workspace_target"]):
                return oauth._remote_callback_result(
                    source="sub2", email=email, callback_url="http://localhost:1455/auth/callback",
                    auth_url="https://auth.example.test", state="synthetic",
                    submit_payload={"auth_json": wrong_member},
                )

        with (
            patch.object(operation_service, "_config_snapshot", return_value={
                "oauth_driver": "protocol", "auto_upload_sub2api": True,
            }),
            patch("core.db.save_codex_credential_record") as save,
            patch("core.codex.sub2api_sync.sync_confirmed_credential", return_value={
                "status": "success", "uploaded": True,
            }) as sync,
        ):
            run_id = self.submit(TEAM_FILENAME)["started"][0]["run_id"]
            run = self.execute(run_id, authorize_side_effect=authorize)

        save.assert_not_called()
        sync.assert_not_called()
        self.assertEqual(run["result_summary"]["cause_code"], "codex_workspace_mismatch")

    def test_invalid_explicit_target_does_not_use_legacy_account_resolution(self):
        task = integration_private_facts.operations_store_create_runtime_task(
            task_type="codex_retry", account_id=self.account_id, email=EMAIL, data={TARGET_KEY: None},
        )
        run = self.execute(task["run"]["id"])
        self.assertEqual(run["status"], "failed")
        self.assertEqual(run["result_summary"]["cause_code"], "codex_workspace_unconfirmed")
        self.acquire.assert_not_called()
        self.authorize.assert_not_called()

    def test_account_only_submission_keeps_ordinary_workspace_resolution(self):
        started = self.submit(account_ids=[self.account_id])["started"][0]
        task = operations.get_task(started["task_id"])
        self.assertNotIn(TARGET_KEY, task["data"])

        self.execute(started["run_id"])

        self.assertEqual(self.authorize.call_args.kwargs["workspace_target"], {
            "kind": "personal", "workspace_id": PERSONAL,
        })
