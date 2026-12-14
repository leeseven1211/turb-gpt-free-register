"""邮箱失效独立事实、关联范围与事务竞态回归。"""
from __future__ import annotations


from core import db
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_record_access, account_record_hooks
from tests.accounts.email_invalid_storage_emailinvalidstoragetests_cases1 import EmailInvalidStorageTestsCases1
from tests.accounts.email_invalid_storage_emailinvalidstoragetests_cases2 import EmailInvalidStorageTestsCases2


class EmailInvalidStorageTests(EmailInvalidStorageTestsCases1, EmailInvalidStorageTestsCases2, PostgresTestCase):
    def setUp(self):
        account_record_access.initialize_record_schema()

    def command(self, *args, **kwargs):
        command = getattr(db, "set_accounts_email_invalid", None)
        self.assertTrue(callable(command), "缺少独立邮箱失效存储命令")
        return command(*args, **kwargs)

    def pool(self, email="parent@example.test", *, group="old-subaccount-4", **extra):
        return account_record_fixtures.create_icloud_mailbox({
            "email": email, "account_id": group, "status": "used", "remote_active": True, **extra,
        })

    def allocation(self, parent_id, address="parent+child@example.test", **extra):
        parent = account_record_fixtures.snapshot_icloud_mailbox(parent_id)
        return account_record_fixtures.create_email_address_allocation({
            "address": address, "address_norm": address.lower(), "source": "icloud_hide",
            "parent_kind": account_record_hooks.icloud_parent_kind(), "parent_id": parent_id,
            "parent_address": parent["email"], "inbox_profile_id": 1,
            "strategy": "plus_tag", "tag": address.split("+")[1].split("@")[0],
            "acquisition_id": "test:" + address, "owner_kind": "registration_root",
            "owner_id": address, "state": "reserved", **extra,
        })

    def account(self, email, **extra):
        return account_record_fixtures.create_account({
            "email": email, "email_source": "icloud_hide", "access_token": "synthetic-old", **extra,
        })
