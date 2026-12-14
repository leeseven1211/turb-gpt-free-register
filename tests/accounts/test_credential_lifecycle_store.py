"""凭据代次、核验证据和事务回滚的真实 PostgreSQL 回归。"""
import base64
import json
from unittest.mock import patch

from core.storage import postgres as pg, records
from tests.support_pg import PostgresTestCase


def token(label, exp=4070908800):
    payload = base64.urlsafe_b64encode(json.dumps({"exp": exp, "fixture": label}).encode()).decode().rstrip("=")
    return f"e30.{payload}.fixture"


class CredentialLifecycleStoreTests(PostgresTestCase):
    def setUp(self):
        records.init()
        self.account_id = records.insert_row(records.ACCOUNTS, {"email": "credential@example.test"})

    def test_raw_token_replacement_invalidates_old_metadata_and_verification(self):
        from core.storage.accounts import credentials
        first = credentials.save_session(self.account_id, token("first"))
        ref = credentials.current_reference(self.account_id)
        self.assertTrue(credentials.record_verification(ref, outcome="verified", source="fixture"))
        with pg.connect() as conn:
            conn.execute(f"UPDATE {pg.qualified('registered_accounts')} SET data=data || %s::jsonb WHERE id=%s",
                         (json.dumps({"access_token": token("second")}), self.account_id))
        saved = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(first["token_revision"] + 1, saved["token_revision"])
        self.assertIsNone(saved.get("token_verification_revision"))
        self.assertIsNone(saved.get("token_metadata_revision"))
        self.assertIsNone(saved.get("token_expires_at"))
        self.assertIsNone(saved.get("token_expired"))

    def test_same_token_save_preserves_evidence_and_revision(self):
        from core.storage.accounts import credentials
        saved = credentials.save_session(self.account_id, token("same"))
        ref = credentials.current_reference(self.account_id)
        credentials.record_verification(ref, outcome="rejected", http_status=401)
        after = credentials.save_session(self.account_id, token("same"))
        self.assertEqual(saved["token_revision"], after["token_revision"])
        self.assertEqual("rejected", after["token_verification_state"])
        self.assertEqual(after["token_revision"], after["token_metadata_revision"])

    def test_old_revision_and_aba_results_cannot_change_current_state(self):
        from core.storage.accounts import credentials
        credentials.save_session(self.account_id, token("a"))
        old = credentials.current_reference(self.account_id)
        credentials.save_session(self.account_id, token("b"))
        credentials.save_session(self.account_id, token("a"))
        self.assertFalse(credentials.record_verification(old, outcome="verified"))
        current = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertIsNone(current.get("token_verification_revision"))

    def test_newer_observation_wins_and_network_failure_preserves_conclusion(self):
        from core.storage.accounts import credentials
        credentials.save_session(self.account_id, token("a"))
        older = credentials.current_reference(self.account_id)
        newer = credentials.current_reference(self.account_id)
        self.assertTrue(credentials.record_verification(newer, outcome="verified"))
        self.assertFalse(credentials.record_verification(older, outcome="rejected", http_status=401))
        inconclusive = credentials.current_reference(self.account_id)
        self.assertTrue(credentials.record_verification(inconclusive, outcome="inconclusive"))
        self.assertEqual("verified", records.get_row(records.ACCOUNTS, self.account_id)["token_verification_state"])

    def test_identity_change_and_token_clear_advance_revision(self):
        from core.storage.accounts import credentials
        saved = credentials.save_session(self.account_id, token("a"))
        old = credentials.current_reference(self.account_id)
        records.patch_row(records.ACCOUNTS, self.account_id, {"email": "changed@example.test"})
        self.assertFalse(credentials.record_verification(old, outcome="verified"))
        after = credentials.save_session(self.account_id, "")
        self.assertEqual(saved["token_revision"] + 2, after["token_revision"])
        self.assertIsNone(after.get("token_expires_at"))
        self.assertEqual("", credentials.current_reference(self.account_id).expected_token)

    def test_save_session_rolls_back_when_metadata_fails(self):
        from core.storage.accounts import credentials
        before = credentials.save_session(self.account_id, token("a"))
        original = records.patch_row
        def fail_metadata(table, row_id, changes, **kwargs):
            if "token_metadata_revision" in changes:
                raise RuntimeError("fixture_metadata_failure")
            return original(table, row_id, changes, **kwargs)
        with patch.object(records, "patch_row", side_effect=fail_metadata):
            with self.assertRaisesRegex(RuntimeError, "fixture_metadata_failure"):
                credentials.save_session(self.account_id, token("b"))
        after = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(before["access_token"], after["access_token"])
        self.assertEqual(before["token_revision"], after["token_revision"])

    def test_metadata_sync_rejects_old_token_and_session_mismatch(self):
        from core.storage.accounts import credentials
        credentials.save_session(self.account_id, token("a"))
        self.assertFalse(credentials.sync_metadata(self.account_id, token("b")))
        with self.assertRaisesRegex(ValueError, "credential_session_token_mismatch"):
            credentials.save_session(self.account_id, token("b"), session_info={"accessToken": token("a")})
        self.assertNotIn(token("a"), repr(credentials.current_reference(self.account_id)))

    def test_legacy_fields_do_not_bind_evidence_or_expiry(self):
        from core.storage.accounts.credential_state import token_state
        account = records.insert_row(records.ACCOUNTS, {"email": "legacy@example.test", "access_token": token("old"),
            "token_expired": False, "token_expires_at": "2099-01-01T00:00:00Z", "live_check_status": "live"})
        self.assertEqual("unverified", token_state(records.get_row(records.ACCOUNTS, account)))

    def test_same_observation_cannot_replace_its_existing_evidence(self):
        from core.storage.accounts import credentials
        credentials.save_session(self.account_id, token("a"))
        reference = credentials.current_reference(self.account_id)
        self.assertTrue(credentials.record_verification(reference, outcome="verified", source="fixture"))
        self.assertTrue(credentials.record_verification(reference, outcome="verified", source="fixture"))
        self.assertFalse(credentials.record_verification(reference, outcome="rejected", http_status=401))
        self.assertFalse(credentials.record_verification(reference, outcome="verified", source="different"))

    def test_newer_inconclusive_observation_blocks_older_definite_result(self):
        from core.storage.accounts import credentials
        credentials.save_session(self.account_id, token("a"))
        older = credentials.current_reference(self.account_id)
        newer = credentials.current_reference(self.account_id)
        self.assertTrue(credentials.record_verification(newer, outcome="inconclusive"))
        self.assertFalse(credentials.record_verification(older, outcome="verified"))

    def test_uncontrolled_metadata_and_verification_writes_are_rejected(self):
        from psycopg import errors
        from core.storage.accounts import credentials
        saved = credentials.save_session(self.account_id, token("a"))
        for changes in ({"token_expired": True}, {"token_metadata_revision": 999},
                        {"token_verification_revision": saved["token_revision"], "token_verification_state": "verified"}):
            with self.subTest(changes=changes), self.assertRaises(errors.CheckViolation):
                records.patch_row(records.ACCOUNTS, self.account_id, changes)

    def test_sql_and_python_projection_use_the_same_revision_and_expiry(self):
        from core.storage.accounts import credentials
        from core.storage.accounts.credential_state import token_state, token_state_sql
        saved = credentials.save_session(self.account_id, token("a"))
        cases = [
            ("2000-01-01T08:00:00+08:00", "verified", None, "expired"),
            ("2099-01-01 00:00", "verified", None, "has"),
            ("2000-02-31T00:00:00Z", "verified", None, "has"),
            ("2000-13-01T00:00:00Z", "rejected", 401, "invalid_401"),
            ("2099-01-01T00:00:00Z", "rejected", 403, "invalid_403"),
            ("2099-01-01T00:00:00Z", "rejected", 429, "invalid_other"),
        ]
        for expiry, state, http, expected in cases:
            with self.subTest(expiry=expiry, state=state):
                with records.transaction() as conn, credentials._credential_write(conn):
                    records.patch_row(records.ACCOUNTS, self.account_id, {
                        "token_expires_at": expiry, "token_expired": False,
                        "token_metadata_revision": saved["token_revision"],
                        "token_verification_revision": saved["token_revision"],
                        "token_verification_state": state, "token_verification_http_status": http,
                    }, conn=conn)
                row = records.get_row(records.ACCOUNTS, self.account_id)
                with pg.connect() as conn:
                    value = conn.execute(f"SELECT {token_state_sql()} FROM {pg.qualified('registered_accounts')} a WHERE id=%s",
                                         (self.account_id,)).fetchone()[0]
                self.assertEqual(expected, value)
                self.assertEqual(expected, token_state(row))

    def test_upsert_token_change_and_mismatched_session_are_invalidated(self):
        from core.storage.accounts import credentials
        first = credentials.save_session(self.account_id, token("a"), session_info={"accessToken": token("a")})
        records.upsert_row_by(records.ACCOUNTS, "email", {"email": "credential@example.test", "access_token": token("b")})
        row = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(first["token_revision"] + 1, row["token_revision"])
        self.assertIsNone(row.get("chatgpt_session"))

    def test_identity_change_drops_the_old_account_session(self):
        from core.storage.accounts import credentials
        session = {"accessToken": token("same"), "user": {"email": "credential@example.test"}}
        credentials.save_session(self.account_id, token("same"), session_info=session)
        records.patch_row(records.ACCOUNTS, self.account_id, {"email": "changed@example.test"})
        self.assertIsNone(records.get_row(records.ACCOUNTS, self.account_id).get("chatgpt_session"))

    def test_session_identity_conflict_is_rejected_without_changing_token(self):
        from core.storage.accounts import credentials
        credentials.save_session(self.account_id, token("old"))
        with self.assertRaisesRegex(ValueError, "credential_session_identity_mismatch"):
            credentials.save_session(self.account_id, token("new"), session_info={
                "accessToken": token("new"), "user": {"email": "other@example.test"},
            })
        self.assertEqual(token("old"), records.get_row(records.ACCOUNTS, self.account_id)["access_token"])

    def test_jwt_identity_conflict_is_rejected_without_changing_token(self):
        from core.storage.accounts import credentials
        payload = {"https://api.openai.com/profile": {"email": "other@example.test"}, "exp": 4070908800}
        encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        with self.assertRaisesRegex(ValueError, "credential_session_identity_mismatch"):
            credentials.save_session(self.account_id, f"e30.{encoded}.fixture")
