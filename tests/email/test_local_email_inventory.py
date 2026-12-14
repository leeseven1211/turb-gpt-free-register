"""本地统一库存的计数、原子领取与重入安全契约。"""
import os
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch


from tests.support_pg import PostgresTestCase
from tests.storage_support import email_inventory_fixtures
from tests.email.local_email_inventory_claims_cases import LocalEmailInventoryClaimsCases
from tests.email.local_email_inventory_recovery_cases import LocalEmailInventoryRecoveryCases
from tests.storage_support import other_records


from tests.storage_support import email_lifecycle

class LocalEmailInventoryTests(LocalEmailInventoryClaimsCases, LocalEmailInventoryRecoveryCases, PostgresTestCase):
    def setUp(self):
        super().setUp()
        email_lifecycle.initialize_records()
        from core.email.email_butler import client as butler
        self.environment = patch.dict(os.environ, {'LOCAL_TEST_BUTLER_SECRET': 'test-value'})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.cache = patch.dict(butler._CONTEXT_CACHE, {}, clear=True)
        self.cache.start()
        self.addCleanup(self.cache.stop)
        self.secrets = patch('core.email.derivation._save_profile_secret',
            side_effect=lambda key, value: os.environ.__setitem__(key, value))
        self.secrets.start()
        self.addCleanup(self.secrets.stop)

    def inventory(self):
        from core.email import inventory as local_email_inventory
        return local_email_inventory

    def add(self, source, address, **values):
        inventory = self.inventory()
        if source in {'icloud_hide', 'email_butler'}:
            values.setdefault('butler_handoff', {'version': 1, 'state': 'issued',
                'owner_kind': 'local_inventory', 'owner_id': 'fixture-consumer',
                'identity_id': 'fixture:' + address, 'acquisition_id': 'fixture:' + address})
        if source == 'icloud_hide' and 'derivation_policy' not in values:
            profile_id = other_records.create_email_inbox_profile( {
                'inbox_key': 'hme:' + address, 'connector': 'forward_butler',
                'credential_ref': 'LOCAL_TEST_BUTLER_SECRET', 'revision': 1, 'state': 'active',
                'inbox_locator': {'api_base': 'https://fixed.example/v1', 'mailbox_email': 'final@example.test'},
            })
            values['derivation_policy'] = {'inbox_profile_id': profile_id}
        if source == 'email_butler':
            if 'inbox_profile_id' not in values:
                values['inbox_profile_id'] = other_records.create_email_inbox_profile( {
                    'inbox_key': 'local:' + address, 'connector': 'forward_butler',
                    'credential_ref': 'LOCAL_TEST_BUTLER_SECRET', 'revision': 1, 'state': 'active',
                    'inbox_locator': {'api_base': 'https://fixed.example/v1', 'mailbox_email': 'final@example.test'},
                })
            values = {'provider': 'icloud_hme', 'recipient_mode': 'forwarded_exact_v1',
                      'strict_family': True, 'mailbox_email': 'final@example.test', **values}
        return email_inventory_fixtures.create_mailbox(source, {
            'email': address, 'status': 'available', **values,
        })
