# -*- coding: utf-8 -*-
import unittest

from tests.support_pg import PostgresTestCase


from tests.integrations.sub2api_sync_upload_cases import Sub2ApiSyncUploadCases

class Sub2ApiSyncMappingTests(Sub2ApiSyncUploadCases, unittest.TestCase):


    pass


from tests.integrations.sub2api_sync_concurrency_cases import Sub2ApiSyncConcurrencyCases

class Sub2ApiSyncStorageTests(Sub2ApiSyncConcurrencyCases, PostgresTestCase):
    def _sync_record(self, email, **extra):
        return {
            "name": email, "platform": "openai", "type": "oauth",
            "credentials": {"email": email, "access_token": "synthetic-sync-token", "plan_type": "free"},
            **extra,
        }


if __name__ == "__main__":
    unittest.main()
