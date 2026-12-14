"""邮箱 Concurrency 用例；由原测试类组合以保持公开节点身份。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread
from unittest.mock import patch
from core import db

from tests.storage_support import email_queries


from tests.storage_support import email_lock_observations

class LocalEmailImportsConcurrencyCases:
    def test_parallel_imports_cannot_create_two_local_resources_for_one_address(self):
        outlook = [{'email': email, 'password': 'p', 'client_id': 'c', 'refresh_token': 'r'}
                   for email in ('one@example.test', 'two@example.test')]
        generic = [{'email': email, 'code_url': 'https://code.example.test'}
                   for email in ('two@example.test', 'one@example.test')]
        with email_lock_observations.parallel_import_address_locks(), ThreadPoolExecutor(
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
                mutation = (lambda: local_email_imports.set_butler_status(address, status='failed')) if operation == 'status' else (
                    lambda: local_email_imports.delete_butler_email(address))
                with email_lock_observations.competing_admin_and_outcome(address, admin_has_row, outcome_needs_row), ThreadPoolExecutor(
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
