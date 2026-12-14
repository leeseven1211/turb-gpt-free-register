"""定时刷新排除废号账号回归。"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from core.accounts import token_refresh as token_refresh_service

from tests.operations.account_task_time_support import _jwt_with_exp


class TokenRefreshServiceTests(unittest.TestCase):
    def test_deactivated_account_is_skipped_by_scheduled_refresh(self):
        now = datetime.now(timezone.utc)
        accounts = [
            {"id": 1, "email": "dead@example.com", "account_status": "deactivated", "access_token": _jwt_with_exp(now + timedelta(hours=3))},
            {"id": 2, "email": "live@example.com", "access_token": _jwt_with_exp(now + timedelta(hours=3))},
        ]
        with (
            patch.object(token_refresh_service.db, "list_accounts", return_value=accounts),
            patch.object(token_refresh_service.db, "sync_account_token_metadata", return_value=2),
            patch("core.accounts.liveness.service.enqueue_account_live_check", return_value={"accepted": True}) as enqueue,
            patch.object(token_refresh_service, "_REFRESH_BEFORE_HOURS", 24),
        ):
            result = token_refresh_service.enqueue_due_accounts()
        self.assertEqual(1, result["started"])
        enqueue.assert_called_once()
        self.assertEqual(2, enqueue.call_args.kwargs["account_id"])
