# -*- coding: utf-8 -*-
import json
import os
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from cryptography.fernet import Fernet

from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import account_record_access
from tests.storage_support import protocol_session_storage_scenario


class ProtocolSessionStorageTests(PostgresTestCase):
    def setUp(self):
        from core.storage.accounts import protocol_sessions
        self.store = protocol_sessions
        self.key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        self.key.start()
        self.addCleanup(self.key.stop)
        account_record_access.initialize_record_schema()
        self.account_id = record_fixtures.create_account({"email": "cache@example.test"})
        self.payload = {"cookies": [{"name": "session", "value": "sensitive-fixture", "domain": "chatgpt.com"}], "device_id": "fixture-device"}

    def test_roundtrip_is_encrypted_and_absent_from_public_account(self):
        self.store.save_session(self.account_id, "Cache@Example.Test", self.payload)
        self.assertEqual(self.payload, self.store.load_session(self.account_id, "cache@example.test"))
        encrypted = protocol_session_storage_scenario.roundtrip_is_encrypted_and_absent_from_public_account_database_3(self.schema)
        self.assertNotIn("sensitive-fixture", encrypted)
        self.assertNotIn("sensitive-fixture", json.dumps(record_fixtures.snapshot_account(self.account_id)))

    def test_expired_cache_is_not_loaded(self):
        old = datetime.now(timezone.utc) - timedelta(days=2)
        self.store.save_session(self.account_id, "cache@example.test", self.payload, now=old, ttl_seconds=60)
        self.assertIsNone(self.store.load_session(self.account_id, "cache@example.test"))

    def test_account_and_changed_email_cannot_read_another_identity(self):
        other = record_fixtures.create_account({"email": "other@example.test"})
        self.store.save_session(self.account_id, "cache@example.test", self.payload)
        self.assertIsNone(self.store.load_session(other, "cache@example.test"))
        self.assertIsNone(self.store.load_session(self.account_id, "other@example.test"))
        record_fixtures.update_account(self.account_id, {"email": "renamed@example.test"})
        self.assertIsNone(self.store.load_session(self.account_id, "cache@example.test"))

    def test_corrupt_ciphertext_is_ignored(self):
        self.store.save_session(self.account_id, "cache@example.test", self.payload)
        protocol_session_storage_scenario.corrupt_ciphertext_is_ignored_database_2(self.schema)
        self.assertIsNone(self.store.load_session(self.account_id, "cache@example.test"))

    def test_swapped_ciphertext_cannot_cross_account_binding(self):
        other = record_fixtures.create_account({"email": "other@example.test"})
        self.store.save_session(self.account_id, "cache@example.test", self.payload)
        self.store.save_session(other, "other@example.test", self.payload)
        protocol_session_storage_scenario.swapped_ciphertext_cannot_cross_account_binding_database_4(self.account_id, self.schema, other)
        self.assertIsNone(self.store.load_session(other, "other@example.test"))
