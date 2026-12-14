# -*- coding: utf-8 -*-
"""统一 Butler 后的新租约及历史 HME 身份桥接回归。"""
import unittest
import os
import hashlib
from contextlib import contextmanager
from unittest.mock import patch

from config import email as cfg
from core.email.email_butler import client as butler
from core.email import derivation as email_derivation, provider as email_provider
from core.email import forward_imap as imap
from core.email.icloud_hide import client as hme

from core.storage.email import address_allocations as allocations
from tests.support_pg import PostgresTestCase
from tests.email.email_butler_hme_bridge_provider_cases import ButlerHMEProviderProviderCases
from tests.email.email_butler_hme_bridge_historical_cases import HistoricalHMEBridgeHistoricalCases
from tests.email.email_butler_hme_bridge_fixtures import MAILBOX, PARENT, mailbox, answer
from tests.storage_support import other_records
from tests.storage_support import email_import_fixtures


from tests.storage_support import email_lifecycle

class ButlerHMEProviderTests(ButlerHMEProviderProviderCases, PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        self.environment = patch.dict(os.environ)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.secrets = patch.object(email_derivation, "_save_profile_secret",
            side_effect=lambda reference, value: os.environ.__setitem__(reference, value))
        self.secrets.start()
        self.addCleanup(self.secrets.stop)
        self.scope = patch.multiple(cfg, EMAIL_BUTLER_API_BASE="https://test.example/v1", EMAIL_BUTLER_API_KEY="test-key")
        self.scope.start()
        self.addCleanup(self.scope.stop)
        self.cache = patch.dict(butler._CONTEXT_CACHE, {}, clear=True)
        self.cache.start()
        self.addCleanup(self.cache.stop)

    def seed_legacy(self, acquisition_id='intent', *, value=None, restore=True):
        from core.storage.email import butler_claims as claims
        os.environ['LEGACY_HME_TEST_SECRET'] = 'test-key'
        claims.prepare(acquisition_id=acquisition_id, owner_kind='registration_root', owner_id='root',
                       api_base='https://test.example/v2', credential_ref='LEGACY_HME_TEST_SECRET')
        intent = claims.record_result(acquisition_id, mailbox=value or mailbox())
        if not restore:
            return intent
        return butler.pick_account(owner_kind='registration_root', owner_id='root', acquisition_id=acquisition_id)

    @contextmanager
    def v2_inbox(self):
        from core.email.email_butler import lease_bindings, v2
        binding = {'lease_id': 'lse_original_hme', 'client_id': 'original-client', 'api_base': 'https://test.example/v2'}
        receipt = {'lease_id': 'lse_original_hme', 'service': 'openai', 'status': 'matched',
                   'verification_code': '654321', 'code_id': 'code-original', 'received_at': '1970-01-01T00:02:00Z'}
        with patch.object(lease_bindings, 'resolve', return_value=binding) as resolve, \
                patch.object(v2, 'code', return_value=receipt) as code, \
                patch.object(v2, 'create_lease', side_effect=AssertionError('历史恢复不能新分配')), \
                patch.object(butler, '_request', side_effect=AssertionError('不能调用退役接口')):
            yield resolve, code

    def reports(self):
        return email_import_fixtures.usage_reports_for_address(PARENT)


class HistoricalHMEBridgeTests(HistoricalHMEBridgeHistoricalCases, PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        self.environment = patch.dict(os.environ)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.secrets = patch.object(email_derivation, "_save_profile_secret",
            side_effect=lambda reference, value: os.environ.__setitem__(reference, value))
        self.secrets.start()
        self.addCleanup(self.secrets.stop)
        self.flag = patch.object(cfg, "ICLOUD_HME_BUTLER_BRIDGE_ENABLED", True, create=True)
        self.flag.start()
        self.addCleanup(self.flag.stop)
        self.config = patch.multiple(cfg, USE_EMAIL_SERVICE=True, EMAIL_SOURCE="email_butler", EMAIL_BUTLER_API_BASE="https://test.example/v1",
            EMAIL_BUTLER_API_KEY="test-key", ICLOUD_HME_INBOX_MODE="forward_butler", ICLOUD_HME_FORWARD_IMAP_EMAIL=MAILBOX, EMAIL_DERIVATION_ENABLED=False)
        self.config.start()
        self.addCleanup(self.config.stop)
        self.cache = patch.dict(butler._CONTEXT_CACHE, {}, clear=True)
        self.cache.start()
        self.addCleanup(self.cache.stop)
        self.parent = other_records.create_icloud_mailbox( {
            "email": PARENT, "account_id": "apple-stable", "anonymous_id": "alias-stable", "status": "used"})
        self.profile = allocations.create_inbox_profile(inbox_key="old-imap", connector="forward_imap", credential_ref="OLD_KEY",
            inbox_locator={"server": "imap.old.test", "email": "old@example.test", "port": 993})
        self.child = allocations.allocate_address(source="icloud_hide", parent_id=self.parent,
            inbox_profile_id=self.profile["id"], acquisition_id="history-intent", owner_kind="registration_root", owner_id="history-root")

    def request(self, method, path, **kwargs):
        if path == "/mailboxes":
            return {"code": 200, "mailbox": mailbox(kwargs["json"]["requested_email"])}
        if path == "/me":
            return {"code": 200, "capabilities": ["inbound.recipient_evidence.v1"]}
        if path == "/inbound/code":
            return answer(kwargs["json"]["email"])
        if path == "/identities/report":
            return {"code": 200}
        self.fail("桥接不应调用其他接口")

    @contextmanager
    def v2_inbox(self):
        from core.email.email_butler import lease_bindings, v2
        leases = {}
        def resolve(address, **kwargs):
            identifier = 'lse_' + hashlib.sha256(address.encode()).hexdigest()[:16]
            leases[identifier] = address
            return {'lease_id': identifier, 'client_id': 'stable-client', 'email': address,
                'provider': 'icloud_hme', 'service': 'openai', 'status': 'active', 'expires_at': None,
                'api_base': v2.normalize_base(kwargs['api_base'])}
        def code(lease_id, **kwargs):
            self.assertIn(lease_id, leases)
            return {'lease_id': lease_id, 'service': 'openai', 'status': 'matched',
                'verification_code': '654321', 'code_id': 'code_stable_delivery',
                'received_at': '1970-01-01T00:02:00Z'}
        with patch.object(lease_bindings, 'resolve', side_effect=resolve) as restored, \
                patch.object(v2, 'code', side_effect=code) as fetched, \
                patch.object(v2, 'create_lease', side_effect=AssertionError('历史恢复不能新领邮箱')), \
                patch.object(butler, '_request', side_effect=AssertionError('不能调用退役接口')):
            yield restored, fetched


if __name__ == "__main__":
    unittest.main()
