# -*- coding: utf-8 -*-
from types import SimpleNamespace
from unittest.mock import patch

from core.storage import records as rs
from core.storage.records import ACCOUNTS
from tests.support_pg import PostgresTestCase


class AccountAuthRunContextStorageTests(PostgresTestCase):
    def setUp(self):
        from core.storage import records as record_store
        from core.storage.accounts import auth as account_auth
        from core.storage.operations import store as operation

        record_store.reset_ready()
        account_auth.reset_ready()
        operation.reset_ready()
        record_store.init()
        self.account_id = rs.insert_row(ACCOUNTS, {"email": "context@example.test"})
        self.run = operation.create_runtime_task(
            task_type="token_refresh",
            account_id=self.account_id,
            email="context@example.test",
            trigger="test",
        )["run"]

    def test_allowlists_raw_session_and_proxy_context_without_public_projection(self):
        from config import account as account_config
        from core.storage.accounts import auth as account_auth

        with patch.object(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", True):
            context_id = account_auth.create_auth_run_context(
                operation_run_id=self.run["id"],
                context_no=1,
                account_id=self.account_id,
                action="token_refresh",
                driver="protocol_v2",
                auth_method="password",
                route_attempt_no=1,
                session_no=1,
                device_id="device-raw",
                session_identifiers={
                    "oai_session_id": "session-raw",
                    "react_container_key": "react-raw",
                    "password": "must-drop",
                },
                proxy_url="socks5h://user:secret@proxy.example:1080",
                proxy_context={
                    "provider": "1024proxy",
                    "region": "JP",
                    "exit_ip": "198.51.100.10",
                    "proxy_password": "must-drop",
                },
            )
            row = account_auth.get_auth_run_context(context_id)

        self.assertIsNotNone(context_id)
        self.assertEqual("device-raw", row["device_id"])
        self.assertEqual({"oai_session_id": "session-raw", "react_container_key": "react-raw"}, row["session_identifiers"])
        self.assertEqual({"provider": "1024proxy", "region": "JP", "exit_ip": "198.51.100.10"}, row["proxy_context"])
        self.assertEqual("socks5h://user:secret@proxy.example:1080", row["proxy_url"])
        self.assertNotIn("password", row["session_identifiers"])
        self.assertNotIn("proxy_password", row["proxy_context"])
        self.assertNotIn("account_auth_run_contexts", rs.get_row(ACCOUNTS, self.account_id))

    def test_context_no_is_allocated_under_operation_run_lock_and_finish_is_idempotent(self):
        from config import account as account_config
        from core.storage.accounts import auth as account_auth

        with patch.object(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", True):
            first = account_auth.create_auth_run_context(
                operation_run_id=self.run["id"], account_id=self.account_id,
                action="token_refresh", driver="protocol_v2",
            )
            second = account_auth.create_auth_run_context(
                operation_run_id=self.run["id"], account_id=self.account_id,
                action="token_refresh", driver="protocol_v2", session_no=2,
            )
            self.assertTrue(account_auth.finish_auth_run_context(first, status="rotated", result_code="retry"))
            self.assertTrue(account_auth.finish_auth_run_context(first, status="rotated", result_code="retry"))
            self.assertNotEqual(first, second)
            first_row = account_auth.get_auth_run_context(first)
            second_row = account_auth.get_auth_run_context(second)
        self.assertEqual(1, first_row["context_no"])
        self.assertEqual(2, second_row["context_no"])
        self.assertEqual("rotated", first_row["status"])
        self.assertEqual("retry", first_row["result_code"])

    def test_expired_context_cleanup_is_bounded_and_keeps_live_context(self):
        from config import account as account_config
        from core.storage.accounts import auth as account_auth

        with patch.object(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", True), \
             patch.object(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS", 30):
            expired = account_auth.create_auth_run_context(
                operation_run_id=self.run["id"], account_id=self.account_id,
                action="token_refresh", driver="protocol_v2",
            )
            live = account_auth.create_auth_run_context(
                operation_run_id=self.run["id"], account_id=self.account_id,
                action="token_refresh", driver="protocol_v2", session_no=2,
            )
            with rs._connect() as conn, conn.cursor() as cur:
                cur.execute(
                    f"UPDATE \"{self.schema}\".\"account_auth_run_contexts\" "
                    "SET expires_at = now() - interval '1 minute' WHERE id = %s",
                    (expired,),
                )
            self.assertEqual(1, account_auth.cleanup_expired_auth_contexts(limit=1))
            self.assertIsNone(account_auth.get_auth_run_context(expired))
            self.assertIsNotNone(account_auth.get_auth_run_context(live))

    def test_context_read_requires_audit_and_audit_contains_no_raw_values(self):
        from config import account as account_config
        from core.storage.accounts import auth as account_auth

        with patch.object(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", True):
            context_id = account_auth.create_auth_run_context(
                operation_run_id=self.run["id"], account_id=self.account_id,
                action="token_refresh", driver="protocol_v2",
                device_id="private-device-id",
                session_identifiers={"oai_session_id": "private-session-id"},
            )
            with self.assertRaisesRegex(account_auth.AccountAuthStorageError, "actor_required"):
                account_auth.audit_auth_run_context_access(context_id, actor="")
            row = account_auth.get_auth_run_context_audited(
                context_id, actor="local-admin", purpose="incident-review", scope="identifiers",
            )

        self.assertEqual("private-device-id", row["device_id"])
        self.assertEqual({"oai_session_id": "private-session-id"}, row["session_identifiers"])
        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT actor, purpose, scope FROM \"{self.schema}\".\"account_auth_context_access_audits\" "
                "WHERE context_id = %s",
                (context_id,),
            )
            audit = cur.fetchone()
        self.assertEqual("local-admin", audit["actor"])
        self.assertEqual("incident-review", audit["purpose"])
        self.assertEqual("identifiers", audit["scope"])

    def test_raw_context_reads_and_finishes_are_noops_when_disabled(self):
        from config import account as account_config
        from core.storage.accounts import auth as account_auth

        with patch.object(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", False):
            self.assertIsNone(account_auth.get_auth_run_context(123))
            self.assertFalse(account_auth.finish_auth_run_context(123, status="failed"))

    def test_roxy_context_recorder_keeps_profile_and_route_context_private(self):
        from config import account as account_config
        from core.storage.accounts import auth as account_auth

        opened = SimpleNamespace(
            profile_id="profile-1",
            debugger_address="127.0.0.1:9222",
            webdriver_url="http://127.0.0.1:9515/session/private",
            ws_endpoint="ws://127.0.0.1/devtools/private",
            raw={"browserInstanceId": "browser-instance-1", "secret": "drop-me"},
        )
        with patch.object(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", True):
            recorder = account_auth.AuthContextRecorder(
                self.run["id"],
                account_id=self.account_id,
                action="live_check",
                driver="browser_roxy",
            )
            context_id = recorder.open_roxy_profile(
                opened,
                route_attempt_no=1,
                proxy_url="http://user:proxy-password@example.test:8080",
                proxy_context={
                    "proxy_mode": "1024",
                    "proxy_provider": "1024proxy",
                    "proxy_region": "JP",
                    "proxy_used": "http://***@example.test:8080",
                    "proxy_password": "drop-me",
                },
            )
            row = account_auth.get_auth_run_context(context_id)
            recorder.finish_roxy_profile(opened, status="success", result_code="authenticated")
            finished_row = account_auth.get_auth_run_context(context_id)

        self.assertEqual("browser_roxy", row["driver"])
        self.assertEqual("live_check", row["action"])
        self.assertEqual("profile-1", row["roxy_profile_id"])
        self.assertEqual("browser-instance-1", row["session_identifiers"]["roxy_browser_instance_id"])
        self.assertNotIn("secret", row["session_identifiers"])
        self.assertEqual("1024", row["proxy_context"]["mode"])
        self.assertEqual("JP", row["proxy_context"]["region"])
        self.assertNotIn("proxy_password", row["proxy_context"])
        self.assertEqual("success", finished_row["status"])
