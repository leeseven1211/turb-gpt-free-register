"""HME 批量扫描、别名写回、取消及恢复用例。"""
from __future__ import annotations

from unittest.mock import patch
from core import db
from core.storage import postgres as postgres_store
from core.accounts.deactivation import mail_scan as deactivation_mail_service
from core.accounts.deactivation import hme_scan
from core.accounts.deactivation import reporting
from core.email import forward_imap
from core.storage.operations import store as operation


class HmeGatewayCases:
    def test_hme_bulk_native_run_scans_two_aliases_once_and_fans_out_writeback(self):
        first_id = self._account("first@icloud.example", email_source="icloud_hide")
        second_id = self._account("second@icloud.example", email_source="icloud_hide")
        results = {
            "first@icloud.example": {
                "ok": True,
                "detected": False,
                "checked_at": "2026-09-14T12:00:00Z",
                "confidence": "none",
            },
            "second@icloud.example": {
                "ok": True,
                "detected": True,
                "checked_at": "2026-09-14T12:00:01Z",
                "received_at": "2026-09-14T11:59:00Z",
                "subject": "Account deactivated",
                "sender": "noreply@openai.com",
                "confidence": "high",
            },
        }
        with (
            patch.object(
                forward_imap,
                "scan_openai_deactivation",
                side_effect=AssertionError("HME aliases must use the bulk scanner"),
            ) as per_alias,
            patch.object(
                hme_scan,
                "scan_hme_deactivation_bulk",
                return_value=results,
            ) as bulk_scan,
            patch.object(
                deactivation_mail_service.account_task_store,
                "create_task",
                side_effect=AssertionError("native HME must not create legacy tasks"),
            ),
            patch.object(
                reporting,
                "TaskReporter",
                side_effect=AssertionError("native HME must use structured events"),
            ),
        ):
            submitted = deactivation_mail_service.enqueue_bulk(
                [first_id, second_id],
                trigger="manual_hme_bulk",
            )
            self.assertEqual(2, len(submitted["started"]))
            self.assertEqual(
                1,
                len({item["task_id"] for item in submitted["started"]}),
            )
            self.assertEqual(
                1,
                len({item["run_id"] for item in submitted["started"]}),
            )
            self.assertTrue(all(item["shared_scan"] for item in submitted["started"]))
            run_id = submitted["started"][0]["run_id"]
            self.assertEqual("queued", operation.get_run(run_id)["status"])
            result = self._run_native("deactivation_mail", run_id)

        bulk_scan.assert_called_once_with(
            ["first@icloud.example", "second@icloud.example"],
            lookback_days=deactivation_mail_service._LOOKBACK_DAYS,
        )
        per_alias.assert_not_called()
        self.assertEqual("success", result["status"])
        self.assertEqual("success", operation.get_run(run_id)["status"])
        first = db.get_account(first_id)
        second = db.get_account(second_id)
        self.assertEqual("success", first["deactivation_mail_scan_status"])
        self.assertEqual("success", second["deactivation_mail_scan_status"])
        self.assertFalse(first.get("deactivation_mail_detected", False))
        self.assertTrue(second.get("deactivation_mail_detected", False))
        self.assertEqual("high", second["deactivation_mail_confidence"])

    def test_hme_bulk_persists_and_scans_more_than_operation_list_limit(self):
        account_ids = [
            self._account(
                f"bulk-{index:03d}@icloud.example",
                email_source="icloud_hide",
            )
            for index in range(121)
        ]
        expected_emails = [f"bulk-{index:03d}@icloud.example" for index in range(121)]
        results = {
            email: {
                "ok": True,
                "detected": False,
                "checked_at": "2026-09-14T12:00:00Z",
                "confidence": "none",
            }
            for email in expected_emails
        }

        with patch.object(
            hme_scan,
            "scan_hme_deactivation_bulk",
            return_value=results,
        ) as bulk_scan:
            submitted = deactivation_mail_service.enqueue_bulk(
                account_ids,
                trigger="manual_hme_large_bulk",
            )
            self.assertEqual(121, len(submitted["started"]))
            self.assertEqual(1, len({item["run_id"] for item in submitted["started"]}))
            run_id = int(submitted["started"][0]["run_id"])
            run = operation.get_run(run_id)
            self.assertEqual(121, run["data"]["account_count"])
            self.assertEqual(
                [100, 21],
                [len(batch) for batch in run["data"]["account_batches"]],
            )

            result = self._run_native("deactivation_mail", run_id)

        bulk_scan.assert_called_once_with(
            expected_emails,
            lookback_days=deactivation_mail_service._LOOKBACK_DAYS,
        )
        self.assertEqual("success", result["status"])
        self.assertEqual("success", operation.get_run(run_id)["status"])
        self.assertTrue(all(
            db.get_account(account_id)["deactivation_mail_scan_status"] == "success"
            for account_id in account_ids
        ))

    def test_hme_bulk_partial_failure_writes_each_alias_and_fails_coordinator(self):
        first_id = self._account("partial-first@icloud.example", email_source="icloud_hide")
        second_id = self._account("partial-second@icloud.example", email_source="icloud_hide")
        with patch.object(
            hme_scan,
            "scan_hme_deactivation_bulk",
            return_value={
                "partial-first@icloud.example": {
                    "ok": True,
                    "detected": False,
                    "checked_at": "2026-09-14T12:01:00Z",
                },
                "partial-second@icloud.example": {
                    "ok": False,
                    "error": "alias index unavailable",
                },
            },
        ) as bulk_scan:
            submitted = deactivation_mail_service.enqueue_bulk(
                [first_id, second_id],
                trigger="manual_hme_partial",
            )
            result = self._run_native("deactivation_mail", submitted["started"][0]["run_id"])

        bulk_scan.assert_called_once()
        run = operation.get_run(submitted["started"][0]["run_id"])
        self.assertEqual("failed", result["status"])
        self.assertEqual("failed", run["status"])
        self.assertTrue(run["result_summary"]["partial_failure"])
        self.assertEqual(1, run["result_summary"]["failed_count"])
        self.assertEqual("success", db.get_account(first_id)["deactivation_mail_scan_status"])
        self.assertEqual("failed", db.get_account(second_id)["deactivation_mail_scan_status"])
        self.assertIn("alias index unavailable", db.get_account(second_id)["deactivation_mail_error"])

    def test_hme_bulk_cancel_after_shared_scan_marks_unfanned_aliases_cancelled(self):
        first_id = self._account("cancel-first@icloud.example", email_source="icloud_hide")
        second_id = self._account("cancel-second@icloud.example", email_source="icloud_hide")
        submitted: dict | None = None

        def scan_then_cancel(emails, *, lookback_days):
            self.assertEqual(
                ["cancel-first@icloud.example", "cancel-second@icloud.example"],
                emails,
            )
            self.assertEqual(deactivation_mail_service._LOOKBACK_DAYS, lookback_days)
            self.assertIsNotNone(submitted)
            operation.request_run_cancel(int(submitted["started"][0]["run_id"]), reason="operator cancelled")
            return {
                "cancel-first@icloud.example": {"ok": True, "detected": False},
                "cancel-second@icloud.example": {"ok": True, "detected": True},
            }

        with patch.object(
            hme_scan,
            "scan_hme_deactivation_bulk",
            side_effect=scan_then_cancel,
        ) as bulk_scan:
            submitted = deactivation_mail_service.enqueue_bulk(
                [first_id, second_id],
                trigger="manual_hme_cancel",
            )
            result = self._run_native("deactivation_mail", submitted["started"][0]["run_id"])

        bulk_scan.assert_called_once()
        run = operation.get_run(submitted["started"][0]["run_id"])
        self.assertEqual("cancelled", result["status"])
        self.assertEqual("cancelled", run["status"])
        self.assertEqual(2, run["result_summary"]["cancelled_count"])
        self.assertEqual("cancelled", db.get_account(first_id)["deactivation_mail_scan_status"])
        self.assertEqual("cancelled", db.get_account(second_id)["deactivation_mail_scan_status"])
        self.assertFalse(db.get_account(first_id).get("deactivation_mail_detected", False))
        self.assertFalse(db.get_account(second_id).get("deactivation_mail_detected", False))

    def test_recovered_hme_run_closes_only_incomplete_account_projections(self):
        first_id = self._account("restart-first@icloud.example", email_source="icloud_hide")
        second_id = self._account("restart-second@icloud.example", email_source="icloud_hide")
        submitted = deactivation_mail_service.enqueue_bulk(
            [first_id, second_id],
            trigger="scheduled",
        )
        run_id = int(submitted["started"][0]["run_id"])
        db.update_account_deactivation_mail(first_id, {
            "status": "running",
            "trigger": "scheduled",
        })
        db.update_account_deactivation_mail(second_id, {
            "status": "success",
            "trigger": "scheduled",
            "detected": False,
            "checked_at": "2026-09-22T14:30:00+00:00",
        })
        operation.claim_run(run_id, execution_id="crashed-worker", worker_pid=987)
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET heartbeat_at=now() - interval '1 hour' WHERE id=%s",
                (run_id,),
            )

        self.assertEqual(1, operation.recover_interrupted_runtime_runs())
        self.assertEqual(1, deactivation_mail_service.reconcile_interrupted_scans())

        first = db.get_account(first_id)
        second = db.get_account(second_id)
        self.assertEqual("failed", first["deactivation_mail_scan_status"])
        self.assertIn("WebUI 重启", first["deactivation_mail_error"])
        self.assertFalse(first.get("deactivation_mail_checked_at"))
        self.assertEqual("success", second["deactivation_mail_scan_status"])
        self.assertTrue(operation.get_run(run_id)["result_summary"]["projection_reconciled"])
