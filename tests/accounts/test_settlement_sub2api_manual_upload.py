"""单独保存的 Codex 凭证经原生任务上传和确认。"""

import os
from unittest.mock import patch

from core.integrations.sub2api import manual_upload
from core.operations import task_gateway
from core.storage import codex
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import record_fixtures
from tests.storage_support import account_record_access


class ManualSub2ApiUploadSettlementTests(PostgresTestCase):
    def setUp(self):
        operation.reset_ready()
        operation.init()
        self.filename = "codex-accountless@example.test-free.json"
        self.credential = {
            "email": "accountless@example.test",
            "account_id": "synthetic-workspace",
            "access_token": "fixture-at",
        }
        codex.save_codex_credential_record(self.filename, self.credential)

    def execute_upload(self, callback):
        settlement = install_native_settlement_fixture(self)
        manual_upload.register_handler()
        self.addCleanup(task_gateway.unregister_operation_handler, manual_upload.TASK_TYPE)
        with (
            patch.object(task_gateway, "notify_dispatch"),
            patch.object(manual_upload.client, "configured_backend_identity", return_value="fixture"),
            patch.object(
                manual_upload.client,
                "upload_configured_codex_oauth_credential",
                side_effect=lambda *args, **kwargs: callback(run_id),
            ) as upload,
        ):
            queued = manual_upload.queue_filenames([self.filename])
            self.assertEqual(1, queued["queued_count"])
            run_id = queued["queued"][0]["run_id"]
            self.assertIsNone(operation.get_run(run_id)["account_id"])
            result = task_gateway._execute_operation_handler(manual_upload.TASK_TYPE, run_id)
            settlement.wait_for_run_released(run_id)
        return result, operation.get_run(run_id), upload

    def test_accountless_upload_persists_remote_write_and_confirmation(self):
        def response(run_id):
            run = operation.get_run(run_id)
            self.assertEqual("started", run["data"]["remote_intent"]["receipt_state"])
            with self.assertRaisesRegex(PermissionError, "execution fence"):
                operation.record_remote_receipt(run_id, execution_id="old-worker", outcome="received")
            with self.assertRaisesRegex(ValueError, "action 与 intent 不匹配"):
                operation.record_remote_receipt(
                    run_id, execution_id=run["execution_id"], outcome="received", action="other-upload",
                )
            return {"status_code": 200, "sub2api_account_id": 71}

        result, run, upload = self.execute_upload(response)
        self.assertEqual("success", result["status"], result)
        upload.assert_called_once()
        self.assertEqual("success", run["status"])
        self.assertEqual("remote_write", run["data"]["remote_intent"]["kind"])
        self.assertEqual("confirmed", run["data"]["remote_intent"]["receipt_state"])
        saved = account_record_access.codex_snapshot_by_filename(self.filename)
        self.assertEqual(1, saved["exported_count"])
        self.assertEqual(1, saved["sub2_uploaded_count"])
        self.assertEqual(71, saved["sub2api_account_id"])

    def test_new_credential_generation_cannot_receive_previous_upload_confirmation(self):
        def response(_run_id):
            codex.save_codex_credential_record(self.filename, {
                **self.credential, "access_token": "next-generation",
            })
            return {"status_code": 200, "sub2api_account_id": 71}

        _result, run, upload = self.execute_upload(response)
        upload.assert_called_once()
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("local_commit_required", run["data"]["remote_intent"]["receipt_state"])
        saved = account_record_access.codex_snapshot_by_filename(self.filename)
        self.assertFalse(saved.get("sub2_uploaded_count"))
        self.assertIsNone(saved.get("sub2api_account_id"))

    def test_remote_writes_for_other_tasks_or_linked_accounts_still_require_lease(self):
        linked, = record_fixtures.seed_accounts([{"email": "linked@example.test"}])
        for kind, account_id in (("sub2api_sync", None), (manual_upload.TASK_TYPE, linked)):
            with self.subTest(kind=kind):
                created = operation.create_runtime_task(
                    task_type=kind, account_id=account_id,
                    email="linked@example.test" if account_id else self.credential["email"],
                )
                run_id = created["run"]["id"]
                claimed = operation.claim_run(run_id, execution_id="fixture", worker_pid=os.getpid())
                self.assertEqual("running", claimed["status"])
                with self.assertRaisesRegex(PermissionError, "必须持有账号 lease"):
                    operation.record_remote_intent(
                        run_id, execution_id="fixture", action=manual_upload.TASK_TYPE,
                    )
