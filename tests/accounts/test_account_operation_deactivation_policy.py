# -*- coding: utf-8 -*-
"""账户操作对已确认废号的统一阻断回归。"""
from __future__ import annotations

import unittest
from unittest.mock import patch

from core.accounts.plans import service as plan_check_service
from core.storage import db_legacy
from webui.app import create_app


_DEACTIVATED_ACCOUNT = {
    "id": 7,
    "email": "deactivated@example.test",
    "access_token": "synthetic-token",
    "current_plan_type": "free",
    "plus_trial_eligible": True,
    "codex_credential_state": "deactivated",
}


class AccountOperationDeactivationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app(auth_code="test-auth").test_client()
        self.headers = {"X-Auth-Code": "test-auth"}

    def test_all_durable_deactivation_projections_are_confirmed(self):
        for key in ("account_status", "codex_status", "codex_credential_state"):
            with self.subTest(key=key):
                self.assertTrue(db_legacy.account_is_deactivated({key: "deactivated"}))
        self.assertFalse(db_legacy.account_is_deactivated({"account_status": "active", "codex_status": "failed"}))

    def test_plan_service_rejects_deactivated_account_before_claim_or_submit(self):
        with (
            patch.object(plan_check_service.db, "get_account", return_value=_DEACTIVATED_ACCOUNT),
            patch.object(plan_check_service.db, "claim_account_plan_check") as claim,
            patch.object(plan_check_service, "_submit_native_plan") as submit,
        ):
            result = plan_check_service.enqueue_account_plan_check(
                account_id=7,
                email="deactivated@example.test",
                access_token="synthetic-token",
                trigger="manual",
            )

        self.assertFalse(result["accepted"])
        self.assertTrue(result["deactivated"])
        claim.assert_not_called()
        submit.assert_not_called()

    def test_single_plan_route_rejects_deactivated_account(self):
        with (
            patch("webui.routes.account_routes.checks._feature_unavailable", return_value=None),
            patch("webui.routes.accounts.db.get_account", return_value=_DEACTIVATED_ACCOUNT),
            patch("webui.routes.accounts.plan_check_service.enqueue_account_plan_check") as enqueue_plan,
        ):
            plan_response = self.client.post(
                "/api/accounts/check-plan",
                json={"account_id": 7},
                headers=self.headers,
            )

        self.assertEqual(409, plan_response.status_code)
        self.assertTrue(plan_response.get_json()["deactivated"])
        enqueue_plan.assert_not_called()

    def test_bulk_plan_route_skips_deactivated_account(self):
        with (
            patch("webui.routes.account_routes.checks._feature_unavailable", return_value=None),
            patch("webui.routes.accounts.db.get_account", return_value=_DEACTIVATED_ACCOUNT),
            patch("webui.routes.accounts.record_store.list_rows", return_value=[_DEACTIVATED_ACCOUNT]),
            patch("webui.routes.accounts.account_bulk_submission.submit_accounts",
                  return_value={"accepted": False, "skipped": [{"id": 7, "reason": "账号已废号"}],
                                "skipped_count": 1}),
            patch("webui.routes.accounts.plan_check_service.enqueue_account_plan_check") as enqueue_plan,
        ):
            plan_response = self.client.post(
                "/api/accounts/check-plan-bulk",
                json={"account_ids": [7]},
                headers=self.headers,
            )

        self.assertEqual(202, plan_response.status_code)
        self.assertEqual(1, plan_response.get_json()["skipped_count"])
        enqueue_plan.assert_not_called()
