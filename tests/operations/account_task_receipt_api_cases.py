"""账号请求回执、重放与幂等受理回归。"""
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from unittest.mock import patch
from core import operation_task_store
from core.accounts.liveness import service as live_check_service
from webui import app as webui_app
from webui.app import create_app
from tests.storage_support import record_fixtures


class AccountReceiptApiCases:
    def test_account_receipts_recover_first_runs_for_all_supported_submission_routes(self):
        ids = record_fixtures.seed_accounts([
            {"email": f"receipt-{index}@example.test", "access_token": "saved-token",
             "email_source": source}
            for index, source in enumerate([
                "cloudflare", "cloudflare", "cloudflare", "cloudflare",
                "icloud_hide", "icloud_hide", "cloudflare",
            ])
        ])
        operation_task_store.init()
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        actions = [
            ("/api/accounts/check-live-bulk", {"account_ids": [ids[0], ids[6]]}, 2),
            ("/api/accounts/refresh-token-bulk", {"account_ids": [ids[1]]}, 1),
            ("/api/accounts/check-plan", {"account_id": ids[2]}, 1),
            ("/api/accounts/check-plan-bulk", {"account_ids": [ids[3]]}, 1),
            (f"/api/accounts/{ids[6]}/check-deactivation-mail", None, 1),
            ("/api/accounts/check-deactivation-mail-bulk", {"account_ids": ids[4:6]}, 1),
        ]
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch("core.operations.task_gateway.notify_dispatch"),
        ):
            for path, payload, run_count in actions:
                with self.subTest(path=path):
                    headers = {"X-Account-Request-Key": str(uuid.uuid4())}
                    before = client.get("/api/accounts/operation-receipt", headers=headers)
                    self.assertEqual(200, before.status_code)
                    self.assertEqual({"ok": True, "found": False, "items": []}, before.get_json())

                    sent = client.post(path, headers=headers, json=payload)
                    self.assertEqual(202, sent.status_code)
                    body = sent.get_json()
                    submitted = body["started"] if isinstance(body.get("started"), list) else [body]
                    self.assertTrue(submitted, body)
                    expected = [
                        {"task_id": str(task_id), "run_id": str(run_id)}
                        for task_id, run_id in sorted({(item["task_id"], item["run_id"]) for item in submitted})
                    ]
                    self.assertEqual(run_count, len(expected))
                    receipt = client.get("/api/accounts/operation-receipt", headers=headers)
                    self.assertEqual(200, receipt.status_code)
                    self.assertEqual({"ok": True, "found": True, "items": expected}, receipt.get_json())
                    self.assertEqual("no-store", receipt.headers["Cache-Control"])


    def test_account_receipt_stays_with_original_run_after_task_retry(self):
        account_id, = record_fixtures.seed_accounts([
            {"email": "receipt-retry@example.test", "access_token": "saved-token"},
        ])
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        headers = {"X-Account-Request-Key": "ffffffff-ffff-4fff-8fff-ffffffffffff"}
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch("core.operations.task_gateway.notify_dispatch"),
        ):
            sent = client.post("/api/accounts/check-plan", json={"account_id": account_id}, headers=headers)
            self.assertEqual(202, sent.status_code)
            original = sent.get_json()
            operation_task_store.finish_run(original["run_id"], status="failed", error="测试重跑")
            retried = operation_task_store.retry_runtime_task(original["task_id"])
            receipt = client.get("/api/accounts/operation-receipt", headers=headers)
        self.assertNotEqual(original["run_id"], retried["id"])
        self.assertEqual(
            [{"task_id": str(original["task_id"]), "run_id": str(original["run_id"])}],
            receipt.get_json()["items"],
        )


    def test_account_receipt_does_not_report_a_rejected_busy_claim(self):
        account_id, = record_fixtures.seed_accounts([
            {"email": "receipt-busy@example.test", "access_token": "saved-token",
             "live_check_status": "queued", "live_check_queued_at": datetime.now().isoformat()},
        ])
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        headers = {"X-Account-Request-Key": uuid.uuid4().hex}
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch("core.operations.task_gateway.notify_dispatch"),
        ):
            response = client.post("/api/accounts/check-live-bulk", json={"account_ids": [account_id]}, headers=headers)
            receipt = client.get("/api/accounts/operation-receipt", headers=headers)
        self.assertEqual(202, response.status_code)
        self.assertEqual(0, response.get_json()["started_count"])
        self.assertEqual(1, response.get_json()["busy_count"])
        self.assertEqual({"ok": True, "found": False, "items": []}, receipt.get_json())


    def test_account_request_replay_after_finish_keeps_original_run_and_accepts_new_key(self):
        ids = record_fixtures.seed_accounts([
            {"email": f"receipt-replay-{i}@example.test", "access_token": "saved-token", "email_source": source}
            for i, source in enumerate(("cloudflare", "cloudflare", "icloud_hide", "icloud_hide"))
        ])
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        actions = [
            ("/api/accounts/check-live-bulk", {"account_ids": [ids[0]]}, "live_check_status"),
            ("/api/accounts/refresh-token-bulk", {"account_ids": [ids[0]]}, "live_check_status"),
            ("/api/accounts/check-plan", {"account_id": ids[0]}, "plan_check_status"),
            (f"/api/accounts/{ids[1]}/check-deactivation-mail", None, "deactivation_mail_scan_status"),
            ("/api/accounts/check-deactivation-mail-bulk", {"account_ids": ids[2:]}, "deactivation_mail_scan_status"),
        ]
        headers = {"X-Account-Request-Key": str(uuid.uuid4())}
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch("core.operations.task_gateway.notify_dispatch"),
        ):
            for path, payload, status_field in actions:
                with self.subTest(path=path):
                    def send(request_headers, output=payload):
                        response = client.post(path, json=output, headers=request_headers)
                        self.assertEqual(202, response.status_code)
                        body = response.get_json()
                        return body["started"][0] if isinstance(body.get("started"), list) else body

                    account_id = ids[1] if payload is None else (
                        payload["account_ids"][0] if "account_ids" in payload else payload["account_id"]
                    )

                    def finish(run_id):
                        operation_task_store.finish_run(run_id, status="failed", error="测试完成")
                        record_fixtures.update_account(account_id, {status_field: "failed"})

                    original = send(headers)
                    finish(original["run_id"])
                    replay = send(headers, {"account_ids": ids[2:][::-1]} if path.endswith("mail-bulk") else payload)
                    self.assertEqual((original["task_id"], original["run_id"]), (replay["task_id"], replay["run_id"]))
                    self.assertEqual("failed", webui_app.db.get_account(account_id)[status_field])
                    renewed = send({"X-Account-Request-Key": str(uuid.uuid4())})
                    self.assertNotEqual(original["run_id"], renewed["run_id"])
                    finish(renewed["run_id"])


    def test_account_request_receipt_hides_deleted_task_but_fresh_key_can_submit(self):
        account_id, = record_fixtures.seed_accounts([
            {"email": "receipt-delete@example.test", "access_token": "saved-token"},
        ])
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        headers = {"X-Account-Request-Key": str(uuid.uuid4())}
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch("core.operations.task_gateway.notify_dispatch"),
        ):
            sent = client.post("/api/accounts/check-plan", json={"account_id": account_id}, headers=headers).get_json()
            operation_task_store.finish_run(sent["run_id"], status="failed", error="测试完成")
            record_fixtures.update_account(account_id, {"plan_check_status": "failed"})
            self.assertEqual(1, operation_task_store.delete_tasks([sent["task_id"]])["deleted_count"])
            receipt = client.get("/api/accounts/operation-receipt", headers=headers)
            fresh = client.post("/api/accounts/check-plan", json={"account_id": account_id},
                                headers={"X-Account-Request-Key": str(uuid.uuid4())})
        self.assertEqual({"ok": True, "found": False, "items": []}, receipt.get_json())
        self.assertEqual(202, fresh.status_code)
        self.assertNotEqual(sent["task_id"], fresh.get_json()["task_id"])


    def test_concurrent_keyed_plan_submissions_return_one_active_run(self):
        account_id, = record_fixtures.seed_accounts([
            {"email": "receipt-concurrent@example.test", "access_token": "saved-token"},
        ])
        app = create_app(auth_code="test-auth")
        headers = {"X-Auth-Code": "test-auth", "X-Account-Request-Key": str(uuid.uuid4())}

        def send():
            return app.test_client().post("/api/accounts/check-plan", json={"account_id": account_id}, headers=headers)

        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch("core.operations.task_gateway.notify_dispatch") as dispatch,
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            results = [pool.submit(send) for _ in range(2)]
            replies = [result.result(timeout=15) for result in results]
            dispatch.assert_called_once()
        self.assertEqual([202, 202], [reply.status_code for reply in replies])
        bodies = [reply.get_json() for reply in replies]
        self.assertEqual({False, True}, {body["reused"] for body in bodies})
        self.assertEqual(1, len({(body["task_id"], body["run_id"]) for body in bodies}))
        self.assertTrue(all(body["status"] == "queued" and not body["busy"] for body in bodies))


    def test_receipt_request_rejects_invalid_keys(self):
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        headers = {"X-Account-Request-Key": "%"}
        with patch("core.runtime.capabilities.require_feature", return_value=(True, "")):
            lookup = client.get("/api/accounts/operation-receipt", headers=headers)
            submission = client.post("/api/accounts/check-live-bulk", json={"account_ids": [1]}, headers=headers)
        self.assertEqual(400, lookup.status_code)
        self.assertEqual(400, submission.status_code)
