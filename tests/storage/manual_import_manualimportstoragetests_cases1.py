"""ManualImportStorageTests 的分组测试；原测试类保留收集身份和生命周期。"""

import json
from unittest.mock import patch
from core.storage.accounts import bulk_mutations, manual_import
from core.storage.runtime_config import RuntimeConfigStoreError
from tests.storage_support import record_fixtures
from tests.storage_support import manual_import_scenario
from tests.storage_support import manual_import_row_facts1


class ManualImportStorageTestsCases1:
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
        account = (
            manual_import_row_facts1.imports_valid_material_into_public_account_and_encrypted_private_row_get_row_by_1()
        )
        assert account is not None
        assert account["email_source"] == "manual_import"
        assert account["manual_import_line"] == 1
        assert account["manual_imported_at"]
        assert account["email_invalid"] is False
        assert json.loads(account["extra_json"])["account_password"] == "pass-one"
        assert json.loads(account["extra_json"])["account_password_state"] == "candidate"
        assert account["totp_secret"] == "totp-one"
        from core.accounts.credentials import get_account_login_credentials

        assert get_account_login_credentials("one@example.test") == ("pass-one", "totp-one")
        assert manual_import.read_import_materials(account["id"]) == {
            "email": "One@Example.Test",
            "password": "pass-one",
            "totp_secret": "totp-one",
            "code_url": "https://mail.example/one",
        }

        rows = manual_import_scenario.imports_valid_material_into_public_account_and_encrypted_private_row_database_15()
        assert len(rows) == 2
        assert rows[0]["normalized_email"] in {"one@example.test", "two@example.test"}
        assert all(secret not in rows[0]["encrypted_payload"] for secret in ("pass-one", "totp-one"))

    def test_restores_legacy_credentials_and_normal_account_projection(self):
        account_id = self._legacy_account()
        result = manual_import.restore_account_credentials(account_id)
        assert result == {
            "id": account_id,
            "updated": True,
            "restored_fields": ["password", "totp_secret"],
            "has_account_password": True,
            "totp_enabled": True,
        }
        from core import db
        from core.accounts.credentials import get_account_login_credentials
        from webui.route_helpers import _compact_account_for_list

        assert get_account_login_credentials("legacy@example.test") == ("import-pass", "import-totp")
        view = _compact_account_for_list(db.get_account(account_id))
        assert view["has_account_password"] is True
        assert view["totp_enabled"] is True
        assert manual_import.restore_account_credentials(account_id)["updated"] is False

    def test_restore_preserves_new_credentials_and_unrelated_metadata(self):
        extra = {"login_password": "new-pass", "account_password_state": "confirmed", "unrelated": {"keep": True}}
        account_id = self._legacy_account(extra_json=json.dumps(extra), totp_secret="new-totp")
        before = record_fixtures.snapshot_account(account_id)
        assert manual_import.restore_account_credentials(account_id)["updated"] is False
        after = record_fixtures.snapshot_account(account_id)
        assert after == before

    def test_restore_preserves_top_level_password_when_extra_alias_is_blank(self):
        account_id = self._legacy_account(
            extra_json=json.dumps({"account_password": "  "}),
            login_password="later-pass",
            totp_secret="later-totp",
        )
        before = record_fixtures.snapshot_account(account_id)
        result = manual_import.restore_account_credentials(account_id)
        assert result["updated"] is False
        assert result["has_account_password"] is True
        assert record_fixtures.snapshot_account(account_id) == before

    def test_restore_fills_only_missing_password_or_totp(self):
        account_id = self._legacy_account(extra_json=json.dumps({"account_password": "new-pass", "keep": True}))
        result = manual_import.restore_account_credentials(account_id)
        assert result["restored_fields"] == ["totp_secret"]
        current = record_fixtures.snapshot_account(account_id)
        assert json.loads(current["extra_json"]) == {"account_password": "new-pass", "keep": True}
        record_fixtures.update_account(account_id, {"extra_json": None, "totp_secret": "new-totp"})
        assert manual_import.restore_account_credentials(account_id)["restored_fields"] == ["password"]
        assert record_fixtures.snapshot_account(account_id)["totp_secret"] == "new-totp"

    def test_restore_preserves_totp_rotation_and_setup_checkpoints(self):
        account_id = self._legacy_account()
        for checkpoint in (
            {"totp_rotation_disabled": True, "totp_previous_secret": "old"},
            {"totp_pending_secret": "pending"},
            {"totp_setup_pending": True},
        ):
            record_fixtures.update_account(account_id, {"extra_json": json.dumps(checkpoint), "totp_secret": None})
            result = manual_import.restore_account_credentials(account_id)
            assert result["restored_fields"] == ["password"]
            current = record_fixtures.snapshot_account(account_id)
            assert not current.get("totp_secret")
            assert all(json.loads(current["extra_json"])[key] == value for key, value in checkpoint.items())

    def test_restore_rejects_changed_identity_and_invalid_metadata(self):
        account_id = self._legacy_account()
        for changes, code in (
            ({"email": "changed@example.test"}, "manual_import_identity_mismatch"),
            ({"email": "legacy@example.test", "email_source": "other"}, "manual_import_identity_mismatch"),
            ({"email_source": "manual_import", "extra_json": "broken"}, "manual_import_account_metadata_invalid"),
            ({"extra_json": []}, "manual_import_account_metadata_invalid"),
            ({"extra_json": False}, "manual_import_account_metadata_invalid"),
        ):
            record_fixtures.update_account(account_id, changes)
            before = record_fixtures.snapshot_account(account_id)
            with self.assertRaises(manual_import.ImportCredentialsError) as caught:
                manual_import.restore_account_credentials(account_id)
            assert caught.exception.code == code
            assert record_fixtures.snapshot_account(account_id) == before

    def test_restore_missing_material_and_bad_ciphertext_do_not_change_account(self):
        account_id = self._legacy_account()
        before = record_fixtures.snapshot_account(account_id)
        with patch.object(
            manual_import, "decrypt_private_text", side_effect=RuntimeConfigStoreError("decryption_failed")
        ):
            with self.assertRaises(RuntimeConfigStoreError):
                manual_import.restore_account_credentials(account_id)
        assert record_fixtures.snapshot_account(account_id) == before
        plain_id = record_fixtures.create_account({"email": "plain@example.test"})
        with self.assertRaises(manual_import.ImportCredentialsError) as caught:
            manual_import.restore_account_credentials(plain_id)
        assert caught.exception.code == "manual_import_materials_missing"
        with self.assertRaises(manual_import.ImportCredentialsError) as caught:
            manual_import.restore_account_credentials(987654)
        assert caught.exception.code == "account_missing"
        assert caught.exception.status == 404

    def test_imported_account_without_token_supports_note_archive_and_restore(self):
        email = "local-management@example.test"
        manual_import.import_accounts(f"{email}----example----example")
        account = (
            manual_import_row_facts1.imported_account_without_token_supports_note_archive_and_restore_get_row_by_3(
                email
            )
        )
        account_id = account["id"]
        assert not account.get("access_token")
        assert bulk_mutations.update_note_many([account_id], "待核对")[0].status == "updated"
        for archived in (True, False):
            assert bulk_mutations.archive_many([account_id], archived)[0].status == "updated"
            current = record_fixtures.snapshot_account(account_id)
            assert current["archived"] is archived
            assert current["note"] == "待核对"
            assert current["email_invalid"] is True
            assert not current.get("access_token")
