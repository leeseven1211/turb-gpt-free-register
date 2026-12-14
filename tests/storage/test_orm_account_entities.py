"""账号加密私有实体与集合投影的真实 ORM、事务及查询次数断言。"""
import os
from contextlib import ExitStack
from unittest.mock import patch
from cryptography.fernet import Fernet
from tests.storage_support import account_record_access as account_facts
from tests.storage_support import record_fixtures as records
from tests.storage_support import orm_account_setup as facts
from core.storage.accounts import auth_identity, bulk_reads, device_profiles, protocol_sessions
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class ORMAccountEntitiesTests(PostgresTestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.dict(os.environ, {'TURB_CONFIG_ENCRYPTION_KEY': Fernet.generate_key().decode()}))
        account_facts.initialize_record_schema()
        self.email = 'synthetic@example.test'
        self.account_id = records.create_account({'email': self.email, 'private': '中文'})

    def test_device_and_protocol_payloads_use_mapping_and_preserve_identity_binding(self):
        facts.initialize_device_profiles()
        facts.initialize_protocol_sessions()
        with mapped_operations() as mapped, query_count() as count:
            self.assertTrue(device_profiles.save_profile(self.account_id, self.email, {'device_id': 'synthetic'}))
            self.assertEqual(device_profiles.load_profile(self.account_id, self.email)['device_id'], 'synthetic')
            self.assertTrue(protocol_sessions.save_session(self.account_id, self.email, {'synthetic': True}))
            self.assertEqual(protocol_sessions.load_session(self.account_id, self.email), {'synthetic': True})
            facts.forget_device_profile(self.account_id, self.email)
            facts.invalidate_protocol_session(self.account_id, self.email)
        self.assertEqual(count.count, 8)
        self.assertEqual(mapped['write'], ['account_device_profiles', 'account_protocol_sessions',
            'account_device_profiles', 'account_protocol_sessions'])
        self.assertIn('account_device_profiles', mapped['select'])
        self.assertIn('account_protocol_sessions', mapped['select'])
        self.assertFalse(device_profiles.save_profile(self.account_id, 'other@example.test', {'device_id': 'synthetic'}))

    def test_stable_identity_uses_locked_account_and_conflict_insert_without_extra_read(self):
        facts.initialize_protocol_identity()
        with mapped_operations() as mapped, query_count() as count:
            identity = auth_identity.ensure_account_protocol_identity(self.account_id)
            repeated = auth_identity.ensure_account_protocol_identity(self.account_id)
            loaded = auth_identity.get_active_account_protocol_identity(self.account_id)
        self.assertEqual(count.count, 6)
        self.assertEqual(identity.identity_id, repeated.identity_id)
        self.assertEqual(identity.identity_id, loaded.identity_id)
        self.assertEqual(mapped['write'], ['account_protocol_identities'])

    def test_bulk_materials_remain_single_projection_without_session_by_default(self):
        records.update_account(self.account_id, {'chatgpt_session': {'private': 'synthetic'}})
        with mapped_operations() as mapped, query_count() as count:
            result = bulk_reads.read_accounts([self.account_id, self.account_id, False])
        self.assertEqual(count.count, 1)
        self.assertEqual(mapped['select'], ['registered_accounts'])
        self.assertEqual(result[self.account_id]['private'], '中文')
        self.assertIsNone(result[self.account_id].get('chatgpt_session'))
