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

    def test_business_modules_do_not_own_database_handles(self):
        import ast
        from pathlib import Path
        forbidden = {'transaction', 'advisory_xact_lock', 'cursor', 'execute', 'get_row',
                     'get_row_by', 'list_rows', 'insert_row', 'patch_row', 'claim_row'}
        for path in Path('core/email').rglob('*.py'):
            if path.name == 'resource_lifetime.py':
                continue
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    self.assertNotIn(node.func.attr, forbidden, str(path))

    def test_email_work_unit_hides_connection_and_row_table_api(self):
        from core.storage.email.butler_import_work import EmailImportWork
        from core.storage.email.inventory_work import InventoryWork
        from core.storage.email.service_fact_work import ServiceFactWork
        from core.storage.email.usage_work import UsageWork
        for kind in (EmailImportWork, InventoryWork, ServiceFactWork, UsageWork):
            work = kind(object())
            for name in ('connection', 'conn', 'cursor', 'execute', 'get_row', 'patch_row'):
                self.assertFalse(hasattr(work, name), (kind, name))

    def test_split_modules_support_first_import(self):
        import subprocess
        import sys
        for name in ('core.storage.email.local_import_bindings',
                     'core.storage.email.local_import_publication',
                     'core.storage.email.local_butler_inventory',
                     'core.email.email_butler.client_contexts',
                     'core.email.email_butler.manual_import_execution'):
            result = subprocess.run([sys.executable, '-B', '-c', 'import ' + name],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, name + ': ' + result.stderr)

    def test_closed_work_cannot_fall_back_to_new_connection(self):
        from core.storage.email.inventory_work import InventoryWork
        from core.storage.email.butler_import_work import EmailImportWork
        for kind in (InventoryWork, EmailImportWork):
            work = kind(object())
            work.close()
            work.close()
            with self.assertRaisesRegex(RuntimeError, 'email_work_scope_closed'):
                if kind is InventoryWork:
                    work.lock_claim_intent('fixture-intent')
                else:
                    work.item(1)

    def test_inventory_scope_closes_child_usage_work(self):
        from core.storage.email.inventory_work import InventoryWork
        work = InventoryWork(object())
        child = work.usage()
        work.close()
        with self.assertRaisesRegex(RuntimeError, 'email_work_scope_closed'):
            child.read_allocation('fixture@example.test')

    def test_local_claim_preserves_exact_normalized_key_lookup(self):
        with patch.object(reads.records, 'get_row_by', return_value=None) as query:
            self.assertIsNone(reads.local_claim('fixture@example.test'))
            query.assert_called_once_with(reads.records.LOCAL_EMAIL_CLAIMS,
                                          'address_norm', 'fixture@example.test')
