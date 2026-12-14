"""本地删除保护的原因只描述现存账号，不受历史成功污染。"""
import uuid

from core.storage import postgres as pg, records as store, registration
from core.storage.email import ownership
from core.storage.email.deletion_snapshot import load_snapshot
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records


class EmailOwnershipProtectionTests(PostgresTestCase):
    def setUp(self):
        store.init()
        registration.reset_ready()
        registration.init()

    def test_history_does_not_turn_current_candidate_into_confirmed_account(self):
        address = "candidate-with-history@example.test"
        row = {"email": address}
        other_records.create_account( {"email": address})
        with store.transaction() as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {pg.qualified('registration_attempts')}
                (attempt_uuid,email,email_snapshot,checkpoint,local_account_state)
                VALUES (%s,%s,%s,'completed','persisted')""",
                (uuid.uuid4().hex, address, address))
            snapshot = load_snapshot([row], conn=conn)
            self.assertTrue(snapshot.confirmed(row))
            self.assertEqual("email_account_linked", snapshot.protection_reason(row))
            self.assertEqual(snapshot.protection_reason(row), ownership.pool_protection(row, conn=conn)[1])

    def test_multiple_exact_accounts_have_same_protection_reason_for_single_and_bulk(self):
        address = "shared-identity@example.test"
        old_id = other_records.create_account( {
            "email": "changed@example.test", "original_email_line": address + "====fixture",
            "access_token": "fixture",
        })
        current_id = other_records.create_account( {"email": address})
        row = {"email": address, "registered_account_id": old_id}
        with store.transaction() as conn:
            account, relation = ownership.linked_account_for_pool(row, conn=conn)
            self.assertEqual((current_id, "current"), (account["id"], relation))
            snapshot = load_snapshot([row], conn=conn)
            self.assertEqual("registration_confirmed", snapshot.protection_reason(row))
            self.assertEqual(snapshot.protection_reason(row), ownership.pool_protection(row, conn=conn)[1])

    def test_unicode_address_is_protected_without_merging_distinct_addresses(self):
        address = "straße@example.test"
        other_records.create_account( {"email": address})
        with store.transaction() as conn:
            row = {"email": address}
            other = {"email": "strasse@example.test"}
            snapshot = load_snapshot([row, other], conn=conn)
            self.assertEqual("email_account_linked", snapshot.protection_reason(row))
            self.assertTrue(ownership.pool_protection(row, conn=conn)[0])
            self.assertFalse(snapshot.protection_reason(other))
            self.assertFalse(ownership.pool_protection(other, conn=conn)[0])
