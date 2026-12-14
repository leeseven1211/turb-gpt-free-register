"""本地删除与远端退租分别核验，保留真实成功及结果不明的历史证据。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import os
from threading import Event
import uuid
from unittest.mock import patch


from core.email import inventory
from core.email.email_butler import service_facts as sync

from core.storage.email import local_imports
from tests.support_pg import PostgresTestCase
from tests.storage_support import email_pool_deletion_facts as deletion_facts
from tests.email.email_pool_deletion_protection_cases import EmailPoolDeletionProtectionCases
from tests.email.email_pool_deletion_returns_cases import EmailPoolDeletionReturnsCases
from tests.email.email_pool_deletion_contention_cases import EmailPoolDeletionContentionCases
from tests.storage_support import other_records


from tests.storage_support import email_lifecycle

class EmailPoolDeletionTests(EmailPoolDeletionProtectionCases, EmailPoolDeletionReturnsCases, EmailPoolDeletionContentionCases, PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        email_lifecycle.reset_registration()
        email_lifecycle.initialize_registration()

    def row(self, address='failed+tag@icloud.test', **data):
        profile = other_records.create_email_inbox_profile( {
            'inbox_key': uuid.uuid4().hex, 'revision': 1, 'connector': 'forward_butler', 'state': 'active',
            'credential_ref': 'DELETE_TEST_KEY', 'inbox_locator': {'api_base': 'https://fixture.test/v2'}})
        row_id = other_records.create_butler_mailbox( {
            'email': address, 'status': 'used', 'used_at': '2026-11-01T00:00:00', 'provider': 'icloud_hme',
            'inbox_profile_id': profile, 'butler_handoff': {'lease_id': 'lse_original', 'client_id': 'original-client',
            'acquisition_id': 'original-import', 'version': 2, 'state': 'issued', 'service': 'openai',
            'email': address, 'expires_at': None}, **data})
        return other_records.snapshot_butler_mailbox( row_id)

    def attempt(self, address, **fields):
        return deletion_facts.attempt(address, fields)

    def usage_report(self, address, *, state='delivered', result='ok'):
        return other_records.create_email_usage_report( {
            'event_key': address, 'operation_id': address, 'address_norm': address,
            'source': 'email_butler', 'result': result, 'state': state,
            'payload': {'status': result, 'message': '历史邮箱使用记录'},
        })

    def persisted_event(self, attempt, email):
        return deletion_facts.persisted_event(attempt, email)
