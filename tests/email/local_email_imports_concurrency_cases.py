"""邮箱 Concurrency 用例；由原测试类组合以保持公开节点身份。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread
from unittest.mock import patch
from core import db
from core.storage import records as record_store
from tests.storage_support import email_queries


class LocalEmailImportsConcurrencyCases:
    def test_parallel_imports_cannot_create_two_local_resources_for_one_address(self):
        first_locked, second_attempted, second_locked = Event(), Event(), Event()
        first_keys, seen_threads = {}, set()
        original_lock = record_store.advisory_xact_lock

        def coordinated_lock(conn, key):
            thread = current_thread().name
            if not key.startswith('registered-account:') or thread in seen_threads:
                return original_lock(conn, key)
            seen_threads.add(thread)
            if thread.startswith('import-outlook'):
                first_keys['outlook'] = key
                original_lock(conn, key)
                first_locked.set()
                if not second_attempted.wait(5):
                    raise AssertionError('second importer did not request its first address')
                if first_keys['generic'] != key and not second_locked.wait(5):
                    raise AssertionError('second importer did not lock its different first address')
                return
            first_keys['generic'] = key
            if not first_locked.wait(5):
                raise AssertionError('first importer did not lock its first address')
            second_attempted.set()
            original_lock(conn, key)
            second_locked.set()

        outlook = [{'email': email, 'password': 'p', 'client_id': 'c', 'refresh_token': 'r'}
                   for email in ('one@example.test', 'two@example.test')]
        generic = [{'email': email, 'code_url': 'https://code.example.test'}
                   for email in ('two@example.test', 'one@example.test')]
        with patch.object(record_store, 'advisory_xact_lock', side_effect=coordinated_lock), ThreadPoolExecutor(
                1, thread_name_prefix='import-outlook') as outlook_pool, ThreadPoolExecutor(
                1, thread_name_prefix='import-generic') as generic_pool:
            first = outlook_pool.submit(db.import_outlook_accounts, outlook)
            second = generic_pool.submit(db.import_generic_api_emails, generic)
            results = [first.result(), second.result()]
        self.assertEqual(sorted(results), [(0, 2), (2, 0)])
        self.assertEqual(email_queries.count_outlook_mailboxs() + email_queries.count_generic_api_mailboxs(), 2)


    def test_claimed_butler_admin_mutation_and_outcome_do_not_deadlock(self):
        from core.email import inventory as inventory
        from core.storage.email import local_imports as local_email_imports

        for operation in ('status', 'delete'):
            with self.subTest(operation=operation):
                address = f'locking-{operation}@icloud.com'
                local_email_imports.import_resources([{'email': address}], source='email_butler')
                inventory.claim('email_butler', owner_kind='test', owner_id=operation,
                                acquisition_id='locking:' + operation)
                admin_has_row, outcome_needs_row = Event(), Event()
                original_lock, original_get = record_store.advisory_xact_lock, record_store.get_row

                def coordinated_lock(conn, key):
                    if current_thread().name.startswith('inventory-admin') and key == 'registered-account:' + address:
                        # The admin already owns the pool row. Let the outcome
                        # reach that row before either operation proceeds.
                        admin_has_row.set()
                        if not outcome_needs_row.wait(5):
                            raise AssertionError('outcome did not reach the pool row')
                    return original_lock(conn, key)

                def coordinated_get(table, row_id, **kwargs):
                    if (current_thread().name.startswith('inventory-outcome')
                            and table == record_store.EMAIL_BUTLER_POOL and kwargs.get('for_update')):
                        outcome_needs_row.set()
                    return original_get(table, row_id, **kwargs)

                mutation = (lambda: local_email_imports.set_butler_status(address, status='failed')) if operation == 'status' else (
                    lambda: local_email_imports.delete_butler_email(address))
                with patch.object(record_store, 'advisory_xact_lock', side_effect=coordinated_lock), patch.object(
                        record_store, 'get_row', side_effect=coordinated_get), ThreadPoolExecutor(
                        1, thread_name_prefix='inventory-admin') as admin_pool, ThreadPoolExecutor(
                        1, thread_name_prefix='inventory-outcome') as outcome_pool:
                    admin = admin_pool.submit(mutation)
                    self.assertTrue(admin_has_row.wait(5))
                    outcome = outcome_pool.submit(inventory.record_outcome, address, source='email_butler', status='used')
                    self.assertTrue(admin.result(timeout=10))
                    self.assertTrue(outcome.result(timeout=10))
                row = local_email_imports.get_butler_email(address)
                self.assertEqual(row['status'], 'tombstone' if operation == 'delete' else 'used')
                self.assertTrue(inventory.has_claim(address))
