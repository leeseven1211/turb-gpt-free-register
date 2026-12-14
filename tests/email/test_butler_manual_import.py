"""v2 人工导入按持久意图分配，未知结果及进程中断继续原租约。"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from cryptography.fernet import Fernet

from tests.support_pg import PostgresTestCase
from tests.email.butler_manual_import_contract_cases import ButlerManualImportContractCases
from tests.email.butler_manual_import_cancellation_cases import ButlerManualImportCancellationCases
from tests.email.butler_manual_import_recovery_cases import ButlerManualImportRecoveryCases
from tests.email.butler_manual_import_identity_cases import ButlerManualImportIdentityCases
from tests.storage_support import email_import_fixtures


from tests.storage_support import email_lifecycle

class ButlerManualImportTests(ButlerManualImportContractCases, ButlerManualImportCancellationCases, ButlerManualImportRecoveryCases, ButlerManualImportIdentityCases, PostgresTestCase):
    def setUp(self):
        super().setUp()
        from config import email as config
        from config.concurrency import policy_values
        from core.email.email_butler import manual_import, manual_import_v2, v2
        from core.storage import runtime_config

        self.service, self.impl, self.api = manual_import, manual_import_v2, v2
        encryption = patch.dict(os.environ, {'TURB_CONFIG_ENCRYPTION_KEY': Fernet.generate_key().decode()})
        encryption.start()
        self.addCleanup(encryption.stop)
        policy = policy_values({})
        policy.update(GLOBAL_TASK_WORKERS=4, EMAIL_IMPORT_WORKERS=4)
        runtime_config.write_values({key: str(value) for key, value in policy.items()}, activate=True, source='test')
        email_lifecycle.initialize_records()
        self.lock = threading.Lock()
        self.calls, self.intents = [], {}
        self.addresses = ['parent@icloud.com', 'parent+child@icloud.com']
        self.timeout_address = None
        self.reject_address = None
        self.wrong_identity = False
        self.me = {'client_id': 'fixture-client', 'allowed_services': ['openai'],
            'permissions': ['leases.create', 'leases.long_term', 'leases.read', 'codes.read'],
            'limits': {'idempotency_retention_seconds': 604800}}
        def save_secret(key, value):
            runtime_config.write_values({key: value}, source='test')
            os.environ[key] = value
            from config.runtime import reset_cache
            reset_cache()

        for target in [
            patch.multiple(config, EMAIL_BUTLER_API_BASE='https://original.example/v2',
                           EMAIL_BUTLER_API_KEY='fixture-secret', ICLOUD_HME_FORWARD_IMAP_EMAIL=''),
            patch('core.email.derivation._save_profile_secret',
                  side_effect=save_secret),
            patch.object(v2, 'me', side_effect=lambda **kwargs: deepcopy(self.me)),
            patch.object(v2, 'availability', side_effect=lambda *args, **kwargs:
                  {'service': 'openai', 'available': len(self.addresses)}),
            patch.object(v2, 'create_lease', side_effect=self.remote),
            patch.object(v2, 'get_lease', side_effect=lambda lease_id, **kwargs:
                  deepcopy(next(value for value in self.intents.values() if value['id'] == lease_id))),
            patch.object(manual_import, '_launch'),
        ]:
            target.start()
            self.addCleanup(target.stop)

    def lease(self, email, intent, *, provider='icloud_hme'):
        return {'id': 'lse_' + uuid.uuid5(uuid.NAMESPACE_URL, intent).hex,
            'email': email, 'provider': provider, 'service': 'openai', 'status': 'active',
            'created_at': '2026-11-08T00:00:00Z', 'expires_at': None,
            'client_id': self.me['client_id'], 'external_ref': intent}

    def remote(self, **kwargs):
        with self.lock:
            self.calls.append(deepcopy(kwargs))
            intent = kwargs['idempotency_key']
            if intent not in self.intents:
                email = self.addresses[len(self.intents)]
                self.intents[intent] = self.lease(email, intent,
                    provider=kwargs['provider'] if kwargs['provider'] != 'auto' else 'icloud_hme')
            lease = deepcopy(self.intents[intent])
        if lease['email'] == self.timeout_address:
            raise self.api.ButlerV2Error('request_timeout', '测试超时', retryable=True, request_unknown=True)
        if lease['email'] == self.reject_address:
            raise self.api.ButlerV2Error('permission_denied', '测试拒绝', status_code=403)
        if self.wrong_identity:
            lease['external_ref'] = 'different-intent'
        return lease

    def preview(self, count=2, **filters):
        return self.service.preview({'provider': 'icloud_hme', 'count': count, **filters})

    def create(self, count=2):
        preview = self.preview(count)
        request = {'request_id': str(uuid.uuid4()), 'preview_token': preview['preview_token']}
        return self.service.create(request), request

    def items(self, batch):
        return email_import_fixtures.import_items(batch['batch_id'])

    def run_batch(self, batch):
        self.service._run_batch(batch['batch_id'])
        return self.service.get(batch['batch_id'])
