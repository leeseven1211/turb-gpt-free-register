# -*- coding: utf-8 -*-
"""手动账号导入存储契约。"""

import os
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage.accounts import manual_import
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import manual_import_row_facts1
from tests.storage.manual_import_manualimportstoragetests_cases1 import ManualImportStorageTestsCases1
from tests.storage.manual_import_manualimportstoragetests_cases2 import ManualImportStorageTestsCases2
from tests.storage.manual_import_manualimportstoragetests_cases3 import ManualImportStorageTestsCases3


class ManualImportStorageTests(
    ManualImportStorageTestsCases1, ManualImportStorageTestsCases2, ManualImportStorageTestsCases3, PostgresTestCase
):
    def setUp(self):
        self.key = patch.dict(
            os.environ,
            {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii")},
        )
        self.key.start()
        self.addCleanup(self.key.stop)
        manual_import.reset_ready()

    def _legacy_account(self, **changes):
        manual_import.import_accounts("legacy@example.test----import-pass----import-totp")
        account = manual_import_row_facts1._legacy_account_get_row_by_2()
        record_fixtures.update_account(
            account["id"],
            {
                "extra_json": None,
                "totp_secret": None,
                **changes,
            },
        )
        return account["id"]
