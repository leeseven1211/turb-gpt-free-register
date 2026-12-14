"""ManualImportStorageTests 的分组测试；原测试类保留收集身份和生命周期。"""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from cryptography.fernet import Fernet
from core.storage.accounts import manual_import
from core.storage.runtime_config import RuntimeConfigStoreError
from tests.storage_support import record_fixtures
from tests.storage_support import manual_import_scenario
from tests.storage_support import manual_import_row_facts1


class ManualImportStorageTestsCases3:
    def test_unicode_import_preserves_existing_allocation_invalid_fact(self):
        record_fixtures.create_email_address_allocation(
            {
                "address": "İ@example.test",
                "address_norm": "i\u0307@example.test",
                "source": "generic_api",
                "parent_kind": "pool",
                "parent_id": 1,
                "parent_address": "parent@example.test",
                "inbox_profile_id": 1,
                "strategy": "plus_tag",
                "tag": "synthetic",
                "state": "used",
                "email_invalid": True,
                "email_invalid_reason": "已确认收件失败",
                "email_invalid_source": "manual",
            }
        )

        result = manual_import.import_accounts("İ@example.test----pass----totp----url")

        assert result["rows"] == [
            {
                "line": 1,
                "status": "imported",
                "reason": "邮箱已存在失效标记",
            }
        ]
        account = manual_import_row_facts1.unicode_import_preserves_existing_allocation_invalid_fact_get_row_by_12()
        assert account["email_invalid"] is True
        assert account["email_invalid_reason"] == "已确认收件失败"
        assert account["email_invalid_source"] == "manual"

    def test_missing_code_url_imports_account_and_records_email_invalid_fact(self):
        result = manual_import.import_accounts("missing-url@example.test----pass----totp")

        assert result == {
            "imported_count": 1,
            "duplicate_count": 0,
            "invalid_count": 0,
            "rows": [
                {"line": 1, "status": "imported", "reason": "邮箱取码链接缺失"},
            ],
        }
        account = (
            manual_import_row_facts1.missing_code_url_imports_account_and_records_email_invalid_fact_get_row_by_13()
        )
        assert account["email_invalid"] is True
        assert account["email_invalid_source"] == "manual_import"
        assert account["email_invalid_reason"] == "邮箱取码链接缺失"
        assert account["email_invalid_at"]
        assert manual_import.read_import_materials(account["id"])["code_url"] == ""

    def test_read_import_materials_is_bound_to_account_id_and_returns_empty_optional_url(self):
        result = manual_import.import_accounts("bound@example.test----pass----totp----")
        account = manual_import_row_facts1.read_import_materials_is_bound_to_account_id_and_returns_empty_optional_url_get_row_by_14()
        assert result["imported_count"] == 1
        assert manual_import.read_import_materials(account["id"]) == {
            "email": "bound@example.test",
            "password": "pass",
            "totp_secret": "totp",
            "code_url": "",
        }
        assert record_fixtures.snapshot_account(account["id"])["email_invalid"] is True
        assert manual_import.read_import_materials(account["id"] + 1000) is None

    def test_decryption_failure_returns_stable_storage_error_without_material(self):
        manual_import.import_accounts("error@example.test----secret-password----secret-totp----url")
        account = (
            manual_import_row_facts1.decryption_failure_returns_stable_storage_error_without_material_get_row_by_15()
        )
        with patch.dict(
            os.environ,
            {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii")},
        ):
            try:
                manual_import.read_import_materials(account["id"])
            except RuntimeConfigStoreError as exc:
                assert exc.code == "decryption_failed"
            else:
                raise AssertionError("解密失败必须返回稳定存储错误")

    def test_existing_email_invalid_fact_is_inherited_without_leaking_reason_in_receipt(self):
        record_fixtures.seed_outlook_mailboxes(
            [
                {
                    "email": "known-invalid@example.test",
                    "email_invalid": True,
                    "email_invalid_reason": "邮箱池内部诊断：远端回收原因",
                    "email_invalid_source": "outlook",
                    "email_invalid_at": "2026-11-30T00:00:00+00:00",
                }
            ],
        )

        result = manual_import.import_accounts(
            "known-invalid@example.test----password----totp----https://mail.example/code",
        )

        assert result["rows"] == [
            {
                "line": 1,
                "status": "imported",
                "reason": "邮箱已存在失效标记",
            }
        ]
        account = manual_import_row_facts1.existing_email_invalid_fact_is_inherited_without_leaking_reason_in_receipt_get_row_by_16()
        assert account["email_invalid"] is True
        assert account["email_invalid_reason"] == "邮箱池内部诊断：远端回收原因"
        assert "远端回收原因" not in result["rows"][0]["reason"]

    def test_encryption_failure_rolls_back_all_accounts_and_private_materials(self):
        with patch.object(
            manual_import,
            "encrypt_private_text",
            side_effect=RuntimeConfigStoreError("encryption_failed"),
        ):
            try:
                manual_import.import_accounts(
                    "rollback-one@example.test----password-one----totp-one----url-one\n"
                    "rollback-two@example.test----password-two----totp-two----url-two",
                )
            except RuntimeConfigStoreError as exc:
                assert exc.code == "encryption_failed"
            else:
                raise AssertionError("加密失败必须抛出稳定存储错误")

        assert (
            manual_import_row_facts1.encryption_failure_rolls_back_all_accounts_and_private_materials_count_rows_17()
            == 0
        )
        observed_1 = (
            manual_import_scenario.encryption_failure_rolls_back_all_accounts_and_private_materials_database_3()
        )
        assert observed_1 == 0

    def test_two_reverse_order_import_transactions_both_commit(self):
        addresses = [
            ("concurrent-left@example.test", "left-password", "left-totp"),
            ("concurrent-right@example.test", "right-password", "right-totp"),
        ]
        manual_import.init()
        start = Barrier(2)

        def import_batch(batch):
            text = "\n".join(
                f"{email}----{password}----{totp}----https://mail.example/code" for email, password, totp in batch
            )
            start.wait(timeout=10)
            return manual_import.import_accounts(text)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(import_batch, [addresses, addresses[::-1]]))

        assert sorted((result["imported_count"], result["duplicate_count"]) for result in results) == [(0, 2), (2, 0)]
        assert manual_import_row_facts1.two_reverse_order_import_transactions_both_commit_count_rows_18() == 2
        observed_1 = manual_import_scenario.two_reverse_order_import_transactions_both_commit_database_8()
        assert observed_1 == [
            {"email": "concurrent-left@example.test", "count": 1},
            {"email": "concurrent-right@example.test", "count": 1},
        ]

    def test_corrupt_private_payload_returns_stable_error(self):
        manual_import.import_accounts("corrupt@example.test----password----totp----url")
        account = manual_import_row_facts1.corrupt_private_payload_returns_stable_error_get_row_by_19()
        manual_import_scenario.corrupt_private_payload_returns_stable_error_database_3(account)

        try:
            manual_import.read_import_materials(account["id"])
        except RuntimeConfigStoreError as exc:
            assert exc.code == "invalid_private_payload"
        else:
            raise AssertionError("损坏的私有载荷必须返回稳定存储错误")
