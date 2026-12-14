"""新凭据列、数据库触发器和共享ORM在真实隔离schema内保持一致。"""
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_access
from tests.storage_support import orm_credential_facts as facts
from tests.storage_support.orm_rows import database_error, mapped_operations


class ORMCredentialLifecycleTests(PostgresTestCase):
    def setUp(self):
        account_record_access.initialize_record_schema()

    def test_lifecycle_schema_matches_shared_mapping_and_database_types(self):
        expected, mapped, physical = facts.lifecycle_schema()
        self.assertEqual(set(expected), set(physical))
        database_types = {'BIGINT': 'bigint', 'INTEGER': 'integer', 'TEXT': 'text'}
        for name, kind in expected.items():
            with self.subTest(column=name):
                self.assertEqual(mapped[name], kind)
                self.assertEqual(physical[name]['data_type'], database_types[kind])
        self.assertEqual(physical['token_revision']['is_nullable'], 'NO')
        self.assertEqual(physical['token_revision']['column_default'], '0')

    def test_rotation_clears_old_evidence_and_repository_writes_are_mapped(self):
        account = facts.CredentialAccount()
        token = facts.synthetic_token(4070908800, 'first')
        with mapped_operations() as mapped:
            saved = account.save(token)
            original = account.reference()
            self.assertTrue(account.verify(original))
        self.assertTrue(mapped['write'])
        self.assertEqual(set(mapped['write']), {'registered_accounts'})
        self.assertEqual(saved['token_revision'], 1)
        self.assertEqual(saved['token_metadata_revision'], 1)
        self.assertEqual(saved['chatgpt_session'], {'accessToken': token, 'fixture': '中文'})
        self.assertEqual(saved['token_expires_at'], '2099-01-01T00:00:00Z')
        self.assertFalse(saved['token_expired'])
        self.assertEqual(account.snapshot()['token_verification_state'], 'verified')
        replacement = facts.synthetic_token(1, 'second')
        rotated = account.save(replacement)
        self.assertEqual(rotated['token_revision'], 2)
        self.assertEqual(rotated['token_metadata_revision'], 2)
        self.assertTrue(rotated['token_expired'])
        self.assertIsNone(rotated['token_verification_revision'])
        self.assertIsNone(rotated['token_verification_state'])
        self.assertFalse(account.verify(original))
        with database_error(self, 'CheckViolation'):
            account.forbidden_metadata_patch()
        self.assertEqual(account.snapshot()['token_metadata_revision'], 2)

    def test_benchmark_pair_obeys_real_credential_trigger_without_verification(self):
        identities, rows = facts.benchmark_seed_pair()
        self.assertEqual(len(set(identities)), 2)
        for row in rows:
            with self.subTest(id=row['id']):
                self.assertEqual(row['access_token'], 'synthetic')
                self.assertEqual(row['token_revision'], 1)
                self.assertEqual(row['token_metadata_revision'], 1)
                self.assertIsNone(row['token_verification_state'])

    def test_benchmark_credential_failure_rolls_back_all_seeded_accounts(self):
        with facts.fail_second_benchmark_credential(), self.assertRaisesRegex(RuntimeError, '凭据初始化失败'):
            facts.benchmark_seed_pair()
        self.assertEqual(facts.benchmark_account_count(), 0)
