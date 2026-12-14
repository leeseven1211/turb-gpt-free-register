from __future__ import annotations
from unittest.mock import patch




class EmailChangeRouteTestsCases1:
    def test_single_route_submits_selected_source(self):
        from core.accounts.email_change import service as email_change_service

        with patch.object(
            email_change_service,
            "submit_email_change",
            return_value={"accepted": True, "task_id": 11, "run_id": 12, "task_type": "email_change"},
        ) as submit, patch(
            "webui.routes.accounts.db.get_account",
            return_value={"id": 7, "email_source": "outlook"},
        ):
            response = self.app.test_client().post(
                "/api/accounts/7/email-change",
                json={"source": "outlook", "idempotency_key": "request-1"},
            )

        self.assertEqual(202, response.status_code)
        self.assertTrue(response.get_json()["ok"])
        submit.assert_called_once_with(
            7,
            source="outlook",
            trigger="manual_email_change",
            idempotency_key="request-1",
        )

    def test_bulk_route_uses_one_native_batch_submission(self):
        from core.accounts.email_change import service as email_change_service

        with patch.object(
            email_change_service,
            "submit_email_change_bulk",
            return_value={
                "accepted": True,
                "batch_id": 20,
                "started": [{"account_id": 7}],
                "started_count": 1,
            },
        ) as submit:
            response = self.app.test_client().post(
                "/api/accounts/email-change-bulk",
                json={"account_ids": [7, 7, 8], "source": "outlook"},
            )

        self.assertEqual(202, response.status_code)
        self.assertTrue(response.get_json()["ok"])
        submit.assert_called_once_with(
            [7, 7, 8],
            source="outlook",
            trigger="manual_email_change_bulk",
            idempotency_key=None,
        )
