"""InsertAccountTransactionTests 的分组测试；原测试类保留收集身份和生命周期。"""

import json
from core import db
from tests.storage_support import record_fixtures
from tests.storage_support import db_storage_backend_row_facts1


class InsertAccountTransactionTestsCases1:
    def test_account_and_mailbox_are_committed_together(self):
        db_storage_backend_row_facts1.account_and_mailbox_are_committed_together_insert_row_2(
            {"email": "pair@example.test", "status": "available"}
        )

        acc_id = db.insert_account(email="pair@example.test", access_token="tok-1")

        self.assertIsNotNone(db.get_account(acc_id))
        pool = db_storage_backend_row_facts1.account_and_mailbox_are_committed_together_get_row_by_3()
        self.assertEqual(pool["status"], "used")
        self.assertEqual(pool["registered_account_id"], acc_id)

    def test_mailbox_is_not_left_available_after_account_exists(self):
        """邮箱被标记 used 与账号存在，必须同真同假。

        分两次落盘时，中间失败会留下账号已建、邮箱仍 available 的状态，
        这个邮箱之后会被再领一次，导致同一地址重复注册。
        """
        db_storage_backend_row_facts1.mailbox_is_not_left_available_after_account_exists_insert_row_4(
            {"email": "atomic@example.test", "status": "available"}
        )
        db.insert_account(email="atomic@example.test", access_token="tok-2")

        account = db.get_account_by_email("atomic@example.test")
        pool = db_storage_backend_row_facts1.mailbox_is_not_left_available_after_account_exists_get_row_by_5()
        self.assertEqual(bool(account), pool["status"] == "used")

    def test_chatgpt_session_is_stored_in_its_own_field(self):
        session = {
            "accessToken": "session-token",
            "user": {"id": "user-1", "email": "session@example.test"},
            "account": {"id": "account-1", "planType": "free"},
            "expires": "2099-01-01T00:00:00.000Z",
        }

        acc_id = db.insert_account(
            email="session@example.test",
            access_token="session-token",
            chatgpt_session=session,
            extra={"registration_checkpoint": "registered"},
        )

        stored = record_fixtures.snapshot_account(acc_id)
        self.assertEqual(session, stored["chatgpt_session"])
        self.assertNotIn("chatgpt_session", json.loads(stored["extra_json"]))
        self.assertNotIn("chatgpt_session", db.get_account(acc_id))
        self.assertEqual(session, db.get_account_chatgpt_session(acc_id))

    def test_refresh_writeback_replaces_the_saved_chatgpt_session(self):
        acc_id = db.insert_account(
            email="refresh-session@example.test",
            access_token="old-token",
            chatgpt_session={"accessToken": "old-token", "expires": "old"},
        )
        refreshed = {
            "accessToken": "new-token",
            "user": {"id": "user-2"},
            "account": {"planType": "free"},
            "expires": "2099-02-01T00:00:00.000Z",
        }

        self.assertTrue(
            db.update_account_session(
                "refresh-session@example.test",
                "new-token",
                chatgpt_session=refreshed,
                expires_at=refreshed["expires"],
            )
        )
        stored = record_fixtures.snapshot_account(acc_id)
        self.assertEqual(refreshed, stored["chatgpt_session"])
        self.assertEqual("new-token", stored["access_token"])

    def test_liveness_writeback_also_saves_a_successful_session_response(self):
        acc_id = db.insert_account(
            email="liveness-session@example.test",
            access_token="old-token",
        )
        session = {
            "accessToken": "live-token",
            "user": {"id": "user-live", "name": "Live User"},
            "account": {"planType": "free"},
            "expires": "2099-03-01T00:00:00.000Z",
        }

        self.assertTrue(
            db.update_account_liveness(
                acc_id,
                {
                    "ok": True,
                    "status": "live",
                    "access_token": "live-token",
                    "session": session,
                    "checked_at": "2099-03-01T00:00:00.000Z",
                },
            )
        )
        stored = record_fixtures.snapshot_account(acc_id)
        self.assertEqual(session, stored["chatgpt_session"])
