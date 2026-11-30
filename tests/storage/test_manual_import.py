# -*- coding: utf-8 -*-
"""手动账号导入存储契约。"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from cryptography.fernet import Fernet
from psycopg.rows import dict_row

from core.storage import postgres as pg
from core.storage import records
from core.storage.accounts import bulk_mutations, manual_import
from core.storage.runtime_config import RuntimeConfigStoreError
from tests.support_pg import PostgresTestCase


class ManualImportStorageTests(PostgresTestCase):
    def setUp(self):
        self.key = patch.dict(
            os.environ,
            {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii")},
        )
        self.key.start()
        self.addCleanup(self.key.stop)
        manual_import.reset_ready()

    def test_imports_valid_material_into_public_account_and_encrypted_private_row(self):
        result = manual_import.import_accounts(
            "One@Example.Test----pass-one----totp-one----https://mail.example/one\n"
            "two@example.test----pass-two----totp-two",
        )

        assert result == {
            "imported_count": 2,
            "duplicate_count": 0,
            "invalid_count": 0,
            "rows": [
                {"line": 1, "status": "imported", "reason": ""},
                {"line": 2, "status": "imported", "reason": "邮箱取码链接缺失"},
            ],
        }
        account = records.get_row_by(records.ACCOUNTS, "email", "one@example.test", lower=True)
        assert account is not None
        assert account["email_source"] == "manual_import"
        assert account["manual_import_line"] == 1
        assert account["manual_imported_at"]
        assert account["email_invalid"] is False
        assert "pass-one" not in json.dumps(account, ensure_ascii=False)
        assert "totp-one" not in json.dumps(account, ensure_ascii=False)
        assert manual_import.read_import_materials(account["id"]) == {
            "email": "One@Example.Test",
            "password": "pass-one",
            "totp_secret": "totp-one",
            "code_url": "https://mail.example/one",
        }

        with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT account_id, normalized_email, encrypted_payload "
                f"FROM {pg.qualified(manual_import.TABLE_NAME)}",
            )
            rows = cur.fetchall()
        assert len(rows) == 2
        assert rows[0]["normalized_email"] in {"one@example.test", "two@example.test"}
        assert all(secret not in rows[0]["encrypted_payload"] for secret in ("pass-one", "totp-one"))

    def test_imported_account_without_token_supports_note_archive_and_restore(self):
        email = "local-management@example.test"
        manual_import.import_accounts(f"{email}----example----example")
        account = records.get_row_by(records.ACCOUNTS, "email", email)
        account_id = account["id"]
        assert not account.get("access_token")
        assert bulk_mutations.update_note_many([account_id], "待核对")[0].status == "updated"
        for archived in (True, False):
            assert bulk_mutations.archive_many([account_id], archived)[0].status == "updated"
            current = records.get_row(records.ACCOUNTS, account_id)
            assert current["archived"] is archived
            assert current["note"] == "待核对"
            assert current["email_invalid"] is True
            assert not current.get("access_token")

    def test_duplicate_archived_and_same_batch_rows_keep_line_numbers(self):
        existing_id = records.insert_row(
            records.ACCOUNTS,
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
        assert records.count_rows(records.ACCOUNTS) == 2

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
        assert records.get_row_by(records.ACCOUNTS, "email", "broken@example.test", lower=True) is not None
        assert records.count_rows(records.ACCOUNTS) == 2

    def test_empty_lines_keep_original_line_numbers_and_password_whitespace(self):
        result = manual_import.import_accounts(
            "\n"
            "\ufeffspace@example.test----  pass  ----totp----https://mail.example/code\n"
            "\n",
        )
        account = records.get_row_by(records.ACCOUNTS, "email", "space@example.test", lower=True)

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
        assert records.count_rows(records.ACCOUNTS) == 1

    def test_email_normalization_matches_sql_lower_for_unicode_sharp_s(self):
        result = manual_import.import_accounts(
            "Straße@example.test----pass----totp----url\n"
            "STRAẞE@example.test----other----other----url",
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
        account = records.get_row_by(records.ACCOUNTS, "email", email)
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
        assert records.get_row(records.ACCOUNTS, account["id"]) == account
        assert manual_import.read_import_materials(account["id"]) == materials

    def test_unicode_database_case_variants_share_duplicate_and_concurrent_lock_scope(self):
        manual_import.init()
        start = Barrier(2)

        def import_batch(emails):
            start.wait(timeout=10)
            return manual_import.import_accounts("\n".join(
                f"{email}----pass----totp----url" for email in emails
            ))

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(import_batch, [
                ["İ@example.test", "i@example.test"],
                ["i@example.test", "İ@example.test"],
            ]))

        assert sorted(
            (result["imported_count"], result["duplicate_count"])
            for result in results
        ) == [(0, 2), (1, 1)]
        assert records.count_rows(records.ACCOUNTS) == 1

    def test_duplicate_preserves_existing_credentials_and_plus_addresses_stay_distinct(self):
        existing_id = records.insert_row(records.ACCOUNTS, {
            "email": "existing@example.test",
            "access_token": "existing-token",
            "account_password": "existing-password",
            "totp_secret": "existing-totp",
        })
        existing = records.get_row(records.ACCOUNTS, existing_id)

        result = manual_import.import_accounts(
            "existing@example.test----new-pass----new-totp----new-url\n"
            "existing+one@example.test----new-pass----new-totp----new-url\n"
            "existing+two@example.test----new-pass----new-totp----new-url",
        )

        assert result["imported_count"] == 2
        assert result["duplicate_count"] == 1
        assert records.get_row(records.ACCOUNTS, existing_id) == existing
        assert records.count_rows(records.ACCOUNTS) == 3

    def test_unicode_import_preserves_existing_allocation_invalid_fact(self):
        records.insert_row(records.EMAIL_ADDRESS_ALLOCATIONS, {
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
        })

        result = manual_import.import_accounts("İ@example.test----pass----totp----url")

        assert result["rows"] == [{
            "line": 1, "status": "imported", "reason": "邮箱已存在失效标记",
        }]
        account = records.get_row_by(records.ACCOUNTS, "email", "İ@example.test")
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
        account = records.get_row_by(records.ACCOUNTS, "email", "missing-url@example.test", lower=True)
        assert account["email_invalid"] is True
        assert account["email_invalid_source"] == "manual_import"
        assert account["email_invalid_reason"] == "邮箱取码链接缺失"
        assert account["email_invalid_at"]
        assert manual_import.read_import_materials(account["id"])["code_url"] == ""

    def test_read_import_materials_is_bound_to_account_id_and_returns_empty_optional_url(self):
        result = manual_import.import_accounts("bound@example.test----pass----totp----")
        account = records.get_row_by(records.ACCOUNTS, "email", "bound@example.test", lower=True)
        assert result["imported_count"] == 1
        assert manual_import.read_import_materials(account["id"]) == {
            "email": "bound@example.test",
            "password": "pass",
            "totp_secret": "totp",
            "code_url": "",
        }
        assert records.get_row(records.ACCOUNTS, account["id"])["email_invalid"] is True
        assert manual_import.read_import_materials(account["id"] + 1000) is None

    def test_decryption_failure_returns_stable_storage_error_without_material(self):
        manual_import.import_accounts("error@example.test----secret-password----secret-totp----url")
        account = records.get_row_by(records.ACCOUNTS, "email", "error@example.test", lower=True)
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
        self.seed(
            records.OUTLOOK_POOL,
            [{
                "email": "known-invalid@example.test",
                "email_invalid": True,
                "email_invalid_reason": "邮箱池内部诊断：远端回收原因",
                "email_invalid_source": "outlook",
                "email_invalid_at": "2026-11-30T00:00:00+00:00",
            }],
        )

        result = manual_import.import_accounts(
            "known-invalid@example.test----password----totp----https://mail.example/code",
        )

        assert result["rows"] == [{
            "line": 1,
            "status": "imported",
            "reason": "邮箱已存在失效标记",
        }]
        account = records.get_row_by(records.ACCOUNTS, "email", "known-invalid@example.test", lower=True)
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

        assert records.count_rows(records.ACCOUNTS) == 0
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {pg.qualified(manual_import.TABLE_NAME)}")
            assert cur.fetchone()[0] == 0

    def test_two_reverse_order_import_transactions_both_commit(self):
        addresses = [
            ("concurrent-left@example.test", "left-password", "left-totp"),
            ("concurrent-right@example.test", "right-password", "right-totp"),
        ]
        manual_import.init()
        start = Barrier(2)

        def import_batch(batch):
            text = "\n".join(
                f"{email}----{password}----{totp}----https://mail.example/code"
                for email, password, totp in batch
            )
            start.wait(timeout=10)
            return manual_import.import_accounts(text)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(import_batch, [addresses, addresses[::-1]]))

        assert sorted(
            (result["imported_count"], result["duplicate_count"])
            for result in results
        ) == [(0, 2), (2, 0)]
        assert records.count_rows(records.ACCOUNTS) == 2
        with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT lower(btrim(email)) AS email, count(*) AS count
                FROM {pg.qualified(records.ACCOUNTS.name)}
                GROUP BY lower(btrim(email))
                ORDER BY email
                """,
            )
            assert cur.fetchall() == [
                {"email": "concurrent-left@example.test", "count": 1},
                {"email": "concurrent-right@example.test", "count": 1},
            ]

    def test_corrupt_private_payload_returns_stable_error(self):
        manual_import.import_accounts("corrupt@example.test----password----totp----url")
        account = records.get_row_by(records.ACCOUNTS, "email", "corrupt@example.test", lower=True)
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE {pg.qualified(manual_import.TABLE_NAME)}
                SET encrypted_payload = %s
                WHERE account_id = %s
                """,
                (manual_import.encrypt_private_text("{}"), account["id"]),
            )

        try:
            manual_import.read_import_materials(account["id"])
        except RuntimeConfigStoreError as exc:
            assert exc.code == "invalid_private_payload"
        else:
            raise AssertionError("损坏的私有载荷必须返回稳定存储错误")
