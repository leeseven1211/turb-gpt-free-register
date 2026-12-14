"""ManualImportStorageTests 的分组测试；原测试类保留收集身份和生命周期。"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from core.storage.accounts import manual_import
from tests.storage_support import record_fixtures
from tests.storage_support import manual_import_row_facts1


class ManualImportStorageTestsCases2:
    def test_duplicate_archived_and_same_batch_rows_keep_line_numbers(self):
        existing_id = record_fixtures.create_account(
            {"email": "existing@example.test", "archived": True},
        )
        assert existing_id
        result = manual_import.import_accounts(
            "existing@example.test----pass----totp\n"
            "new@example.test----pass----totp\n"
            "NEW@example.test----other----other\n",
        )

        assert result["imported_count"] == 1
        assert result["duplicate_count"] == 2
        assert result["invalid_count"] == 0
        assert result["rows"] == [
            {"line": 1, "status": "duplicate", "reason": "账号已存在"},
            {"line": 2, "status": "imported", "reason": "邮箱取码链接缺失"},
            {"line": 3, "status": "duplicate", "reason": "同批邮箱重复"},
        ]
        assert manual_import_row_facts1.duplicate_archived_and_same_batch_rows_keep_line_numbers_count_rows_4() == 2

    def test_invalid_rows_do_not_stop_later_rows(self):
        result = manual_import.import_accounts(
            "broken@example.test----only-password\n"
            "valid@example.test----pass----totp\n"
            "----pass----totp\n"
            "broken@example.test----pass----totp\n",
        )

        assert result["imported_count"] == 2
        assert result["invalid_count"] == 2
        assert result["duplicate_count"] == 0
        assert result["rows"] == [
            {"line": 1, "status": "invalid", "reason": "2FA密钥缺失"},
            {"line": 2, "status": "imported", "reason": "邮箱取码链接缺失"},
            {"line": 3, "status": "invalid", "reason": "邮箱缺失"},
            {"line": 4, "status": "imported", "reason": "邮箱取码链接缺失"},
        ]
        assert manual_import_row_facts1.invalid_rows_do_not_stop_later_rows_get_row_by_5() is not None
        assert manual_import_row_facts1.invalid_rows_do_not_stop_later_rows_count_rows_6() == 2

    def test_empty_lines_keep_original_line_numbers_and_password_whitespace(self):
        result = manual_import.import_accounts(
            "\n\ufeffspace@example.test----  pass  ----totp----https://mail.example/code\n\n",
        )
        account = manual_import_row_facts1.empty_lines_keep_original_line_numbers_and_password_whitespace_get_row_by_7()

        assert result["rows"] == [
            {"line": 2, "status": "imported", "reason": ""},
        ]
        assert manual_import.read_import_materials(account["id"])["password"] == "  pass  "

    def test_non_email_and_extra_fields_do_not_block_later_valid_same_email(self):
        result = manual_import.import_accounts(
            "not-an-email----pass----totp\n"
            "same@example.test----pass----totp----url----extra\n"
            "same@example.test----pass----totp----https://mail.example/code",
        )

        assert result == {
            "imported_count": 1,
            "duplicate_count": 0,
            "invalid_count": 2,
            "rows": [
                {"line": 1, "status": "invalid", "reason": "邮箱格式无效"},
                {"line": 2, "status": "invalid", "reason": "导入行字段数量不正确"},
                {"line": 3, "status": "imported", "reason": ""},
            ],
        }
        assert (
            manual_import_row_facts1.non_email_and_extra_fields_do_not_block_later_valid_same_email_count_rows_8() == 1
        )

    def test_email_normalization_matches_sql_lower_for_unicode_sharp_s(self):
        result = manual_import.import_accounts(
            "Straße@example.test----pass----totp----url\nSTRAẞE@example.test----other----other----url",
        )

        assert result["imported_count"] == 1
        assert result["duplicate_count"] == 1
        assert result["rows"][1] == {
            "line": 2,
            "status": "duplicate",
            "reason": "同批邮箱重复",
        }

    def test_unicode_duplicate_after_commit_preserves_materials_and_imports_later_rows(self):
        email = "İ@example.test"
        manual_import.import_accounts(f"{email}----original-pass----original-totp----original-url")
        account = manual_import_row_facts1.unicode_duplicate_after_commit_preserves_materials_and_imports_later_rows_get_row_by_9(
            email
        )
        materials = manual_import.read_import_materials(account["id"])

        result = manual_import.import_accounts(
            f"{email}----changed-pass----changed-totp----changed-url\n"
            "later@example.test----new-pass----new-totp----new-url",
        )

        assert result["imported_count"] == 1
        assert result["duplicate_count"] == 1
        assert result["rows"] == [
            {"line": 1, "status": "duplicate", "reason": "账号已存在"},
            {"line": 2, "status": "imported", "reason": ""},
        ]
        assert record_fixtures.snapshot_account(account["id"]) == account
        assert manual_import.read_import_materials(account["id"]) == materials

    def test_unicode_database_case_variants_share_duplicate_and_concurrent_lock_scope(self):
        manual_import.init()
        start = Barrier(2)

        def import_batch(emails):
            start.wait(timeout=10)
            return manual_import.import_accounts("\n".join(f"{email}----pass----totp----url" for email in emails))

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(
                executor.map(
                    import_batch,
                    [
                        ["İ@example.test", "i@example.test"],
                        ["i@example.test", "İ@example.test"],
                    ],
                )
            )

        assert sorted((result["imported_count"], result["duplicate_count"]) for result in results) == [(0, 2), (1, 1)]
        assert (
            manual_import_row_facts1.unicode_database_case_variants_share_duplicate_and_concurrent_lock_scope_count_rows_10()
            == 1
        )

    def test_duplicate_preserves_existing_credentials_and_plus_addresses_stay_distinct(self):
        existing_id = record_fixtures.create_account(
            {
                "email": "existing@example.test",
                "access_token": "existing-token",
                "account_password": "existing-password",
                "totp_secret": "existing-totp",
            }
        )
        existing = record_fixtures.snapshot_account(existing_id)

        result = manual_import.import_accounts(
            "existing@example.test----new-pass----new-totp----new-url\n"
            "existing+one@example.test----new-pass----new-totp----new-url\n"
            "existing+two@example.test----new-pass----new-totp----new-url",
        )

        assert result["imported_count"] == 2
        assert result["duplicate_count"] == 1
        assert record_fixtures.snapshot_account(existing_id) == existing
        assert (
            manual_import_row_facts1.duplicate_preserves_existing_credentials_and_plus_addresses_stay_distinct_count_rows_11()
            == 3
        )
