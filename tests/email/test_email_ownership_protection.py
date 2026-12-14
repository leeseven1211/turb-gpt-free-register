"""本地删除保护的原因只描述现存账号，不受历史成功污染。"""

from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records, email_protection_facts as protection_facts


from tests.storage_support import email_lifecycle

class EmailOwnershipProtectionTests(PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        email_lifecycle.reset_registration()
        email_lifecycle.initialize_registration()

    def test_history_does_not_turn_current_candidate_into_confirmed_account(self):
        address = "candidate-with-history@example.test"
        row = {"email": address}
        other_records.create_account( {"email": address})
        snapshot, protection = protection_facts.candidate_with_persisted_history(address, row)
        self.assertTrue(snapshot.confirmed(row))
        self.assertEqual("email_account_linked", snapshot.protection_reason(row))
        self.assertEqual(snapshot.protection_reason(row), protection[1])

    def test_multiple_exact_accounts_have_same_protection_reason_for_single_and_bulk(self):
        address = "shared-identity@example.test"
        old_id = other_records.create_account( {
            "email": "changed@example.test", "original_email_line": address + "====fixture",
            "access_token": "fixture",
        })
        current_id = other_records.create_account( {"email": address})
        row = {"email": address, "registered_account_id": old_id}
        account, relation, snapshot, protection = protection_facts.account_and_protection(row)
        self.assertEqual((current_id, "current"), (account["id"], relation))
        self.assertEqual("registration_confirmed", snapshot.protection_reason(row))
        self.assertEqual(snapshot.protection_reason(row), protection[1])

    def test_unicode_address_is_protected_without_merging_distinct_addresses(self):
        address = "straße@example.test"
        other_records.create_account( {"email": address})
        row = {"email": address}
        other = {"email": "strasse@example.test"}
        snapshot, protection, other_protection = protection_facts.distinct_address_protection(row, other)
        self.assertEqual("email_account_linked", snapshot.protection_reason(row))
        self.assertTrue(protection[0])
        self.assertFalse(snapshot.protection_reason(other))
        self.assertFalse(other_protection[0])
