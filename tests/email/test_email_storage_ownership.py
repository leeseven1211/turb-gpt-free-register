"""邮箱恢复查询归属与集合输入契约。"""
import inspect
import unittest
from unittest.mock import patch

from core.storage.email import butler_identity_reads as reads


class EmailStorageOwnershipTests(unittest.TestCase):
    def test_business_recovery_has_no_explicit_where(self):
        from core.email.email_butler import bridge, client, lease_bindings, manual_import
        for module in (bridge, client, lease_bindings, manual_import):
            self.assertNotIn('where=', inspect.getsource(module))

    def test_empty_address_sets_do_not_query(self):
        with patch.object(reads.records, 'list_rows') as query:
            self.assertEqual(reads.hme_routes([]), [])
            self.assertEqual(reads.hme_parent_inventory([]), [])
            self.assertEqual(reads.butler_inventory([]), [])
            query.assert_not_called()

    def test_latest_intent_is_one_sorted_query(self):
        with patch.object(reads.records, 'list_rows', return_value=[{'id': 7}]) as query:
            self.assertEqual(reads.latest_claimed_intent('fixture@example.test'), [{'id': 7}])
            query.assert_called_once_with(reads.records.EMAIL_BUTLER_CLAIM_INTENTS,
                where='address_norm = %s AND status = %s',
                params=('fixture@example.test', 'claimed'), order_by='id DESC', limit=1)
