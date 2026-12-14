"""Butler consumer intents and full-address remote identity protection."""
import os
from unittest.mock import patch

from core.email.inventory import LocalEmailInventoryError

from config import email as cfg
from core.email.email_butler import client as client
from core.auth import email_guard as guard
from core.email import derivation as email_derivation

from core.storage.email import address_allocations as allocations
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records, email_import_fixtures, email_queries

from tests.storage_support import email_lifecycle

from tests.email.email_butler_consumption_butlerconsumptiontests_cases1 import ButlerConsumptionTestsCases1
from tests.email.email_butler_consumption_butlerconsumptiontests_cases2 import ButlerConsumptionTestsCases2

class ButlerConsumptionTests(ButlerConsumptionTestsCases1, ButlerConsumptionTestsCases2, PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        self.enterContext(patch.dict(client._CONTEXT_CACHE, {}, clear=True))
        self.scope = patch.multiple(cfg, EMAIL_BUTLER_API_BASE='https://butler.test/v1', EMAIL_BUTLER_API_KEY='fixture-key',USE_EMAIL_SERVICE=True)
        self.scope.start()
        self.environment=patch.dict(os.environ, {'LEGACY_BUTLER_TEST_SECRET': 'fixture-key'})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.addCleanup(self.scope.stop)
        self.secret = patch('core.email.derivation._save_profile_secret', side_effect=lambda ref, key: __import__('os').environ.__setitem__(ref,key))
        self.secret.start()
        self.addCleanup(self.secret.stop)

    @staticmethod
    def mailbox(email='parent+child@example.test', **extra):
        return {'capabilities':['mailboxes.acquisition.v1'],'mailbox': {'id':'identity-1','email':email,'provider':'icloud_hme',
            'identity_type':'child','parent_email':'parent@example.test','identity_id':'identity-1',
            'mailbox_email':'final@example.test','recipient_mode':'forwarded_exact_v1','strict_family':True, **extra}}

    def seed_legacy_intent(self, *, state='claimed', mailbox=None):
        from core.storage.email import butler_claims as claims
        intent = claims.prepare(acquisition_id='registration:17', owner_kind='registration_root', owner_id='17',
                                api_base='https://butler.test/v2', credential_ref='LEGACY_BUTLER_TEST_SECRET')
        if state == 'claimed':
            return claims.record_result('registration:17', mailbox=mailbox or self.mailbox()['mailbox'])
        if state == 'request_unknown':
            claims.mark_submitting('registration:17')
            return claims.record_result('registration:17', unknown=True)
        return intent

    def acquire(self, **extra):
        return client.pick_account(owner_kind='registration_root',owner_id='17',acquisition_id='registration:17',**extra)
